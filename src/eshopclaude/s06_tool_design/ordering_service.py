"""Stands in for the services behind the support tools.

The real shop has services that can be slow, and accounts that may
not do everything. This example has JSON files, and they never time
out. So this small class stands between the tools and the data. A
test, the demo or a lab run tells it to time out, or takes one
permission away. Nothing here calls a network.
"""

import json
from dataclasses import dataclass, field
from datetime import date
from typing import Any

# The sample data has its own calendar. In the shop it is this day,
# whenever you run the example. The refund policy counts from it.
SHOP_TODAY = date(2026, 12, 8)
MAX_ATTEMPTS = 2  # one call and one retry

READ_CUSTOMERS = "customers:read"
READ_ORDERS = "orders:read"
WRITE_REFUNDS = "refunds:write"
WRITE_TICKETS = "tickets:write"
ALL_PERMISSIONS = frozenset(
    {READ_CUSTOMERS, READ_ORDERS, WRITE_REFUNDS, WRITE_TICKETS}
)


class ServiceTimeout(Exception):
    """A service did not answer in time."""

    def __init__(self, tool: str, attempt: int) -> None:
        super().__init__(f"{tool} timed out, attempt {attempt}")
        self.tool = tool
        self.attempt = attempt  # timeouts of this same call, in a row


class PermissionMissing(Exception):
    """The account of the agent may not do this."""

    def __init__(self, tool: str, permission: str) -> None:
        super().__init__(f"{tool} needs the permission {permission}")
        self.tool = tool
        self.permission = permission


@dataclass
class OrderingService:
    """What a tool must pass before it reads or writes the data."""

    today: date = SHOP_TODAY
    granted: set[str] = field(default_factory=lambda: set(ALL_PERMISSIONS))
    # tool name -> how many of its next calls time out
    timeouts: dict[str, int] = field(default_factory=dict)
    # one call (tool and input) -> its timeouts in a row
    failed: dict[str, int] = field(default_factory=dict)

    def time_out(self, tool: str, times: int = 1) -> None:
        """Make the next calls of this tool time out."""
        self.timeouts[tool] = times

    def reach(self, tool: str, permission: str, args: dict[str, Any]) -> None:
        """One call of the service. It raises when the call fails."""
        if permission not in self.granted:
            raise PermissionMissing(tool, permission)
        call = f"{tool} {json.dumps(args, sort_keys=True)}"
        if self.timeouts.get(tool, 0) > 0:
            self.timeouts[tool] -= 1
            self.failed[call] = self.failed.get(call, 0) + 1
            raise ServiceTimeout(tool, self.failed[call])
        self.failed.pop(call, None)  # it answered: the count starts again

    def reset(self) -> None:
        """Back to a service that answers, with every permission."""
        self.today = SHOP_TODAY
        self.granted = set(ALL_PERMISSIONS)
        self.timeouts.clear()
        self.failed.clear()


service = OrderingService()
