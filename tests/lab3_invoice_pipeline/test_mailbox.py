"""The 100 documents of the batch, and the values that they print."""

import pytest

from eshopclaude.lab3_invoice_pipeline import mailbox as module
from eshopclaude.lab3_invoice_pipeline.compare import (
    MAY_BE_MISSING,
    differences,
    right_way,
)
from eshopclaude.lab3_invoice_pipeline.lab_tool import errors_of, lab_schema
from eshopclaude.lab3_invoice_pipeline.mailbox import FORMS, mailbox
from eshopclaude.s11_structured_output.batch_plan import CUSTOM_ID, PAGE_BREAK
from eshopclaude.s11_structured_output.extraction import schema_errors

MADE = mailbox()
SHORT = [one for one in MADE.values() if PAGE_BREAK not in one.text]


def test_there_are_100_documents_in_four_forms():
    assert len(MADE) == 100
    assert {f: sum(m.form == f for m in MADE.values()) for f in FORMS} == FORMS
    assert all(CUSTOM_ID.fullmatch(name) for name in MADE)
    numbers = {one.reading["invoice_number"] for one in MADE.values()}
    assert len(numbers) == 100
    assert mailbox() == MADE


def test_one_file_is_too_long_for_the_model():
    (long,) = [one for one in MADE.values() if one not in SHORT]
    assert long.name == "table-041"
    # a token has fewer than five characters in such a log
    assert len(long.text) > 5 * 1_000_000
    page, log = long.text.split(PAGE_BREAK)
    assert "INVOICE" in page
    assert "INVOICE" not in log


def test_a_reading_follows_the_schema_and_its_way_is_known(full):
    mistakes = set()
    for one in MADE.values():
        record = full(one.reading)
        assert schema_errors(record, lab_schema()) == []
        assert differences(one.reading, record) == []
        if errors_of(record):
            mistakes.add(one.name)
        if one.reading["conflict_detected"]:
            assert right_way(one.reading) == "person"
        fits = record["calculated_total"] == pytest.approx(
            one.reading["stated_total"]
        )
        wrong_total = one.name in ("table-020", "mail-012", "german-015")
        assert fits != wrong_total
    # a wrong amount of a line is an error, also with the flag
    assert mistakes == {"table-014", "mail-023"}
    wrong = [m.name for m in MADE.values() if m.reading["conflict_detected"]]
    assert wrong == [
        "table-014", "table-020", "mail-012", "mail-023", "german-015",
    ]


def test_a_document_prints_its_values_and_not_what_it_lacks():
    for one in SHORT:
        ours, text = one.reading, " ".join(one.text.split())
        assert ours["invoice_number"] in text
        if ours["order_number"]:
            assert ours["order_number"][3:] in text
        if ours["supplier_number"]:
            assert ours["supplier_number"] in text
        else:
            assert "S-10" not in text
        assert (ours["currency"] or "USD") in text or not ours["currency"]
        if ours["currency"] is None:
            assert "USD" not in text and "EUR" not in text
        total = f"{ours['stated_total']:,.2f}"
        if one.form == "german":
            total = total.translate(str.maketrans(",.", ".,"))
        assert total in text


def test_every_kind_of_gap_is_in_the_mailbox():
    for field in MAY_BE_MISSING:
        assert any(one.reading[field] is None for one in MADE.values())
    ways = [right_way(one.reading) for one in MADE.values()]
    assert (ways.count("accepted"), ways.count("person")) == (80, 20)


def test_no_document_has_two_lines_with_one_amount():
    # so the lines can be compared in any order
    for one in MADE.values():
        amounts = [line[-1] for line in one.reading["lines"]]
        assert len(set(amounts)) == len(amounts)


@pytest.mark.parametrize(
    ("arguments", "code", "words"),
    [
        ([], 0, "100 documents: table-001"),
        (["table-001"], 0, "INVOICE AP-2026-5001"),
        (["table-041"], 0, "a second page with 5,310,000 characters"),
        (["table-101"], 2, "Name one of them"),
    ],
)
def test_the_command_prints_a_document(arguments, code, words, capsys):
    assert module.main(arguments) == code
    assert words in capsys.readouterr().out
