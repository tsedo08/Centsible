-- Fictional sample data only. Run after schema.sql.
INSERT INTO users (email, password_hash, tz) VALUES
  ('demo.student@example.com', 'scrypt:32768:8:1$R20lFXFb9I7HVTYE$9f43a69b5a793ae8b16d0c7a8bf4b51f6e1863d8035b06a7d1eb05bdd530a99345983bfd9cdb7acbb5afa4643e4325cdf9840f937eca3e9b2e3525f3408c8988', 'Asia/Seoul'),
  ('demo.family@example.com', 'scrypt:32768:8:1$R20lFXFb9I7HVTYE$9f43a69b5a793ae8b16d0c7a8bf4b51f6e1863d8035b06a7d1eb05bdd530a99345983bfd9cdb7acbb5afa4643e4325cdf9840f937eca3e9b2e3525f3408c8988', 'Asia/Ulaanbaatar');

INSERT INTO transactions (user_id, date, type, currency, amount, category, note) VALUES
  (1, '2026-12-01', 'income', 'KRW', 1500000, 'Salary/Allowance', 'Part-time pay'),
  (1, '2026-12-02', 'expense', 'KRW', 12000, 'Food', 'Lunch with classmates'),
  (1, '2026-12-03', 'expense', 'KRW', 4500, 'Transport', 'Subway'),
  (1, '2026-12-05', 'expense', 'KRW', 58000, 'Tuition/School', 'Printing and supplies'),
  (1, '2026-12-08', 'expense', 'USD', 25, 'Entertainment', 'Streaming subscription'),
  (2, '2026-12-02', 'income', 'MNT', 2000000, 'Salary/Allowance', 'Monthly allowance'),
  (2, '2026-12-04', 'expense', 'MNT', 180000, 'Food', 'Groceries');

INSERT INTO budgets (user_id, month, category, currency, limit_amount) VALUES
  (1, '2026-12', 'Food', 'KRW', 100000),
  (2, '2026-12', 'Food', 'MNT', 200000);

INSERT INTO transfers (user_id, date, mnt_amount, rate, krw_amount, note) VALUES
  (2, '2026-12-03', 500000, 0.4, 200000, 'Monthly support');

INSERT INTO custom_categories (user_id, name) VALUES
  (1, 'Books');

-- Balances match the rows above: income minus expenses, plus the transfer.
INSERT INTO accounts (user_id, currency, balance) VALUES
  (1, 'KRW', 1425500),
  (1, 'USD', -25),
  (2, 'MNT', 1320000),
  (2, 'KRW', 200000);
