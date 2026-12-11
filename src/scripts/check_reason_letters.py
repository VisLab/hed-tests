"""
Check the reason letters of the test cases against Appendix B of the HED specification.

A test case may carry the optional field ``reason_letters``: the letters of the
reasons that Appendix B lists for its ``error_code`` and that its failing tests
cover. This script reads Appendix B and checks every case.

It fails (exit code 1) when:
- a case has an ``error_code`` with no heading in Appendix B,
- a case lists a letter that Appendix B does not list for that code,
- a case lists its letters out of alphabetical order.

It reports, without failing:
- each reason of Appendix B that no case covers,
- each case that has failing tests but no ``reason_letters``.

Exit code 2 means Appendix B or the test data directories could not be read
(for example no network), so such a failure is not mistaken for a stale letter
or for a successful check.

Usage:
    python src/scripts/check_reason_letters.py
    python src/scripts/check_reason_letters.py --appendix path/to/Appendix_B.md
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

APPENDIX_URL = "https://raw.githubusercontent.com/hed-standard/hed-specification/main/docs/source/Appendix_B.md"

TEST_DIRS = ("validation_test_data", "schema_test_data")

CODE_HEADING = re.compile(r"^#{3,4}\s+([A-Z][A-Z0-9_]+)(?:\\\*)?\s*$")
ANY_HEADING = re.compile(r"^#{1,6}\s")
REASON_LINE = re.compile(r"^\*\*([a-z])\.\*\*\s*(.*)$")


def parse_appendix(text):
    """
    Read the error codes and their lettered reasons from Appendix B.

    A code heading is a level 3 or 4 heading whose text is an upper case code,
    optionally followed by a backslash and an asterisk, which is dropped. A
    reason is a line that begins with a bold letter and a period. Any other
    heading, such as a numbered section heading, ends the current code.

    Parameters:
        text (str): The text of Appendix_B.md.

    Returns:
        dict: Maps each error code to a dict that maps each reason letter to the
            first line of the reason text.
    """
    codes = {}
    current = None
    for line in text.splitlines():
        match = CODE_HEADING.match(line)
        if match:
            current = match.group(1)
            codes[current] = {}
            continue
        if ANY_HEADING.match(line):
            current = None
            continue
        match = REASON_LINE.match(line)
        if match and current is not None:
            codes[current][match.group(1)] = match.group(2)
    return codes


def fetch_appendix(url=APPENDIX_URL, timeout=30):
    """
    Download the text of Appendix B.

    Parameters:
        url (str): Address of the raw Appendix_B.md.
        timeout (int): Seconds to wait for the server.

    Returns:
        str: The text of the file.

    Raises:
        OSError: If the file cannot be read (this includes URL errors).
    """
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310
            return response.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise OSError(f"cannot read {url}: {exc}") from exc


def has_failing_tests(case):
    """
    Tell whether a test case has at least one failing test.

    Parameters:
        case (dict): A test case.

    Returns:
        bool: True if any test type of the case has a non-empty "fails" list.
    """
    tests = case.get("tests") or {}
    return any(isinstance(group, dict) and group.get("fails") for group in tests.values())


def load_cases(test_data_dir):
    """
    Read every test case of the validation and schema test directories.

    Parameters:
        test_data_dir (Path): The json_test_data directory.

    Returns:
        list: One dict per case with keys "file", "name", "error_code",
            "reason_letters" (None when absent) and "has_failing_tests".

    Raises:
        OSError: If the directory or one of its test subdirectories is missing,
            so that a wrong path cannot pass as an empty, successful check.
    """
    cases = []
    for directory in TEST_DIRS:
        folder = Path(test_data_dir) / directory
        if not folder.is_dir():
            raise OSError(f"test data directory not found: {folder}")
        for path in sorted(folder.glob("*.json")):
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
            for case in data:
                cases.append(
                    {
                        "file": f"{directory}/{path.name}",
                        "name": case.get("name", ""),
                        "error_code": case.get("error_code", ""),
                        "reason_letters": case.get("reason_letters"),
                        "has_failing_tests": has_failing_tests(case),
                    }
                )
    return cases


def check_cases(cases, appendix):
    """
    Compare the reason letters of the cases with Appendix B.

    Parameters:
        cases (list): The result of load_cases.
        appendix (dict): The result of parse_appendix.

    Returns:
        dict: "errors" (list of messages; non-empty means failure),
            "uncovered" (dict of code to the letters no case covers),
            "unmapped" (list of "file: name" for cases with failing tests and no
            reason_letters).
    """
    errors = []
    covered = {code: set() for code in appendix}
    unmapped = []
    for case in cases:
        where = f"{case['file']}: {case['name']}"
        code = case["error_code"]
        if code not in appendix:
            errors.append(f"{where}: error code {code} has no heading in Appendix B")
            continue
        letters = case["reason_letters"]
        if letters is None:
            if case["has_failing_tests"]:
                unmapped.append(where)
            continue
        if list(letters) != sorted(letters):
            errors.append(f"{where}: reason_letters {letters} are not in alphabetical order")
        for letter in letters:
            if letter not in appendix[code]:
                errors.append(f"{where}: Appendix B lists no reason {letter} for {code}")
            else:
                covered[code].add(letter)
    uncovered = {
        code: sorted(set(reasons) - covered[code]) for code, reasons in appendix.items() if set(reasons) - covered[code]
    }
    return {"errors": errors, "uncovered": uncovered, "unmapped": unmapped}


def main(argv=None):
    """
    Run the check.

    Parameters:
        argv (list): Command line arguments; None uses sys.argv.

    Returns:
        int: 0 if every letter is valid, 1 if a case is wrong, 2 if Appendix B
            or the test data could not be read.
    """
    parser = argparse.ArgumentParser(description="Check test case reason letters against Appendix B")
    parser.add_argument("--appendix", type=Path, help="Appendix_B.md to read instead of fetching it from GitHub")
    parser.add_argument(
        "--test-data-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "json_test_data",
        help="json_test_data directory (default: the one in this repository)",
    )
    args = parser.parse_args(argv)

    try:
        if args.appendix:
            text = args.appendix.read_text(encoding="utf-8")
        else:
            text = fetch_appendix()
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    appendix = parse_appendix(text)
    try:
        cases = load_cases(args.test_data_dir)
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    result = check_cases(cases, appendix)

    print(f"Appendix B: {len(appendix)} codes, {sum(len(r) for r in appendix.values())} reasons; {len(cases)} cases")
    for message in result["errors"]:
        print(f"ERROR: {message}")
    if result["uncovered"]:
        print("\nReasons no case covers:")
        for code, letters in result["uncovered"].items():
            print(f"  {code}: {', '.join(letters)}")
    if result["unmapped"]:
        print(f"\nCases with failing tests and no reason_letters ({len(result['unmapped'])}):")
        for where in result["unmapped"]:
            print(f"  {where}")
    if result["errors"]:
        print(f"\nFAILED: {len(result['errors'])} problem(s)")
        return 1
    print("\nOK: every reason letter exists in Appendix B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
