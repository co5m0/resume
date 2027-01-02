"""Measure word recovery within each visible section of the public résumé."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

import pdfplumber
import pypdf


def words(text):
    return Counter(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


def split_at(text, pattern):
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        raise ValueError(f"Missing section boundary: {pattern}")
    return text[:match.start()], text[match.end():]


def split_rows(text, rows, key, suffix=""):
    # Split in order so another role or skill cannot supply missing words.
    labels = [r"^" + re.escape(row[key] + suffix) + r"(?=\s|$)" for row in rows]
    _, remaining = split_at(text, labels[0])
    for row, next_label in zip(rows, labels[1:] + [None]):
        body, remaining = split_at(remaining, next_label) if next_label else (remaining, "")
        yield row, body


def sections(text, data):
    # The template prints the name and contact details on the first two lines.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    header = "\n".join(lines[:2])
    basics = data["basics"]
    for field in ("name", "email", "website", "github"):
        if basics[field].casefold() not in header.casefold():
            raise ValueError(f"Missing header field: {field}")
    yield "Contact", " ".join(basics[k] for k in ("name", "email", "github", "website")), header, 100

    intro, rest = split_at("\n".join(lines[2:]), r"^WORK EXPERIENCE$")
    yield "Summary", " ".join(data["about"]), intro, 90
    jobs, rest = split_at(rest, r"^EDUCATION$")
    for job, body in split_rows(jobs, data["work"], "company"):
        expected = [job[k] for k in ("location", "position", "startDate", "endDate")]
        yield job["company"], " ".join(expected + job["highlights"]), body, 90

    education, skills = split_at(rest, r"^SKILLS$")
    fields = ("institution", "location", "studyType", "area", "startDate", "endDate")
    yield "Education", " ".join(item[k] for item in data["education"] for k in fields), education, 100
    skills, languages = split_at(skills, r"^Languages:")
    for row, body in split_rows(skills, data["skills"], "name", ":"):
        yield row["name"], " ".join(row["keywords"]), body, 100
    languages = languages.split("In compliance with", 1)[0]
    yield "Languages", " ".join(item[k] for item in data["languages"]
                                for k in ("language", "fluency")), languages, 100


def main(path):
    data = json.loads(Path("resume.json").read_text(encoding="utf-8"))
    report = ["| Parser | Section | Matched | Recovery | Minimum |",
              "|---|---|---:|---:|---:|"]
    failures = []
    for parser in (pypdf, pdfplumber):
        name = f"{parser.__name__} {parser.__version__}"
        with path.open("rb") as stream:
            doc = pypdf.PdfReader(stream) if parser is pypdf else pdfplumber.open(stream)
            text = "\n".join(page.extract_text() or "" for page in doc.pages)
        try:
            for label, source, extracted, threshold in sections(text, data):
                expected = words(source)
                missing = expected - words(extracted)
                total = expected.total()
                matched = total - missing.total()
                score = 100 * matched / max(total, 1)
                report.append(f"| {name} | {label} | {matched}/{total} | {score:.1f}% | {threshold}% |")
                if not total or 100 * matched < threshold * total:
                    failures.append(f"{name} / {label}: missing {missing}")
        except ValueError as error:
            failures.append(f"{name}: {error}")
    table = "\n".join(report)
    print(table)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as out:
            print(table, file=out)
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
