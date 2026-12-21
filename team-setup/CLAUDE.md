# EShopClaude: the standards of the team

EShopClaude is an online shop. Catalog, Basket and Ordering are services, and a storefront calls them.

- Each service owns its data: a service never reads the data of another service.
- Keep a change small: one service in one pull request.
- Run the tests of a service before you say that a change is done.
- The topic rules are in `.claude/rules/`. Each service has its own `CLAUDE.md`.
