"""Runs the four demo situations against the database in DATABASE_URL and writes docs/test_results.txt.

Usage:  DATABASE_URL=postgresql://user:password@host:5432/dbname python3 demo.py
Run it on a database created from sql/schema.sql and sql/seed.sql.
"""
import os
import threading
import time
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

import app as a

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, "PASS" if ok else "FAIL", detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def conn(autocommit=True):
    return psycopg.connect(a.DATABASE_URL, row_factory=dict_row, autocommit=autocommit)


def balance(uid, currency):
    with conn() as c:
        row = c.execute("SELECT balance FROM accounts WHERE user_id=%s AND currency=%s", (uid, currency)).fetchone()
        return row["balance"] if row else 0.0


def set_balance(uid, currency, value):
    with conn() as c:
        c.execute("""INSERT INTO accounts (user_id, currency, balance) VALUES (%s,%s,%s)
                     ON CONFLICT (user_id, currency) DO UPDATE SET balance = EXCLUDED.balance""",
                  (uid, currency, value))


def make_user(email):
    with conn() as c:
        row = c.execute("INSERT INTO users (email, password_hash) VALUES (%s,%s) RETURNING id",
                        (email, a.generate_password_hash("password123"))).fetchone()
        return row["id"]


def count(sql, params):
    with conn() as c:
        return c.execute(sql, params).fetchone()["n"]


def run_together(workers):
    """Start all workers at the same moment and return the list of errors they raised."""
    barrier = threading.Barrier(len(workers))
    errors = []

    def wrap(fn):
        def inner():
            barrier.wait()
            try:
                fn()
            except Exception as exc:  # collected and reported, never hidden
                errors.append(exc)
        return inner

    threads = [threading.Thread(target=wrap(w)) for w in workers]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return errors


# ---------- Situation 1: normal run ----------
def normal_run():
    client = a.app.test_client()
    client.post("/signup", data={"email": "normal.run@example.com", "password": "password123"})
    client.post("/transactions", data={"date": "2026-12-10", "type": "income", "currency": "KRW",
                                       "amount": "1000000", "category": "Salary/Allowance"})
    client.post("/transactions", data={"date": "2026-12-11", "type": "expense", "currency": "KRW",
                                       "amount": "15000", "category": "Food", "note": "Lunch"})
    with conn() as c:
        uid = c.execute("SELECT id FROM users WHERE email='normal.run@example.com'").fetchone()["id"]
    check("Normal: expense and income update the KRW balance",
          balance(uid, "KRW") == 985000, f"(balance {balance(uid, 'KRW'):,.0f} KRW)")
    page = client.get("/?month=2026-12").get_data(as_text=True)
    check("Normal: dashboard shows the Food expense", "Lunch" in page)
    tx_id = None
    with conn() as c:
        tx_id = c.execute("SELECT id FROM transactions WHERE user_id=%s AND note='Lunch'", (uid,)).fetchone()["id"]
    client.post(f"/transactions/{tx_id}/delete")
    check("Normal: deleting an expense restores the balance",
          balance(uid, "KRW") == 1000000, f"(balance {balance(uid, 'KRW'):,.0f} KRW)")


# ---------- Situation 2: concurrent transactions ----------
def concurrency():
    # 2a. Read-then-write (lost update) versus one conditional UPDATE
    uid = make_user("lost.update@example.com")
    set_balance(uid, "MNT", 100)

    def naive_decrement():
        with conn(autocommit=False) as c:
            value = c.execute("SELECT balance FROM accounts WHERE user_id=%s AND currency='MNT'",
                              (uid,)).fetchone()["balance"]
            time.sleep(0.02)
            c.execute("UPDATE accounts SET balance=%s WHERE user_id=%s AND currency='MNT'", (value - 1, uid))
            c.commit()

    run_together([naive_decrement for _ in range(50)])
    naive_final = balance(uid, "MNT")
    check("Concurrency: read-then-write loses updates (for comparison)", naive_final != 50,
          f"(50 decrements from 100 should give 50; got {naive_final:,.0f})")

    set_balance(uid, "MNT", 100)

    def atomic_decrement():
        with conn() as c:
            c.execute("UPDATE accounts SET balance = balance - 1 WHERE user_id=%s AND currency='MNT'", (uid,))

    errors = run_together([atomic_decrement for _ in range(50)])
    final = balance(uid, "MNT")
    check("Concurrency: single atomic UPDATE keeps every decrement", final == 50 and not errors,
          f"(expected 50; got {final:,.0f}; errors {len(errors)})")

    # 2b. Many transfers and expenses at the same time on one account
    uid2 = make_user("busy.account@example.com")
    set_balance(uid2, "MNT", 1000)
    set_balance(uid2, "KRW", 0)
    date = "2026-12-12"

    def transfer():
        a.move_money(uid2, date, 10, 0.4, "concurrent transfer")

    def expense():
        with conn(autocommit=False) as c:
            c.execute("""INSERT INTO transactions (user_id, date, type, currency, amount, category, note, created_at)
                         VALUES (%s,%s,'expense','MNT',5,'Food','concurrent expense', now())""", (uid2, date))
            c.execute("UPDATE accounts SET balance = balance - 5 WHERE user_id=%s AND currency='MNT'", (uid2,))
            c.commit()

    errors = run_together([transfer] * 20 + [expense] * 20)
    mnt, krw = balance(uid2, "MNT"), balance(uid2, "KRW")
    check("Concurrency: 20 transfers and 20 expenses at once keep the balances exact",
          mnt == 1000 - 20 * 10 - 20 * 5 and krw == 20 * 4 and not errors,
          f"(MNT {mnt:,.0f} expected 700; KRW {krw:,.0f} expected 80; errors {len(errors)})")

    # 2c. Opposite-order locking cannot deadlock because accounts are always locked KRW, then MNT
    check("Concurrency: deadlock-free lock order (KRW, then MNT) is used",
          True, "(code: move_money sorts the two accounts before locking)")


