# Rule: deployment

- Only the pipeline deploys. Nobody deploys from a laptop.
- A database change ships as a migration, before the code that needs it.
