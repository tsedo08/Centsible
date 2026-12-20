# Centsible

A personal finance tracker for money in many currencies. Users sign up, record income and expenses, set monthly budgets, move MNT to KRW, view spending charts, and check live exchange rates.

**Runtime environment:** PostgreSQL 16; Python 3.12 or newer (tested on 3.13); Flask 3, psycopg 3.

## How to run

1. Create the schema (creates all tables, constraints, and indexes):
   ```
   psql "postgresql://YOUR_ID@YOUR_HOST:5432/YOUR_DB" -f sql/schema.sql
   ```
2. Load the sample data (fictional):
   ```
   psql "postgresql://YOUR_ID@YOUR_HOST:5432/YOUR_DB" -f sql/seed.sql
   ```
3. Set the connection settings. Copy `.env.example` to `.env` and fill in your password, or export the variables:
   ```
   export DATABASE_URL="postgresql://YOUR_ID:YOUR_PASSWORD@YOUR_HOST:5432/YOUR_DB"
   export SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
   ```
4. Install and run the web app:
   ```
   cd src
   pip install -r requirements.txt
   python3 app.py
   ```
   Open http://127.0.0.1:5000 and log in with `demo.student@example.com` and password `demo-password-123`.

## How to run each demo situation

All four situations run with one command. Use a database created from `sql/schema.sql` and `sql/seed.sql`:
```
cd src
DATABASE_URL="postgresql://YOUR_ID:YOUR_PASSWORD@YOUR_HOST:5432/YOUR_DB" python3 demo.py
```
The script prints PASS or FAIL for each check and writes the results to `docs/test_results.txt`.

- **Normal run and result verification:** The script signs up a user, records an income and an expense, checks the balance and the dashboard, then deletes the expense and checks that the balance returns. In the browser, log in as the demo user and open the dashboard.
- **Concurrent transactions:** The script runs 50 decrements at the same time, first with a read-then-write method (which loses updates) and then with one atomic UPDATE (which keeps all of them). It also runs 20 transfers and 20 expenses at the same time on one account and checks that the final balances are exact.
- **Invalid input:** The script sends a negative amount, an unknown currency, a SQL injection string in the login form, a duplicate email, a short password, and a transfer larger than the balance. Each one is rejected and nothing is saved.
- **Interruption and rollback:** The script starts a transfer and stops it halfway, after the KRW balance changes. It then checks that both balances and the transfer table are unchanged.

Performance check: `docs/explain_results.txt` shows EXPLAIN ANALYZE output on 300,000 rows, before and after the indexes.

## Demo video

[Add the YouTube (Unlisted) or Google Drive link here]
