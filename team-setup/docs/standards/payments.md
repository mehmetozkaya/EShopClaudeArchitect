# Standard: payments

- An amount is a decimal with two places, in the currency of the order.
- A refund never exceeds the amount that the customer paid.
- A payment call carries an idempotency key, so a retry cannot pay twice.
