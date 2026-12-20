# Centsible

A personal finance tracker for money in many currencies. Users sign up, record income and expenses, set monthly budgets, move MNT to KRW, view spending charts, and check exchange rates.

**Runtime environment:** PostgreSQL 16, Python 3.12 or newer (tested on 3.13), Flask 3, psycopg 3.

## Repository layout

```
README.md              this file
sql/schema.sql         creates all tables, constraints, and indexes
sql/seed.sql           fictional sample data
src/app.py             web application
src/demo.py            runs the demo situations and writes docs/test_results.txt
src/requirements.txt   Python libraries
docs/                  report (.tex and .pdf), ERD, spec workbook, user scenarios, test and EXPLAIN results
slides/                presentation (PDF)
.env.example           connection settings format (no password)
.gitignore             keeps secrets and local data out of the repository
```

## Setup

1. **Create the database.** Use any PostgreSQL 16 server, for example a local install:
   ```
   psql -U postgres -c "CREATE DATABASE centsible;"
   ```

2. **Create the tables** (run from the repository folder):
   ```
   psql -U postgres -d centsible -v ON_ERROR_STOP=1 -f sql/schema.sql
   ```

3. **Load the sample data** (fictional):
   ```
   psql -U postgres -d centsible -v ON_ERROR_STOP=1 -f sql/seed.sql
   ```

4. **Set the connection settings.** Copy `.env.example` to `.env` and fill in your own password, or set the variable directly. Do not commit the password.

   Windows (Command Prompt):
   ```
   set DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/centsible
   ```
   macOS or Linux:
   ```
   export DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/centsible"
   ```

5. **Install the Python libraries:**
   ```
   cd src
   pip install -r requirements.txt
   ```

## How to run

### Run the web application

```
cd src
python app.py
```

Open http://127.0.0.1:5000 in a browser. Log in with the sample account `demo.student@example.com` and password `demo-password-123`, or sign up with a new account.

### Run the demo situations

```
cd src
python demo.py
```

The script runs every check, prints PASS or FAIL for each one, and writes the results to `docs/test_results.txt`. The last line should read **18/18 checks passed**.

**Run it on a freshly loaded database only.** The demo creates users and balances, so a second run on the same database will fail. To start over:
```
psql -U postgres -c "DROP DATABASE centsible;"
psql -U postgres -c "CREATE DATABASE centsible;"
psql -U postgres -d centsible -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -U postgres -d centsible -v ON_ERROR_STOP=1 -f sql/seed.sql
```

## Demo situations

Each situation is also covered by a check in `demo.py`.

- **Normal run and result verification:** Sign up, record an income of 1,000,000 KRW and an expense of 15,000 KRW, confirm the balance is 985,000 KRW, delete the expense, and confirm the balance returns to 1,000,000 KRW.
- **Concurrent transactions:** 50 workers decrement one balance with a read-then-write method, which loses updates, then with one atomic `UPDATE`, which keeps all 50. Twenty transfers and twenty expenses then run at the same time on one account, and the final balances must match exactly (MNT 700, KRW 80).
- **Invalid input:** A negative amount, an unknown currency, a SQL injection string in the login form, a duplicate email, a short password, and a transfer larger than the balance are all rejected, and nothing is saved.
- **Interruption and rollback:** A transfer is stopped after the KRW balance changes. The error is raised, both balances return to their earlier values, and no transfer row is saved.

## Performance check

`docs/explain_results.txt` contains `EXPLAIN ANALYZE` output for 300,000 transactions. Before the indexes, the monthly list took 29.6 ms by a full table scan. After the indexes, it took 0.15 ms by an index scan.

## Demo video

https://youtu.be/drISlF_5-6E?si=iGPBKK1EVsbfqwpi
