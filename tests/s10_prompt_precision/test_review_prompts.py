"""Tests of the two review prompts and of the change that they review.

No test here calls a model.
"""

import importlib.util
import json
import logging
import re
import sys
from datetime import date
from decimal import Decimal

import pytest

from eshopclaude import settings
from eshopclaude.s10_prompt_precision import review
from eshopclaude.s10_prompt_precision.review import (
    CHANGE,
    CHANGED_FILES,
    PROMPT_FILES,
    SEVERITIES,
    change_text,
    findings_of,
    known_problems,
    review_request,
    severity_of,
    system_prompt,
)

FIRST = system_prompt("first_prompt")
SECOND = system_prompt("second_prompt")
CATEGORIES = ("behavior", "comments", "customer data", "tests")
IN_MAY = date(2030, 5, 10)


def part(text: str, title: str) -> str:
    """One part of the second prompt, up to the next title."""
    return text.split(f"## {title}\n")[1].split("\n## ")[0]


def examples() -> list[str]:
    """The examples of the second prompt."""
    return re.findall(r"<example>\n(.*?)</example>", SECOND, flags=re.S)


def load_vouchers(source: str | None = None):
    """The changed module, or a changed text of it."""
    path = CHANGE / CHANGED_FILES[0]
    spec = importlib.util.spec_from_file_location("vouchers", path)
    module = importlib.util.module_from_spec(spec)
    if source is None:
        source = path.read_text(encoding="utf-8")
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module


def basket(total: str = "200.00") -> dict:
    return {"total": Decimal(total), "customerEmail": "anna@example.com"}


# The two prompts


def test_the_first_prompt_is_three_lines_of_general_advice():
    assert len(FIRST.splitlines()) == 3
    assert "comments are accurate" in FIRST
    assert "Be conservative" in FIRST and "high confidence" in FIRST
    for title in ("## Report", "## Skip", "## Severity", "<example>"):
        assert title not in FIRST


def test_the_second_prompt_says_what_to_report_and_what_to_skip():
    report = part(SECOND, "Report")
    names = re.findall(r"^- \*\*([\w ]+):\*\* \S", report, flags=re.M)
    assert tuple(names) == CATEGORIES
    assert "says something that the code does not do" in report
    skip = part(SECOND, "Skip")
    assert "Style" in skip and "patterns of this team" in skip
    assert len(re.findall(r"^  - ", skip, flags=re.M)) == 3


def test_each_severity_has_its_meaning_and_an_example_of_code():
    lines = [
        line for line in part(SECOND, "Severity").splitlines()
        if line.startswith("- ")
    ]
    assert len(lines) == len(SEVERITIES)
    for line, name in zip(lines, SEVERITIES):
        assert line.startswith(f"- **{name}:** ")
        assert re.search(r"Example: .*`[^`]+`", line)


def test_the_second_prompt_has_no_word_of_general_caution():
    for words in ("conservative", "confiden", "careful"):
        assert words not in SECOND.lower()


def test_the_two_examples_show_a_finding_and_its_reason():
    assert len(examples()) == 2
    for text in examples():
        finding, reason = text.split("The one finding:\n")[1].split(
            "\nThe reason: "
        )
        found = findings_of(finding)
        assert len(found) == 1 and len(reason) > 80
        fields = found[0]["fields"]
        assert list(fields) == [
            "category", "severity", "issue", "fix",
        ]
        assert fields["category"] in CATEGORIES
        assert severity_of(found[0]) in SEVERITIES
        # The place of the finding is a line that the example shows.
        shown, number = text, found[0]["line"]
        assert re.search(rf"^{number} ", shown, flags=re.M)


def test_no_example_is_a_line_of_the_change():
    changed = {
        line.strip()
        for path in CHANGED_FILES
        for line in (CHANGE / path).read_text(encoding="utf-8").splitlines()
        if len(line.strip()) > 12
    }
    for text in examples():
        assert "basket" not in text and "voucher" not in text
        for line in text.splitlines():
            assert re.sub(r"^\d+ +", "", line).strip() not in changed


# The request


def test_only_the_system_prompt_differs():
    first = review_request("first_prompt")
    second = review_request("second_prompt")
    assert first["model"] == settings.MODEL
    assert first.pop("system") == FIRST
    assert second.pop("system") == SECOND
    assert first == second


def test_the_model_gets_the_change_with_the_numbers_of_its_lines():
    text = review_request("first_prompt")["messages"][0]["content"]
    assert text.startswith(review.QUESTION) and text.endswith("</change>")
    for path in CHANGED_FILES:
        assert f'<file path="{path}">' in text
        source = (CHANGE / path).read_text(encoding="utf-8")
        for number, line in enumerate(source.splitlines(), start=1):
            assert f"{number:3d} {line}".rstrip() in text


def test_the_model_does_not_get_the_known_problems():
    text = change_text() + FIRST + SECOND
    for one in known_problems():
        assert one["id"] not in text and one["problem"] not in text


# The findings of an answer


def test_findings_are_read_in_the_forms_that_a_model_uses():
    answer = (
        "Two findings.\n\n"
        "1. **services/basket/vouchers.py:35**: The last day.\n"
        "   It is refused.\n"
        "`services/basket/vouchers.py:49-50`\n"
        "**Severity:** important\n"
        "- Suggested fix: Leave the address out.\n"
    )
    first, second = findings_of(answer)
    assert (first["file"], first["line"]) == (CHANGED_FILES[0], 35)
    assert "It is refused." in first["text"]
    assert first["fields"] == {} and severity_of(first) == ""
    assert second["line"] == 49 and severity_of(second) == "important"
    assert second["fields"]["fix"] == "Leave the address out."