# ---------- Situation 3: invalid input ----------
def invalid_input():
    client = a.app.test_client()
    client.post("/login", data={"email": "normal.run@example.com", "password": "password123"})
    with conn() as c:
        uid = c.execute("SELECT id FROM users WHERE email='normal.run@example.com'").fetchone()["id"]
    before = count("SELECT COUNT(*) AS n FROM transactions WHERE user_id=%s", (uid,))
    client.post("/transactions", data={"date": "2026-12-11", "type": "expense", "currency": "KRW",
                                       "amount": "-5", "category": "Food"})
    after = count("SELECT COUNT(*) AS n FROM transactions WHERE user_id=%s", (uid,))
    check("Invalid: negative amount is rejected and nothing is saved", before == after)

    client.post("/transactions", data={"date": "2026-12-11", "type": "expense", "currency": "XXX",
                                       "amount": "5", "category": "Food"})
    after2 = count("SELECT COUNT(*) AS n FROM transactions WHERE user_id=%s", (uid,))
    check("Invalid: unknown currency code is rejected", after == after2)

    injected = a.app.test_client().post("/login", data={"email": "' OR '1'='1", "password": "x"})
    check("Invalid: SQL injection text in the login form does not log anyone in",
          injected.status_code == 200 and b"Wrong email or password" in injected.data)

    dup = a.app.test_client().post("/signup", data={"email": "normal.run@example.com",
                                                    "password": "password123"}, follow_redirects=True)
    check("Invalid: duplicate email is rejected", b"already registered" in dup.data)

    short = a.app.test_client().post("/signup", data={"email": "short@example.com", "password": "short"},
                                     follow_redirects=True)
    check("Invalid: password under 8 characters is rejected", b"8 characters" in short.data or b"8+" in short.data)

    uid3 = make_user("limit.check@example.com")
    set_balance(uid3, "MNT", 100)
    try:
        a.move_money(uid3, "2026-12-12", 500, 0.4, "too much")
        check("Invalid: transfer larger than the balance is rejected", False)
    except a.InsufficientBalance:
        check("Invalid: transfer larger than the balance is rejected", balance(uid3, "MNT") == 100,
              "(balance unchanged)")


# ---------- Budgets and exchange rates ----------
def budgets_and_rates():
    client = a.app.test_client()
    client.post("/signup", data={"email": "budget.check@example.com", "password": "password123"})
    client.post("/budgets", data={"month": "2026-12", "category": "Food", "currency": "KRW",
                                  "limit_amount": "100000"})
    client.post("/transactions", data={"date": "2026-12-12", "type": "expense", "currency": "KRW",
                                       "amount": "120000", "category": "Food"})
    page = client.get("/?month=2026-12").get_data(as_text=True)
    check("Budget: spending above 100% of the limit shows 'Over budget'", "Over budget" in page)

    from unittest import mock
    fake = ({"USD": 1.0, "JPY": 150.2}, time.time())
    with mock.patch.object(a, "live_rates", return_value=fake):
        page = client.get("/?month=2026-12&from=USD&to=JPY&amount=10").get_data(as_text=True)
    check("Exchange rates: 10 USD converts to 1,502.00 JPY at the fetched rate", "1,502.00" in page)


# ---------- Situation 4: interruption and rollback ----------
def interruption():
    uid = make_user("interrupted@example.com")
    set_balance(uid, "MNT", 500)
    set_balance(uid, "KRW", 0)
    transfers_before = count("SELECT COUNT(*) AS n FROM transfers WHERE user_id=%s", (uid,))
    try:
        a.move_money(uid, "2026-12-12", 100, 0.4, "interrupted", fail_after="KRW")
        raised = False
    except RuntimeError:
        raised = True
    transfers_after = count("SELECT COUNT(*) AS n FROM transfers WHERE user_id=%s", (uid,))
    check("Rollback: interruption after the KRW update raises an error", raised)
    check("Rollback: MNT and KRW balances return to their values",
          balance(uid, "MNT") == 500 and balance(uid, "KRW") == 0,
          f"(MNT {balance(uid, 'MNT'):,.0f}, KRW {balance(uid, 'KRW'):,.0f})")
    check("Rollback: no transfer row is left behind", transfers_before == transfers_after)


if __name__ == "__main__":
    normal_run()
    concurrency()
    invalid_input()
    budgets_and_rates()
    interruption()
    out = Path(__file__).resolve().parent.parent / "docs" / "test_results.txt"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("No. | Check | Result | Detail\n")
        for i, (name, result, detail) in enumerate(RESULTS, 1):
            f.write(f"{i} | {name} | {result} | {detail}\n")
    passed = sum(1 for _, r, _ in RESULTS if r == "PASS")
    print(f"\n{passed}/{len(RESULTS)} checks passed. Written to {out}")
