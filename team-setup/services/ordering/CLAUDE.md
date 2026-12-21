# The Ordering service

The Ordering service creates an order from a basket, and it keeps the status of the order.

- An order is never deleted: its status becomes cancelled.
- The payment rules of this service: @../../docs/standards/payments.md
