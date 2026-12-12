# Prompt 01: the starting point (tag `s00-start`)

You are building the code repository of a course on the Claude Certified Architect Foundations exam. This prompt builds the starting point: sample data of an online shop, an empty Python package, and one test file. It builds no agent code.

## Rules

1. Work only in this folder, the root of the repository. Use the commands as they are written here.
2. Create exactly the files of this prompt. No other file, no extra feature, no agent code.
3. Copy the content of the blocks "exact content" as it is. Do not change a name, a number or a date.
4. The Python command on this computer is `python`. Do not create a virtual environment here: this computer has the packages in its own Python. The README tells a student to use one.
5. When a command fails, stop and tell me the error. Do not work around it.
6. Do not push. I push myself.
7. If git says that `user.name` or `user.email` is not set, stop and tell me. Do not set them yourself.

## Step 1: check the tools

Run `python --version` and `git --version`. Python must be 3.10 or newer. Run `git status`: the folder is a git repository on the branch `main`, with no commit yet.

## Step 2: the files of the root

### `.gitignore`

A `.gitignore` for a Python project: `__pycache__/`, `*.pyc`, `.pytest_cache/`, `*.egg-info/`, `build/`, `dist/`, `.venv/`, `venv/`, `.env`, `.idea/`, `.vscode/`. Also ignore `.claude/settings.local.json`.

### `.gitattributes` (exact content)

```text
* text=auto
```

### `pyproject.toml` (exact content)

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "eshopclaude-architect"
version = "0.1.0"
description = "The code of the course Claude Certified Architect Foundations (CCAR-F) in Practice"
requires-python = ">=3.10"
dependencies = []

