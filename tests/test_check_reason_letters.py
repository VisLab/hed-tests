"""
Unit tests for the check_reason_letters.py script.

The tests use a small inline Appendix B text and temporary test data, so they
need no network.
"""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.scripts.check_reason_letters import (
    check_cases,
    has_failing_tests,
    load_cases,
    main,
    parse_appendix,
)

APPENDIX = """\
# Appendix B

## B.1. Validation errors

### B.1.1. General validation errors

### CODE_ONE

**a.** First reason of one.\\
**b.** Second reason of one.\\
**c.** Third reason of one.

**Notes:**

1. Not a reason.

### CODE_STAR\\*

**a.** The only reason of the starred code.

## B.2. Schema errors

### B.2.1. General schema errors

#### SCHEMA_TWO

**a.** First reason of two.\\
**b.** Second reason of two.
"""


def case(name, code, letters=None, fails=True):
    """Build a minimal test case dict."""
    result = {"error_code": code, "name": name, "tests": {"string_tests": {"fails": ["x"] if fails else [], "passes": []}}}
    if letters is not None:
        result["reason_letters"] = letters
    return result


def info(name, code, letters=None, fails=True):
    """Build a case summary as load_cases returns it."""
    return {
        "file": "validation_test_data/F.json",
        "name": name,
        "error_code": code,
        "reason_letters": letters,
        "has_failing_tests": fails,
    }


class TestParseAppendix(unittest.TestCase):
    """Test reading the codes and reasons."""

    def test_codes_and_letters(self):
        """Codes of both heading levels are read, with their letters."""
        parsed = parse_appendix(APPENDIX)
        self.assertEqual(set(parsed), {"CODE_ONE", "CODE_STAR", "SCHEMA_TWO"})
        self.assertEqual(list(parsed["CODE_ONE"]), ["a", "b", "c"])
        self.assertEqual(list(parsed["SCHEMA_TWO"]), ["a", "b"])

    def test_asterisk_dropped(self):
        """A heading that ends in a backslash and an asterisk names the plain code."""
        self.assertIn("CODE_STAR", parse_appendix(APPENDIX))
        self.assertNotIn("CODE_STAR\\*", parse_appendix(APPENDIX))

    def test_section_headings_ignored(self):
        """A numbered section heading is not a code and ends the current code."""
        parsed = parse_appendix("### CODE_ONE\n\n**a.** One.\n\n### B.2.1. General errors\n\n**b.** Not CODE_ONE.\n")
        self.assertEqual(list(parsed), ["CODE_ONE"])
        self.assertEqual(list(parsed["CODE_ONE"]), ["a"])


class TestCheckCases(unittest.TestCase):
    """Test the comparison of cases with Appendix B."""

    def setUp(self):
        """Parse the inline appendix."""
        self.appendix = parse_appendix(APPENDIX)

    def test_valid_case(self):
        """A case whose letters exist passes."""
        result = check_cases([info("ok", "CODE_ONE", ["a", "c"])], self.appendix)
        self.assertEqual(result["errors"], [])

    def test_unknown_letter(self):
        """A letter that Appendix B does not list for the code is an error."""
        result = check_cases([info("bad", "CODE_ONE", ["a", "d"])], self.appendix)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("no reason d for CODE_ONE", result["errors"][0])

    def test_unknown_code(self):
        """An error code with no heading is an error."""
        result = check_cases([info("bad", "CODE_MISSING", ["a"])], self.appendix)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("CODE_MISSING has no heading", result["errors"][0])

    def test_unsorted_letters(self):
        """Letters out of alphabetical order are an error."""
        result = check_cases([info("bad", "CODE_ONE", ["b", "a"])], self.appendix)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("alphabetical", result["errors"][0])

    def test_uncovered_reasons_reported(self):
        """Reasons no case covers are reported and do not fail the check."""
        result = check_cases([info("one", "CODE_ONE", ["a"])], self.appendix)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["uncovered"]["CODE_ONE"], ["b", "c"])
        self.assertEqual(result["uncovered"]["SCHEMA_TWO"], ["a", "b"])
        self.assertEqual(result["uncovered"]["CODE_STAR"], ["a"])

    def test_unmapped_cases_reported(self):
        """A case with failing tests and no letters is listed; one without failing tests is not."""
        cases = [
            info("mapped", "CODE_ONE", ["a"]),
            info("bare", "CODE_ONE"),
            info("passes only", "CODE_ONE", None, fails=False),
        ]
        result = check_cases(cases, self.appendix)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["unmapped"], ["validation_test_data/F.json: bare"])


class TestLoadCasesAndMain(unittest.TestCase):
    """Test reading test data and the command line."""

    def setUp(self):
        """Write an appendix file and a test data directory."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.appendix_path = root / "Appendix_B.md"
        self.appendix_path.write_text(APPENDIX, encoding="utf-8")
        self.data = root / "json_test_data"
        (self.data / "validation_test_data").mkdir(parents=True)
        (self.data / "schema_test_data").mkdir()

    def write(self, directory, cases):
        """Write a test file with the given cases."""
        (self.data / directory / "F.json").write_text(json.dumps(cases), encoding="utf-8")

    def run_main(self, *args):
        """Run main with its console output suppressed and return the exit code."""
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(list(args))

    def test_has_failing_tests(self):
        """Only a non-empty fails list counts."""
        self.assertTrue(has_failing_tests(case("a", "CODE_ONE")))
        self.assertFalse(has_failing_tests(case("a", "CODE_ONE", fails=False)))

    def test_load_cases(self):
        """Cases of both directories are read with their letters."""
        self.write("validation_test_data", [case("v", "CODE_ONE", ["a"])])
        self.write("schema_test_data", [case("s", "SCHEMA_TWO")])
        cases = load_cases(self.data)
        self.assertEqual([c["name"] for c in cases], ["v", "s"])
        self.assertEqual(cases[0]["reason_letters"], ["a"])
        self.assertIsNone(cases[1]["reason_letters"])

    def test_main_passes(self):
        """Valid letters give exit code 0."""
        self.write("validation_test_data", [case("v", "CODE_ONE", ["a"])])
        code = self.run_main("--appendix", str(self.appendix_path), "--test-data-dir", str(self.data))
        self.assertEqual(code, 0)

    def test_main_fails_on_unknown_letter(self):
        """An unknown letter gives exit code 1."""
        self.write("validation_test_data", [case("v", "CODE_ONE", ["z"])])
        code = self.run_main("--appendix", str(self.appendix_path), "--test-data-dir", str(self.data))
        self.assertEqual(code, 1)

    def test_missing_test_data_directory(self):
        """A missing validation or schema directory gives exit code 2, not an empty success."""
        (self.data / "schema_test_data").rmdir()
        with self.assertRaises(OSError):
            load_cases(self.data)
        code = self.run_main("--appendix", str(self.appendix_path), "--test-data-dir", str(self.data))
        self.assertEqual(code, 2)
        code = self.run_main("--appendix", str(self.appendix_path), "--test-data-dir", str(Path(self.tmp.name) / "nowhere"))
        self.assertEqual(code, 2)

    def test_main_unreadable_appendix(self):
        """A missing appendix file gives exit code 2."""
        code = self.run_main("--appendix", str(Path(self.tmp.name) / "none.md"), "--test-data-dir", str(self.data))
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
