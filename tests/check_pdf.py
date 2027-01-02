"""Check rendered JSON values without matching headings or fixed line positions."""
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import argparse
import unicodedata


# Only the presentation order is template-specific. Include new fields by
# default, even if a template change forgot to render them.
ORDER = {
    "": "basics about work education projects leadership skills languages",
    "basics": "name email github website",
    "work": "company location position startDate endDate highlights",
    "education": "institution location studyType area startDate endDate",
    "projects": "name keywords website description",
    "leadership": "company position startDate endDate",
    "skills": "name keywords",
    "languages": "language fluency",
}
HIDDEN = {"$schema", "schemaVersion", "selectedTemplate", "sections", "basics.phone", "basics.location", "basics.linkedin"}


def fields(value, path=""):
    """Yield visible leaves in reading order, retaining list indices."""
    if path in HIDDEN or value is None:
        return
    if isinstance(value, dict):
        order = ORDER.get(re.sub(r"\[\d+\]$", "", path), "").split()
        for key in dict.fromkeys([*order, *value]):
            if key in value:
                yield from fields(value[key], f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from fields(item, f"{path}[{i}]")
    else:
        text = str(value).strip()
        if path.startswith("projects[") and path.endswith(".website"):
            text = text.removeprefix("github.com/")
        if text:
            yield path, text


def words(text):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())


def check(data, text, *, ordered=True):
    source = [(path, word) for path, value in fields(data) for word in words(value)]
    if not source:
        raise ValueError("No visible JSON words to verify")
    actual = words(text)
    matched = set()
    if ordered:
        # Match once across the document. Extra headings are allowed, but
        # two identical JSON entries cannot share one PDF occurrence.
        matcher = SequenceMatcher(None, [w for _, w in source], actual, autojunk=False)
        for start, _, size in matcher.get_matching_blocks():
            matched.update(range(start, start + size))
    else:
        # PDFMiner groups table columns separately. Nix runs a word-count
        # smoke test here. CI checks reading order with both other parsers.
        available = Counter(actual)
        for i, (_, word) in enumerate(source):
            if available[word]:
                available[word] -= 1
                matched.add(i)

    totals = Counter()
    missing = defaultdict(Counter)
    for i, (path, word) in enumerate(source):
        group = re.split(r"\.", path, 1)[0]
        totals[group] += 1
        if i not in matched:
            missing[group][path] += 1
    for group, total in totals.items():
        prose = group.split("[")[0] in ("about", "work")
        minimum = 90 if prose or not ordered else 100
        yield group, total - missing[group].total(), total, minimum, missing[group]


def extract(path, pdfminer):
    if pdfminer:
        from pdfminer.high_level import extract_text
        from pdfminer.layout import LAParams
        yield "PDFMiner", extract_text(path, laparams=LAParams(word_margin=0.3)), False
        return

    import pypdf
    import pdfplumber
    with path.open("rb") as stream:
        reader = pypdf.PdfReader(stream)
        yield f"pypdf {pypdf.__version__}", "\n".join(p.extract_text() or "" for p in reader.pages), True
    with pdfplumber.open(path) as pdf:
        yield f"pdfplumber {pdfplumber.__version__}", "\n".join(p.extract_text() or "" for p in pdf.pages), True


def main(pdf, source, pdfminer):
    data = json.loads(source.read_text(encoding="utf-8"))
    report = ["| Parser | JSON path | Matched | Recovery | Minimum |",
              "|---|---|---:|---:|---:|"]
    failures = []
    for name, text, ordered in extract(pdf, pdfminer):
        for label, count, total, minimum, missing in check(data, text, ordered=ordered):
            score = 100 * count / total
            report.append(f"| {name} | `{label}` | {count}/{total} | {score:.1f}% | {minimum}% |")
            if count * 100 < minimum * total:
                failures.append(f"{name} / {label}: missing word counts by field {dict(missing)}")
    table = "\n".join(report)
    print(table)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as out:
            print(table, file=out)
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--json", type=Path, default=Path("resume.json"))
    parser.add_argument("--pdfminer", action="store_true")
    args = parser.parse_args()
    main(args.pdf, args.json, args.pdfminer)
