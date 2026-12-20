# Centsible: User Scenarios

## Requirements (summary)
| ID | Requirement | Priority |
|---|---|---|
| R1 | Users sign up and log in with email and password | High |
| R2 | Users record income and expenses with date, currency, category, amount | High |
| R3 | Users set monthly budgets and see warnings at 80% and 100% | High |
| R4 | Users log MNT to KRW transfers with the rate | Medium |
| R5 | Users view monthly summaries and charts (pie, donut, bar, daily) | Medium |
| R6 | Users see exchange rates and convert amounts | Low |

## Use case diagram
```mermaid
flowchart LR
  U([User]) --> A[Sign up / log in]
  U --> B[Add or delete transaction]
  U --> C[Set monthly budget]
  U --> D[Log transfer]
  U --> E[View monthly report]
  U --> F[Check exchange rate]
```

## Scenario 1: Record an expense and check the budget (normal)
1. The user logs in and opens the dashboard for the current month.
2. The user adds a Food expense of 15,000 KRW with a note.
3. The system saves the entry and updates the totals and the budget bar.
4. If the Food total reaches 80% of the budget, the dashboard shows "Almost at limit."

## Scenario 2: Duplicate email at sign-up (exception)
1. A visitor submits the sign-up form with an email that already exists.
2. The system rejects the request with "That email is already registered."
3. No new row is written, and the visitor stays on the sign-up page.

## Sequence diagram: add a transaction
```mermaid
sequenceDiagram
  User->>Flask: POST /transactions (form data)
  Flask->>Flask: validate date, type, currency, category, amount
  Flask->>PostgreSQL: INSERT INTO transactions (...)
  PostgreSQL-->>Flask: ok
  Flask-->>User: redirect to dashboard for that month
```
