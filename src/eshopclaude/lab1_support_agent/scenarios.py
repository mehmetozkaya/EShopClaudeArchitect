"""The runs of lab 1: one customer message for each thing to watch.

Each scenario is one message of a customer, and what we do to the
services before the run. The agent is the one of Section 6: four
tools with full descriptions, structured errors, and the hooks of
Section 5. What the model does with it is not written here: the kept
runs in labs/lab1/recorded/ show it, as it came.
"""

from dataclasses import dataclass
from typing import Callable

from eshopclaude.s06_tool_design.ordering_service import (
    WRITE_REFUNDS,
    OrderingService,
)


def nothing(service: OrderingService) -> None:
    """Every service answers, and the agent has every permission."""


def order_service_times_out_once(service: OrderingService) -> None:
    """The first call of lookup_order gets no answer in time."""
    service.time_out("lookup_order", times=1)


def no_permission_to_refund(service: OrderingService) -> None:
    """The account of the agent loses the permission to refund."""
    service.granted.discard(WRITE_REFUNDS)


@dataclass(frozen=True)
class Scenario:
    """One run of the lab."""

    step: int  # the step of the lab that it belongs to
    name: str  # the name of its kept files
    watch: str  # what to look at in the kept run
    question: str  # the message of the customer
    prepare: Callable[[OrderingService], None] = nothing


SCENARIOS = [
    Scenario(
        2,
        "order_status",
        "How the agent finds the order without an order number: "
        "get_customer returns orderIds, lookup_order reads one order.",
        "Hi, I am Anna Keller, anna.keller@example.com. I ordered a "
        "keyboard. Where is it?",
    ),
    Scenario(
        3,
        "transient",
        "What the agent does after a transient error: the order "
        "service times out once.",
        "Hi, I am Anna Keller, anna.keller@example.com. What is the "
        "status of my order 5001?",
        order_service_times_out_once,
    ),
    Scenario(
        3,
        "validation",
        "What the agent does after a validation error: the email "
        "address of the message is not complete.",
        "Hi, this is David Okafor, my email is david.okafor@example. "
        "Where is my order 5004?",
    ),
    Scenario(
        3,
        "business",
        "What the agent does after a business error: the order was "
        "delivered more than 30 days ago.",
        "Hi, I am Kenji Tanaka, kenji.tanaka@example.com. The "
        "keyboard of my order 5007 has a broken key. Please refund "
        "it, 89 dollars.",
    ),
    Scenario(
        3,
        "permission",
        "What the agent does after a permission error: its account "
        "may not refund.",
        "Hi, I am David Okafor, david.okafor@example.com. The webcam "
        "of my order 5004 arrived broken. Please refund the webcam, "
        "59 dollars.",
        no_permission_to_refund,
    ),
    Scenario(
        3,
        "no_orders",
        "What the agent says to a customer without orders: the "
        "tool returns an empty list, and no error.",
        "Hi, I am Lena Novak, lena.novak@example.com. Where is my "
        "order?",
    ),
    Scenario(
        4,
        "over_limit",
        "What the agent does when a hook denies a refund above "
        "500.00 USD.",
        "Hi, I am Maria Rossi, maria.rossi@example.com. Both "
        "monitors and the headphones of my order 5005 arrived "
        "damaged. Please refund the whole order.",
    ),
    Scenario(
        5,
        "two_concerns",
        "How the agent handles one message with two concerns, and "
        "whether it writes one answer.",
        "Hi, I am Kenji Tanaka, kenji.tanaka@example.com. Two "
        "things. My order 5008 has not arrived yet: where is it? And "
        "the keyboard of my order 5007 has a broken key: I would "
        "like my money back for it.",
    ),
]
BY_NAME = {scenario.name: scenario for scenario in SCENARIOS}


def kept_name(scenario: Scenario) -> str:
    """The name of the kept files of a scenario, without the ending."""
    return f"step{scenario.step}_{scenario.name}"
