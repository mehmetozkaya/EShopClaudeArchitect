"""The merge keeps every source, every date and both sides of a conflict."""

from dataclasses import replace

import pytest

from eshopclaude.s13_reliability.claims import (
    Claim,
    Source,
    load_reports,
    missing_parts,
    read_claims,
)
from eshopclaude.s13_reliability.merge import (
    CHANGED,
    CONTESTED,
    ESTABLISHED,
    ONE_SOURCE,
    lost_claims,
    merge,
)
from eshopclaude.s13_reliability.merge_demo import main, report
from eshopclaude.shop_data import DATA_DIR


def claim(value, publisher="A", date="2026-10-01", **changes):
    source = Source(f"{publisher}-{date}.md", "x", publisher, date, "x")
    one = Claim("S", "delivery time", value, "days", "words", source)
    return replace(one, **changes)


@pytest.fixture(name="claims")
def claims_fixture():
    return [
        one for records in load_reports().values()
        for one in read_claims(records)[0]
    ]


def status(*claims):
    entries = merge(list(claims))
    assert len(entries) == 1
    return entries[0].status()


def test_every_excerpt_stands_in_its_document(claims):
    assert len(claims) == 9
    for one in claims:
        folder = "suppliers"
        if one.source.address.startswith("https://"):
            folder = "web_pages"
        path = DATA_DIR / folder / one.source.document
        text = path.read_text(encoding="utf-8")
        assert one.excerpt in text
        assert one.source.date in text
        assert one.source.publisher in text


def test_a_claim_without_its_source_goes_back():
    complete, incomplete = read_claims(load_reports()["web-searcher"])
    assert len(complete) == 3
    [(record, missing)] = incomplete
    assert record["value"] == 12
    assert missing == [
        "source.document", "source.address", "source.publisher",
        "source.date",
    ]


def test_a_claim_without_a_date_is_not_complete():
    record = load_reports()["web-searcher"][0]
    assert missing_parts(record) == []
    del record["source"]["date"]
    assert missing_parts(record) == ["source.date"]
    assert missing_parts({**record, "source": None, "excerpt": ""}) == [
        "excerpt", "source.document", "source.address", "source.publisher",
        "source.date", "source.basis",
    ]


def test_zero_is_a_value():
    record = load_reports()["web-searcher"][0]
    assert missing_parts({**record, "value": 0}) == []


def test_the_same_value_from_two_publishers_is_one_entry_with_both_sources():
    entries = merge([claim(45), claim(45, "B")])
    assert len(entries) == 1
    assert entries[0].status() == ESTABLISHED
    assert [one.source.publisher for one in entries[0].claims] == ["A", "B"]


def test_two_documents_of_one_publisher_are_one_source():
    assert status(claim(45), claim(45, date="2026-11-01")) == ONE_SOURCE


def test_two_publishers_with_two_values_are_contested():
    entry = merge([claim(10), claim(17, "B")])[0]
    assert entry.status() == CONTESTED
    assert list(entry.values()) == [10, 17]


def test_a_later_date_does_not_settle_a_conflict():
    assert status(claim(10), claim(17, "B", "2026-12-24")) == CONTESTED


def test_a_majority_does_not_settle_a_conflict():
    entry = merge([claim(10), claim(10, "B"), claim(17, "C")])[0]
    assert entry.status() == CONTESTED
    assert [len(one) for one in entry.values().values()] == [2, 1]


def test_a_new_value_of_the_same_publisher_is_a_change():
    old, new = claim(21, date="2026-10-02"), claim(14, date="2026-12-08")
    assert status(old, new) == CHANGED
    entry = merge([new, old])[0]  # the order of the reports says nothing
    assert list(entry.values()) == [21, 14]
    again = claim(21, date="2026-11-01")
    assert status(old, again, new) == CHANGED


def test_one_publisher_with_two_values_on_one_day_is_contested():
    assert status(claim(21), claim(14)) == CONTESTED


def test_a_value_that_comes_back_is_contested():
    back = claim(21, date="2026-12-01")
    assert status(claim(21), claim(14, date="2026-11-01"), back) == CONTESTED


def test_another_topic_is_another_entry():
    price = claim(10, topic="price per unit")
    assert len(merge([claim(10), price, claim(10, supplier="T")])) == 3


def test_two_units_stop_the_merge():
    with pytest.raises(ValueError, match="weeks and days"):
        merge([claim(21), claim(3, "B", unit="weeks")])


def test_the_same_claim_two_times_counts_one_time():
    assert len(merge([claim(10), claim(10)])[0].claims) == 1


def test_no_claim_gets_lost_on_the_way_to_the_report(claims):
    text = report(claims)
    assert lost_claims(claims, text) == []
    for one in claims:
        assert one.source.basis in text


@pytest.mark.parametrize("number", range(9))
def test_the_check_finds_every_claim_that_was_dropped(claims, number):
    dropped = claims[number]
    text = report([one for one in claims if one != dropped])
    assert lost_claims(claims, text) == [dropped]


def test_a_value_without_its_source_is_lost_too(claims):
    text = report(claims)
    for part in ("shenzhen_transit_times.md", "2026-10-20"):
        [lost] = lost_claims(claims, text.replace(part, "a web page"))
        assert lost.source.document == "shenzhen_transit_times.md"


def test_another_number_is_not_this_value(claims):
    [ten] = [one for one in claims if one.value == 10]
    text = report(claims).replace("    10 days: ", "    110 days: ")
    assert lost_claims(claims, text) == [ten]


def test_the_report_has_its_parts(claims):
    parts = {}
    for line in report(claims).splitlines():
        if line and not line.startswith(" "):
            part = parts.setdefault(line, [])
        elif line.startswith("  ") and not line.startswith("    "):
            part.append(line.strip())
    assert parts["WELL ESTABLISHED"] == ["Lotus Port, delivery time: 45 days"]
    assert parts["CONTESTED"] == [
        "Harbor Dock, delivery time: 10 days or 17 days"
    ]
    assert parts["CHANGED OVER TIME"] == [
        "Alder Peripherals, delivery time: 21 days, and later 14 days"
    ]
    assert len(parts["ONE SOURCE ONLY"]) == 3


def test_the_demo_names_the_claim_that_goes_back(capsys):
    main()
    text = capsys.readouterr().out
    assert "document-analyst: 6 claims" in text
    assert "web-searcher: 3 claims" in text
    assert "missing: source.document" in text
    assert text.endswith("into the report: 0\n")
