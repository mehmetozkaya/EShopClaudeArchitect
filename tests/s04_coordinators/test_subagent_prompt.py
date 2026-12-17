"""Tests of the findings and of the subagent prompt. No model call."""

import json

from eshopclaude.s04_coordinators.findings import load_findings
from eshopclaude.s04_coordinators.research_tools import document_head
from eshopclaude.s04_coordinators.subagent_prompt import (
    FINDINGS_HEAD,
    REPORT_WRITER_PROMPT,
    TASK,
    WEAK_PROMPT,
    build_subagent_prompt,
    build_writer_options,
    findings_in_prompt,
    missing_from_prompt,
)
from eshopclaude.shop_data import load_supplier_document

ALL_IDS = ["F1", "F2", "F3", "F4", "F5", "F6"]


def test_six_findings_each_with_content_and_source():
    findings = load_findings()
    assert [finding.id for finding in findings] == ALL_IDS
    for finding in findings:
        assert finding.claim and finding.excerpt
        assert finding.document and finding.section and finding.date


def test_every_excerpt_stands_word_for_word_in_its_document():
    for finding in load_findings():
        text = load_supplier_document(finding.document)
        assert finding.excerpt in text
        assert finding.date == document_head(finding.document)["date"]


def test_the_full_prompt_holds_every_finding_with_its_source():
    findings = load_findings()
    prompt = build_subagent_prompt(findings)
    assert missing_from_prompt(prompt, findings) == []


def test_the_prompt_keeps_content_apart_from_metadata():
    prompt = build_subagent_prompt(load_findings())
    for item in findings_in_prompt(prompt):
        assert sorted(item) == ["claim", "excerpt", "id", "source"]
        assert sorted(item["source"]) == ["date", "document", "section"]


def test_a_finding_that_is_left_out_is_reported():
    findings = load_findings()
    without_f3 = [finding for finding in findings if finding.id != "F3"]
    prompt = build_subagent_prompt(without_f3)
    assert missing_from_prompt(prompt, findings) == ["F3"]


def test_a_finding_that_lost_its_source_is_reported():
    findings = load_findings()
    items = findings_in_prompt(build_subagent_prompt(findings))
    del items[1]["source"]
    prompt = f"{TASK}\n{FINDINGS_HEAD}\n{json.dumps(items)}\n"
    assert missing_from_prompt(prompt, findings) == ["F2"]


def test_the_weak_prompt_holds_no_finding():
    findings = load_findings()
    assert findings_in_prompt(WEAK_PROMPT) == []
    assert missing_from_prompt(WEAK_PROMPT, findings) == ALL_IDS


def test_the_task_has_its_four_parts():
    for part in ["Objective:", "Output format:", "Sources:", "Boundaries:"]:
        assert part in TASK


def test_the_report_writer_has_no_tool_and_its_own_system_prompt():
    options = build_writer_options()
    assert options.tools == []
    assert options.allowed_tools == []
    assert options.system_prompt == REPORT_WRITER_PROMPT
    assert options.max_turns == 2
    assert options.setting_sources == []
