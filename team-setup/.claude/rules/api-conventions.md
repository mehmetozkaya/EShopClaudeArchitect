# Rule: API conventions

- A route names a resource in the plural, such as `/orders` or `/products`.
- An error answer has a status code and a JSON body with `title` and `detail`.
- A change that breaks a client gets a new version of the route.
