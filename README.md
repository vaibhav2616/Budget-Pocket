# Budget Pocket API

**Level 3 — Beginner Foundation**

A personal income and expense tracker powered by **FastAPI** and **SQLite (`sqlite3`)**, built to teach relational databases, parameterized SQL queries, and backend data aggregation.

![Budget Pocket Preview](preview.png)

## What You Will Learn

- Creating SQLite tables with `CHECK` constraints
- Writing SQL-injection-safe parameterized queries (`?` placeholders)
- Computing financial totals and category breakdowns using SQL `SUM` and `GROUP BY`
- Filtering records by month (`YYYY-MM`) and transaction type (`income` / `expense`)
- Rendering dynamic percentage bar charts using clean CSS & DOM APIs

## How to Run

```bash
pip install -r requirements.txt
python app.py
```

- Web UI: **http://127.0.0.1:8000**
- Interactive Swagger Docs: **http://127.0.0.1:8000/docs**

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/transactions` | List transactions (`?tx_type=`, `?category=`, `?month=YYYY-MM`) |
| `GET` | `/api/summary` | Return total income, expenses, net balance & category breakdown |
| `POST` | `/api/transactions` | Create a new transaction |
| `PUT` | `/api/transactions/{tx_id}` | Replace/update an existing transaction |
| `DELETE` | `/api/transactions/{tx_id}` | Delete a transaction |

## Running Tests

```bash
python -m pytest
```

## Next Challenges to Try

1. Add an "Edit" button in the ledger table wired to `PUT /api/transactions/{tx_id}`.
2. Add a monthly budget limit setting and warn the user when expenses exceed it.
3. Add a `GET /api/transactions/export` route that downloads all rows as CSV.
