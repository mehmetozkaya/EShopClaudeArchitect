# Review instructions

These instructions are for the review of a pull request, and for nothing else. The standards of the team are in `CLAUDE.md`, in `docs/standards/` and in `.claude/rules/`.

## What important means here

A finding is important when the change breaks a standard of the team or the behaviour of a service: a refund above the payment, a tool error without its structured fields, customer data or a secret in a log line, real customer data in a test. Style and naming are a nit at most.

## Always check

- The standards and the rules that apply to a changed file. Read the file in full when the diff alone is not enough.
- A log line holds no email address, no customer name and no token.

## Do not report

- Formatting: the formatter of the team fixes it after every edit.
- A problem in a line that this pull request does not change.
- More than three nits in one review.
