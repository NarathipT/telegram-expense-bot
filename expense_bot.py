from __future__ import annotations

import argparse
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict


DEFAULT_DB_PATH = Path('expense.sqlite3')


@dataclass(frozen=True)
class ExpenseCommand:
    amount: int
    category: str
    account: str
    note: str


def get_help_text() -> str:
    return """Telegram Expense Bot commands

Available commands:
  /h
  /help
      Show this help message.

  /e <amount> <category> <account> [note...]
      Record a real expense at the time you buy something.
      Example: /e 120 lunch cash noodles near office
      Example: /e 250 groceries credit_card supermarket

Accounting notes:
  - Wallet top-up is a transfer, not an expense. Record the expense later when the wallet is used.
  - Credit card bill payment is settlement, not a new expense. Record each purchase as an expense instead.
"""


def is_help_command(command: str) -> bool:
    return command.strip() in {'/h', '/help'}


def parse_expense_command(command: str) -> ExpenseCommand:
    parts = command.strip().split()
    if len(parts) < 4 or parts[0] != '/e':
        raise ValueError('Usage: /e <amount> <category> <account> [note...]')

    try:
        amount = int(parts[1])
    except ValueError as exc:
        raise ValueError('Amount must be a whole number') from exc

    if amount <= 0:
        raise ValueError('Amount must be greater than zero')

    return ExpenseCommand(
        amount=amount,
        category=parts[2],
        account=parts[3],
        note=' '.join(parts[4:]),
    )


def init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(
            '''
            create table if not exists transactions (
                id integer primary key autoincrement,
                type text not null,
                amount integer not null,
                category text,
                account text not null,
                note text not null default '',
                created_at text not null
            )
            '''
        )
        conn.commit()


def add_expense(db_path: Path | str, command: str) -> int:
    expense = parse_expense_command(command)
    init_db(db_path)
    with closing(sqlite3.connect(db_path)) as conn:
        cursor = conn.execute(
            '''
            insert into transactions (type, amount, category, account, note, created_at)
            values (?, ?, ?, ?, ?, ?)
            ''',
            (
                'expense',
                expense.amount,
                expense.category,
                expense.account,
                expense.note,
                datetime.now().isoformat(timespec='seconds'),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_monthly_summary(db_path: Path | str, month: str) -> Dict[str, int]:
    start = f'{month}-01T00:00:00'
    year, month_number = (int(part) for part in month.split('-', 1))
    if month_number == 12:
        end = f'{year + 1}-01-01T00:00:00'
    else:
        end = f'{year}-{month_number + 1:02d}-01T00:00:00'

    with closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute(
            '''
            select category, sum(amount)
            from transactions
            where type = 'expense' and created_at >= ? and created_at < ?
            group by category
            order by category
            ''',
            (start, end),
        ).fetchall()

    return {category: int(total) for category, total in rows}


def main() -> int:
    parser = argparse.ArgumentParser(description='Local-first Telegram Expense Bot ledger')
    parser.add_argument('command', nargs='+', help='Command, for example: /e 120 lunch cash noodles')
    parser.add_argument('--db', default=str(DEFAULT_DB_PATH), help='SQLite database path')
    args = parser.parse_args()

    command = ' '.join(args.command)
    if is_help_command(command):
        print(get_help_text())
        return 0

    row_id = add_expense(args.db, command)
    print(f'Added expense #{row_id}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
