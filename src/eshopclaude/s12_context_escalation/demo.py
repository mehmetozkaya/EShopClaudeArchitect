"""Show the parts of the context, without a model.

Start it with: python -m eshopclaude.s12_context_escalation.demo
It prints an order before and after the trim, the block with the case
facts, and the window with the latest messages.
"""

import json
import sys

from eshopclaude.s12_context_escalation.context_builder import split_history
from eshopclaude.s12_context_escalation.long_case import full_orders, replay
from eshopclaude.s12_context_escalation.order_fields import (
    count_values,
    trim_order,
)


def report() -> list[str]:
    """The lines of the demo."""
    order = full_orders()[5011]
    trimmed = trim_order(order)
    case = replay()
    older, latest = split_history(case.messages)
    size = {
        name: len(json.dumps(replay(kind).messages))
        for name, kind in (("full", False), ("trimmed", True))
    }
    return [
        "Order 5011",
        f"  from the service: {count_values(order)} values, "
        f"{len(json.dumps(order))} characters",
        f"  in the context:   {count_values(trimmed)} values, "
        f"{len(json.dumps(trimmed))} characters",
        f"  {json.dumps(trimmed)}",
        "",
        case.facts.to_text(),
        "",
        f"The conversation: {len(case.messages)} messages",
        f"  with full tool results:    {size['full']} characters",
        f"  with trimmed tool results: {size['trimmed']} characters",
        f"  into the summary: messages 1 to {len(older)}",
        f"  as they are:      messages {len(older) + 1} "
        f"to {len(case.messages)}",
        f"  the window starts with: {latest[0]['content']}",
    ]


if __name__ == "__main__":
    print("\n".join(report()))
    sys.exit(0)
