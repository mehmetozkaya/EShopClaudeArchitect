# Rule: security

- A secret comes from the environment. It is never in a file of the repository.
- Do not open `.env` or a file in `secrets/`. The settings of the repository also deny it.
- Never print a token, a key or a password, also not in a test.
