# Telegram Expense Bot

Local-first MVP for an expense ledger that will later become a Telegram bot.

## Help

```powershell
python expense_bot.py /help
python expense_bot.py /h
```

## MVP command

```text
/e <amount> <category> <account> [note...]
```

Example:

```text
/e 120 lunch cash noodles near office
```

The first goal is to keep real expenses separate from account movements so credit card bill payments and wallet top-ups do not double-count spending.

## Run locally

Use Python 3.11+.

```powershell
python expense_bot.py /e 120 lunch cash "noodles near office"
```

The command creates `expense.sqlite3` in the project folder by default.

## Run tests

```powershell
python -m unittest discover -s tests
```
