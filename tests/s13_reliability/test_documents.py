"""The documents: the program knows what stands on every paper."""

import random

import pytest

from eshopclaude.s13_reliability.documents import (
    BY_HAND,
    FIELDS,
    KINDS,
    all_documents,
    labeled_documents,
    main,
    make,
    new_documents,
    scanned,
)


def test_there_are_60_labeled_and_30_new_documents():
    assert len(labeled_documents()) == 60
    assert len(new_documents()) == 30
    assert len(all_documents()) == 90
    texts = [one.text for one in all_documents().values()]
    assert len(set(texts)) == 90


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_has_the_same_number_of_documents(kind):
    assert sum(one.kind == kind for one in labeled_documents()) == 20
    assert sum(one.kind == kind for one in new_documents()) == 10


def test_the_same_number_gives_the_same_document():
    assert make("scan", 4) == make("scan", 4)


def test_every_paper_has_six_values():
    for one in all_documents().values():
        assert tuple(one.paper) == FIELDS
        assert one.paper["invoice_number"] and one.paper["stated_total"]


def test_only_a_scan_has_a_number_written_by_hand():
    for one in all_documents().values():
        by_hand = BY_HAND in one.text
        has_order = one.paper["order_number"] is not None
        assert by_hand == (one.kind == "scan" and has_order), one.name


def test_the_scanner_changed_five_order_numbers_of_twenty():
    wrong = [
        one.name for one in labeled_documents()
        if one.kind == "scan" and one.paper["order_number"]
        and BY_HAND + one.paper["order_number"] not in one.text
    ]
    assert wrong == ["scan-04", "scan-13", "scan-15", "scan-17", "scan-19"]


def test_in_our_print_a_digit_becomes_a_letter_and_never_another_digit():
    text = "TOTAL 1058 " * 400 + "\n"
    after = scanned(text, random.Random(1))
    for before, now in zip(text, after):
        assert before == now or now == "#" or not now.isdigit()
    assert "O" in after.replace("TOTAL", "") and "#" in after


def test_a_pdf_and_an_email_show_what_the_paper_says():
    for one in all_documents().values():
        if one.kind != "scan":
            assert one.paper["invoice_number"] in one.text
            assert f"{one.paper['stated_total']:,.2f}" in one.text


def test_the_command_prints_one_document(capsys):
    assert main(["scan-04"]) == 0
    text = capsys.readouterr().out
    assert BY_HAND + "PO-8069" in text  # what the scanner wrote
    assert "order_number     PO-8064" in text  # what stands on the paper
    assert main(["nothing"]) == 2
