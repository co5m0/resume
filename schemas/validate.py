"""Validate the public résumé against a checked-in version, without fetching URLs."""
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator


def validate(data, directory):
    version = data.get("schemaVersion") if isinstance(data, dict) else None
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected schemaVersion in MAJOR.MINOR.PATCH form")
    path = directory / f"resume-{version}.schema.json"
    if not path.is_file():
        raise ValueError(f"Unknown résumé schema version: {version}")
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    errors = [f"{e.json_path}: {e.message}" for e in validator.iter_errors(data)]
    if errors:
        raise ValueError("\n".join(errors))


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("resume.json")
    directory = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent
    try:
        validate(json.loads(source.read_text(encoding="utf-8")), directory)
    except ValueError as error:
        raise SystemExit(f"Invalid résumé: {error}")