[project.optional-dependencies]
dev = ["pytest>=8"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
addopts = "--import-mode=importlib"
```

### `README.md` (exact content)

````markdown
# EShopClaudeArchitect

The code of the course **Claude Certified Architect Foundations (CCAR-F) in Practice** by Mehmet Ozkaya.

Each example shows one design decision of the exam guide (version 1.2) as code, on one case: EShopClaude, an online shop built as microservices.

## What is real, and what the course adds

- **The shop is real.** It has three services (Catalog, Basket, Ordering) and a storefront. Its code is in the repository [EShopClaude](https://github.com/mehmetozkaya/EShopClaude).
- **This repository does not run the shop.** It holds sample data in the shape of the shop's data, in `data/`.
- `data/products.json` holds the same eight products as the Catalog service. `data/orders.json` has the shape of an order of the Ordering service.
- **The course adds what the support case needs and the shop does not have:** `data/customers.json`, the fields `status`, `shippedAt` and `deliveredAt` of an order, and `data/refund_policy.md`.
- **The agents are examples.** In the tests the model is a script: prepared responses in the shape of the API. So the tests need no API key and no network.

## Set-up, once

You need Python 3.10 or newer, and Git.

```text
git clone https://github.com/mehmetozkaya/EShopClaudeArchitect.git
cd EShopClaudeArchitect
```

Create a virtual environment for the repository, and install the packages into it.

Windows (PowerShell):

```text
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

macOS and Linux:

```text
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first. Activate the environment again in every new terminal, before you run a command of this repository.

## Run the tests

```text
python -m pytest -q
```

Every test passes. The folder `test-runs/` holds the output of this command for every checkpoint.

## Checkpoints

A checkpoint is a git tag. A lecture names its tag, and `git checkout <tag>` gives you the code of that lecture.

| Tag | What it holds |
| --- | --- |
| `s00-start` | The starting point: the data files, an empty package and one test file |

## Folders

| Folder | What it holds |
| --- | --- |
| `data/` | The sample data of the shop: products, customers, orders and the refund policy |
| `src/eshopclaude/` | The Python package of the examples. It grows with the sections of the course |
| `tests/` | The tests. Every test runs without an API key |
| `prompts/` | The prompts with which this repository was built with Claude Code |
| `test-runs/` | The output of the build command and the test command, one file per checkpoint |

More folders come with the later sections: `exercises/`, `labs/`, `live/`, `team-setup/` and `ci/`.

## How this repository was built

With Claude Code, one checkpoint at a time, from the prompt files in `prompts/`.
````

## Step 3: the data files

Create the folder `data` with these four files. Write the JSON files as UTF-8, with an indent of 2 spaces.

### `data/products.json` (exact content)

```json
[
  { "id": 1, "name": "Wireless Mouse", "description": "Ergonomic 2.4 GHz wireless mouse with silent clicks.", "price": 24.99 },
  { "id": 2, "name": "Mechanical Keyboard", "description": "Tenkeyless keyboard with tactile brown switches.", "price": 89.00 },
  { "id": 3, "name": "USB-C Hub", "description": "7-in-1 hub with HDMI, USB-A, SD and 100 W pass-through.", "price": 39.50 },
  { "id": 4, "name": "27\" Monitor", "description": "27-inch QHD IPS monitor, 75 Hz, adjustable stand.", "price": 249.00 },
  { "id": 5, "name": "Noise-Cancelling Headphones", "description": "Over-ear Bluetooth headphones with 30-hour battery.", "price": 179.99 },
  { "id": 6, "name": "Laptop Stand", "description": "Aluminium stand that raises the screen to eye level.", "price": 34.95 },
  { "id": 7, "name": "Webcam HD", "description": "1080p webcam with dual microphones and privacy cover.", "price": 59.00 },
  { "id": 8, "name": "Desk Mat", "description": "Large 90 × 40 cm water-resistant desk mat.", "price": 19.90 }
]
```

### `data/customers.json` (exact content)

```json
[
  { "buyerId": "buyer-1001", "name": "Anna Keller", "email": "anna.keller@example.com" },
  { "buyerId": "buyer-1002", "name": "David Okafor", "email": "david.okafor@example.com" },
  { "buyerId": "buyer-1003", "name": "Maria Rossi", "email": "maria.rossi@example.com" },
  { "buyerId": "buyer-1004", "name": "Maria Rossi", "email": "m.rossi@example.org" },
  { "buyerId": "buyer-1005", "name": "Kenji Tanaka", "email": "kenji.tanaka@example.com" }
]
```

Two customers have the same name on purpose. Keep both.

### `data/orders.json` (exact content)

```json
[
  {
    "id": 5001, "buyerId": "buyer-1001", "createdAt": "2026-11-28T09:14:00Z", "total": 108.90,
    "status": "Shipped", "shippedAt": "2026-11-30T15:20:00Z", "deliveredAt": null,
    "lines": [
      { "id": 1, "orderId": 5001, "productId": 2, "productName": "Mechanical Keyboard", "unitPrice": 89.00, "quantity": 1 },
      { "id": 2, "orderId": 5001, "productId": 8, "productName": "Desk Mat", "unitPrice": 19.90, "quantity": 1 }
    ]
  },
  {
    "id": 5002, "buyerId": "buyer-1001", "createdAt": "2026-10-03T18:02:00Z", "total": 49.98,
    "status": "Delivered", "shippedAt": "2026-10-05T08:30:00Z", "deliveredAt": "2026-10-07T12:10:00Z",
    "lines": [
      { "id": 3, "orderId": 5002, "productId": 1, "productName": "Wireless Mouse", "unitPrice": 24.99, "quantity": 2 }
    ]
  },
  {
    "id": 5003, "buyerId": "buyer-1002", "createdAt": "2026-11-20T11:45:00Z", "total": 179.99,
    "status": "Delivered", "shippedAt": "2026-11-21T09:00:00Z", "deliveredAt": "2026-11-24T14:35:00Z",
    "lines": [
      { "id": 4, "orderId": 5003, "productId": 5, "productName": "Noise-Cancelling Headphones", "unitPrice": 179.99, "quantity": 1 }
    ]
  },
  {
    "id": 5004, "buyerId": "buyer-1002", "createdAt": "2026-11-25T20:17:00Z", "total": 78.90,
    "status": "Delivered", "shippedAt": "2026-11-26T10:05:00Z", "deliveredAt": "2026-11-29T16:40:00Z",
    "lines": [
      { "id": 5, "orderId": 5004, "productId": 7, "productName": "Webcam HD", "unitPrice": 59.00, "quantity": 1 },
      { "id": 6, "orderId": 5004, "productId": 8, "productName": "Desk Mat", "unitPrice": 19.90, "quantity": 1 }
    ]
  },
  {
    "id": 5005, "buyerId": "buyer-1003", "createdAt": "2026-11-18T08:26:00Z", "total": 677.99,
    "status": "Delivered", "shippedAt": "2026-11-19T13:15:00Z", "deliveredAt": "2026-11-23T11:20:00Z",
    "lines": [
      { "id": 7, "orderId": 5005, "productId": 4, "productName": "27\" Monitor", "unitPrice": 249.00, "quantity": 2 },
      { "id": 8, "orderId": 5005, "productId": 5, "productName": "Noise-Cancelling Headphones", "unitPrice": 179.99, "quantity": 1 }
    ]
  },
  {
    "id": 5006, "buyerId": "buyer-1004", "createdAt": "2026-12-01T16:50:00Z", "total": 74.45,
    "status": "Processing", "shippedAt": null, "deliveredAt": null,
    "lines": [
      { "id": 9, "orderId": 5006, "productId": 3, "productName": "USB-C Hub", "unitPrice": 39.50, "quantity": 1 },
      { "id": 10, "orderId": 5006, "productId": 6, "productName": "Laptop Stand", "unitPrice": 34.95, "quantity": 1 }
    ]
  },
  {
    "id": 5007, "buyerId": "buyer-1005", "createdAt": "2026-09-10T07:55:00Z", "total": 89.00,
    "status": "Delivered", "shippedAt": "2026-09-11T09:40:00Z", "deliveredAt": "2026-09-14T15:05:00Z",
    "lines": [
      { "id": 11, "orderId": 5007, "productId": 2, "productName": "Mechanical Keyboard", "unitPrice": 89.00, "quantity": 1 }
    ]
  },
  {
    "id": 5008, "buyerId": "buyer-1005", "createdAt": "2026-12-02T13:33:00Z", "total": 99.44,
    "status": "Shipped", "shippedAt": "2026-12-04T10:10:00Z", "deliveredAt": null,
    "lines": [
      { "id": 12, "orderId": 5008, "productId": 1, "productName": "Wireless Mouse", "unitPrice": 24.99, "quantity": 1 },
      { "id": 13, "orderId": 5008, "productId": 3, "productName": "USB-C Hub", "unitPrice": 39.50, "quantity": 1 },
      { "id": 14, "orderId": 5008, "productId": 6, "productName": "Laptop Stand", "unitPrice": 34.95, "quantity": 1 }
    ]
  }
]
```

### `data/refund_policy.md` (exact content)

```markdown
# EShopClaude refund policy

Sample policy of this course. The real shop has no refund feature.

1. A customer can ask for a refund within 30 days after the delivery of an order.
2. An order that is not delivered yet cannot be refunded. It can be cancelled while its status is Processing.
3. A refund goes to the customer who placed the order, and to no one else.
4. The support agent can refund up to 500 US dollars for one order. A refund above 500 US dollars is decided by a person of the support team.
5. If the price of a product drops in our own shop within 14 days after the order, the customer gets the difference back.
6. A case that this policy does not cover is decided by a person of the support team.
```

## Step 4: the package

Create the package `src/eshopclaude` with two files.

- `src/eshopclaude/__init__.py`: one docstring, "The examples of the course Claude Certified Architect Foundations (CCAR-F) in Practice." No code.
- `src/eshopclaude/shop_data.py`: it reads the data files. Standard library only. It has:
  - `DATA_DIR`: the folder `data` in the root of the repository, found from the place of this file with `pathlib`.
  - `load_products()`, `load_customers()` and `load_orders()`: each returns the list of dictionaries of its JSON file. Read the file as UTF-8.
  - `load_refund_policy()`: returns the text of `refund_policy.md`.
  - A short docstring for the module and for each function. Type hints. No class, no cache, no other function.

## Step 5: the test file

Create `tests/test_shop_data.py`. It uses `eshopclaude.shop_data` and the standard library only. One test function for each line below, with a name that says what it checks:

1. The catalog has eight products, and each has `id`, `name`, `description` and `price`.
2. Every customer has `buyerId`, `name` and `email`, and no two customers have the same `buyerId` or the same `email`.
3. Every order belongs to a customer of `customers.json`.
4. The `total` of every order is the sum of `unitPrice` times `quantity` of its lines, rounded to two decimals.
5. Every order line names a product of the catalog, with the same `productName` and the same `unitPrice` as the catalog's `name` and `price`.
6. The `status` of every order is `Processing`, `Shipped` or `Delivered`. A Processing order has no `shippedAt` and no `deliveredAt`. A Shipped order has a `shippedAt` and no `deliveredAt`. A Delivered order has both.
7. The refund policy is not empty, and it names the 30 days and the 500 US dollars.

## Step 6: install, build and test

Run these three commands, in this order:

```text
python -m pip install -e ".[dev]"
python -m compileall -q src
python -m pytest -q
```

The second command prints nothing. The third command must end with `7 passed`. If a test fails, fix the code or the test, never the data files, and run the commands again.

## Step 7: keep the output

Create the file `test-runs/s00-start.txt`. It holds, in this order: the date and time of the run, the output of `python --version`, the line `python -m compileall -q src` with its exit code, and the line `python -m pytest -q` with its full output. The output must be what the commands printed on this computer. Do not type it yourself: run the commands and write their output into the file.

## Step 8: commit and tag

```text
git add -A
git commit -m "s00-start: the starting point with the shop data, an empty package and one test file"
git tag s00-start
```

Do not push.

## Step 9: report

Tell me, in a few lines:

1. The files that you created.
2. The last line of the test run.
3. The output of `git log --oneline -1` and of `git tag`.
4. Anything that did not go as this prompt says.
