import sqlite3
from contextlib import closing
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from expense_bot import add_expense, get_help_text, get_monthly_summary, init_db, parse_expense_command


class ExpenseBotTests(unittest.TestCase):
    def test_help_text_lists_available_commands_and_examples(self):
        help_text = get_help_text()

        self.assertIn('/h', help_text)
        self.assertIn('/help', help_text)
        self.assertIn('/e <amount> <category> <account> [note...]', help_text)
        self.assertIn('/e 120 lunch cash noodles near office', help_text)
        self.assertIn('Wallet top-up', help_text)
        self.assertIn('Credit card bill payment', help_text)

    def test_parse_expense_command_accepts_amount_category_account_and_note(self):
        parsed = parse_expense_command('/e 120 lunch cash noodles near office')

        self.assertEqual(parsed.amount, 120)
        self.assertEqual(parsed.category, 'lunch')
        self.assertEqual(parsed.account, 'cash')
        self.assertEqual(parsed.note, 'noodles near office')

    def test_add_expense_persists_transaction_and_summary_by_category(self):
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / 'expense.sqlite3'
            init_db(db_path)

            add_expense(db_path, '/e 120 lunch cash noodles')
            add_expense(db_path, '/e 80 coffee cash latte')
            add_expense(db_path, '/e 30 lunch wallet snack')

            summary = get_monthly_summary(db_path, '2026-06')

        self.assertEqual(summary, {'coffee': 80, 'lunch': 150})

    def test_add_expense_records_payment_account_without_counting_it_as_category(self):
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / 'expense.sqlite3'
            init_db(db_path)

            row_id = add_expense(db_path, '/e 250 groceries credit_card supermarket')

            with closing(sqlite3.connect(db_path)) as conn:
                row = conn.execute(
                    'select type, amount, category, account, note from transactions where id = ?',
                    (row_id,),
                ).fetchone()

        self.assertEqual(row, ('expense', 250, 'groceries', 'credit_card', 'supermarket'))


if __name__ == '__main__':
    unittest.main()
