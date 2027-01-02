import unittest

from check_pdf import check


class ExtractionTests(unittest.TestCase):
    def test_alternate_resume_with_wrapped_header_and_new_field(self):
        data = {
            "basics": {"email": "lea@example.org", "name": "Léa Wu"},
            "education": [],
            "work": [{"position": "Analyst", "company": "Cedar"}],
            "awards": [{"title": "Field Medal"}],
        }
        text = "Léa\nWu\nlea@example.org\nEmploi\nCedar Analyst\nPrix\nField Medal"
        rows = list(check(data, text))
        self.assertEqual([r[0] for r in rows], ["basics", "work[0]", "awards[0]"])
        self.assertTrue(all(count == total for _, count, total, _, _ in rows))

    def test_duplicate_entries_need_separate_occurrences(self):
        data = {"skills": [{"keywords": ["SQL"]}, {"keywords": ["SQL"]}]}
        rows = list(check(data, "SQL"))
        self.assertEqual(sum(row[1] for row in rows), 1)

    def test_missing_field_identified_by_path(self):
        data = {"projects": [{"name": "Map", "description": "Open streets"}]}
        for ordered in (True, False):
            row, = check(data, "Map Openstreets", ordered=ordered)
            self.assertEqual(row[4], {"projects[0].description": 2})
            self.assertLess(row[1] * 100, row[2] * row[3])

    def test_omitted_optional_sections(self):
        data = {"about": ["Research and design"], "languages": None}
        row, = check(data, "Research and design")
        self.assertEqual(row[1:3], (3, 3))
