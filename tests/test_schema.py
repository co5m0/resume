import json
from pathlib import Path
import unittest

from schemas.validate import validate
from check_pdf import fields

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "resume.json").read_text(encoding="utf-8"))

    def test_public_document(self):
        validate(self.data, SCHEMAS)
        paths = {path for path, _ in fields(self.data)}
        self.assertTrue(paths.isdisjoint({"$schema", "schemaVersion"}))

    def test_unknown_version(self):
        self.data["schemaVersion"] = "9999.0.0"
        with self.assertRaisesRegex(ValueError, "Unknown"):
            validate(self.data, SCHEMAS)

    def test_schema_reference_must_match(self):
        self.data["$schema"] = "./schemas/other.json"
        with self.assertRaisesRegex(ValueError, "schema"):
            validate(self.data, SCHEMAS)

    def test_invalid_highlights_report_field_path(self):
        self.data["work"][0]["highlights"] = ["   "]
        with self.assertRaisesRegex(ValueError, r"work\[0\].highlights\[0\]"):
            validate(self.data, SCHEMAS)