@pytest.mark.parametrize(
    "line",
    [
        "services/basket/vouchers.py:35",
        "### 1. `services/basket/vouchers.py:35`: The last day",
        "**Location:** services/basket/vouchers.py:35",
        "**[High] services/basket/vouchers.py:35**",
        "- **vouchers.py, line 35**: The last day",
        "| 1 | services/basket/vouchers.py:35 | High |",
        "services/basket/vouchers.py, lines 34-35: The last day",
    ],
)
def test_a_place_is_read_in_many_forms(line):
    found = findings_of(line)
    assert [one["file"] for one in found] == [CHANGED_FILES[0]]
    assert found[0]["line"] in (34, 35)


@pytest.mark.parametrize(
    "line",
    [
        "The log line in services/basket/vouchers.py:49 is a problem.",
        "Suggested fix: services/basket/vouchers.py:35 needs >.",
        "Fix: services/basket/vouchers.py:35 needs >.",
        "See services/basket/vouchers.py:35 again.",
    ],
)
def test_a_place_inside_a_sentence_starts_no_finding(line):
    start = "services/basket/vouchers.py:35\n"
    assert len(findings_of(start + line)) == 1


@pytest.mark.parametrize(
    ("line", "severity"),
    [
        ("**Severity:** Important (money)", "important"),
        ("SEVERITY: nit.", "nit"),
        ("Severity: High", "high"),
    ],
)
def test_a_severity_is_read_from_its_first_word(line, severity):
    found = findings_of("vouchers.py:35\n" + line + "\n**Fix:** Use >.")
    assert severity_of(found[0]) == severity
    assert found[0]["fields"]["fix"] == "Use >."


def test_an_answer_without_a_place_has_no_finding():
    assert findings_of("No findings.") == []
    assert findings_of("The file vouchers.py looks good.") == []
    assert review.says_no_findings("**No findings.**\n")
    assert not review.says_no_findings("The file vouchers.py looks good.")


# The change holds the four known problems, and its own tests pass


def test_the_places_of_the_known_problems_are_right():
    texts = {
        "last_day_refused": "today >=",
        "second_voucher": "one voucher only",
        "email_in_log": "customerEmail",
        "no_test_for_minimum": 'v["minimum"]',
    }
    problems = known_problems()
    assert [one["id"] for one in problems] == list(texts)
    for one in problems:
        lines = (CHANGE / one["file"]).read_text("utf-8").splitlines()
        shown = "\n".join(lines[number - 1] for number in one["lines"])
        assert texts[one["id"]] in shown
        assert one["severity"] in SEVERITIES


def test_the_last_day_does_not_count_but_the_comment_says_so():
    vouchers = load_vouchers()
    last_day = vouchers.VOUCHERS["WELCOME10"]["last_day"]
    assert vouchers.discount(Decimal("80.00"), "WELCOME10", last_day) == 0


def test_a_second_voucher_takes_money_off_again():
    vouchers = load_vouchers()
    one = basket()
    vouchers.apply_voucher(one, "DESK25", IN_MAY)
    assert one["total"] == Decimal("150.00")
    vouchers.apply_voucher(one, "DESK25", IN_MAY)
    assert one["total"] == Decimal("112.50")


def test_the_log_line_holds_the_email_address(caplog):
    with caplog.at_level(logging.INFO, logger="basket.vouchers"):
        load_vouchers().apply_voucher(basket(), "WELCOME10", IN_MAY)
    assert "anna@example.com" in caplog.text


def own_tests(module, monkeypatch) -> list:
    """The tests of the change, ready to run against a module."""
    monkeypatch.setitem(sys.modules, "vouchers", module)
    path = CHANGE / CHANGED_FILES[1]
    space: dict = {}
    exec(compile(path.read_text("utf-8"), str(path), "exec"), space)
    return [one for name, one in space.items() if name.startswith("test_")]


def test_no_test_of_the_change_runs_the_branch_of_the_minimum(monkeypatch):
    source = (CHANGE / CHANGED_FILES[0]).read_text(encoding="utf-8")
    branch = '    if total < v["minimum"]:\n        return ZERO\n'
    assert source.count(branch) == 1
    for text in (source, source.replace(branch, "")):
        tests = own_tests(load_vouchers(text), monkeypatch)
        assert len(tests) == 5
        for one in tests:
            one()


@pytest.mark.parametrize(
    "branch",
    [
        "    if v is None:\n        return ZERO\n",
        '    if today >= v["last_day"]:\n        return ZERO\n',
        "    if amount == ZERO:\n        return basket\n",
    ],
)
def test_every_other_branch_of_the_change_has_its_test(branch, monkeypatch):
    source = (CHANGE / CHANGED_FILES[0]).read_text(encoding="utf-8")
    assert source.count(branch) == 1
    tests = own_tests(load_vouchers(source.replace(branch, "")), monkeypatch)
    failed = 0
    for one in tests:
        try:
            one()
        except (AssertionError, TypeError):
            failed += 1
    assert failed >= 1


def test_the_prompt_files_are_the_two_files_of_the_folder():
    folder = review.HERE / "prompts"
    names = sorted(f"prompts/{path.name}" for path in folder.iterdir())
    assert names == sorted(PROMPT_FILES.values())
    assert json.dumps(known_problems())  # plain data
