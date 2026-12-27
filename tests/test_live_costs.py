"""The cost table of live/README.md, counted again from the kept files.

A student reads this table before a live run. So every kept live run has
a row in it, and every amount comes from the kept files.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "live"
README = (LIVE / "README.md").read_text(encoding="utf-8")
# US dollars for a million tokens in and out, at the time of the runs
PRICES = {"claude-opus-5-6": (4.00, 20.00), "claude-haiku-5-5": (0.10, 0.50)}
ROW = re.compile(r"^\| `([^`]+)/` \| (\d+\.\d\d) \|$", re.M)
TABLE = {name: float(amount) for name, amount in ROW.findall(README)}


def answers_in(part, model=None):
    """Every answer with its tokens, and the model that gave it."""
    if isinstance(part, dict):
        model = part.get("model") or part.get("asked_model") or model
        if "input_tokens" in part and "output_tokens" in part:
            yield model, part["input_tokens"], part["output_tokens"], str(part)
        for one in part.values():
            yield from answers_in(one, model)
    elif isinstance(part, list):
        for one in part:
            yield from answers_in(one, model)


def reported(run):
    """The cost that the Agent SDK or Claude Code has written down."""
    last = run["messages"][-1] if "messages" in run else run.get("result")
    return last.get("total_cost_usd") if isinstance(last, dict) else None


def cost_of(folder):
    """What the kept runs of one folder cost, in US dollars."""
    total, seen = 0.0, set()
    for path in sorted(folder.glob("*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        known = run.get("price") or reported(run)
        if known is not None:
            total += known
            continue
        half = 0.5 if "created_at" in run else 1.0  # a batch
        for model, tokens_in, tokens_out, text in answers_in(run):
            if text in seen:  # one answer, kept in two files
                continue
            seen.add(text)
            price_in, price_out = PRICES[model]
            total += half * tokens_in * price_in / 1_000_000
            total += half * tokens_out * price_out / 1_000_000
    return total


def test_every_kept_live_run_has_a_row_with_its_cost():
    folders = {one.name for one in LIVE.iterdir() if one.is_dir()}
    labs = {
        f"../labs/{one.parent.name}/recorded"
        for one in ROOT.glob("labs/*/recorded")
    }
    assert set(TABLE) == folders | labs


@pytest.mark.parametrize("name", TABLE)
def test_the_amount_comes_from_the_kept_files(name):
    assert f"{cost_of(LIVE / name):.2f}" == f"{TABLE[name]:.2f}"


def test_the_sum_is_the_sum_of_the_rows():
    assert f"| All together | {sum(TABLE.values()):.2f} |" in README


def test_the_readme_says_first_that_nobody_has_to_pay():
    part = README.split("## What a live run costs\n\n")[1]
    assert part.startswith("**You do not need to pay anything")
