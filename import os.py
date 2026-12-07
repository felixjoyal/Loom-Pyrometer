import os
import unittest
from datetime import date
from werkzeug.security import generate_password_hash

# Set testing environment configuration before importing app
os.environ['SECRET_KEY'] = 'test-secret-key-12345'

from app import app, db
from models import User, Income, Expense, Budget

class PersonalBudgetManagementTestCase(unittest.TestCase):
    """
    Comprehensive Automated Unit Test Suite for Personal Budget Management System.
    Validates all 18 core requirements defined in the academic mini-project specification.
    """

    def setUp(self):
        # Configure app for testing with an in-memory SQLite database
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app = app
        self.client = app.test_client()

        with app.app_context():
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def register_user(self, name='John Doe', email='john@example.com', password='Password123', confirm_password='Password123'):
        return self.client.post('/register', data={
            'name': name,
            'email': email,
            'password': password,
            'confirm_password': confirm_password
        }, follow_redirects=True)

    def login_user(self, email='john@example.com', password='Password123'):
        return self.client.post('/login', data={
            'email': email,
            'password': password
        }, follow_redirects=True)

    # --------------------------------------------------------------------------
    # 1. Application Starts & Index Redirect
    # --------------------------------------------------------------------------
    def test_01_application_starts(self):
        response = self.client.get('/')
        # Unauthenticated user visiting '/' should be redirected to login
        self.assertEqual(response.status_code, 302)
        self.assertTrue('/login' in response.headers.get('Location', ''))

    # --------------------------------------------------------------------------
    # 2. Database Creation & Schema
    # --------------------------------------------------------------------------
    def test_02_database_creation(self):
        with self.app.app_context():
            # Verify tables exist in SQLAlchemy metadata
            table_names = db.metadata.tables.keys()
            self.assertIn('users', table_names)
            self.assertIn('income', table_names)
            self.assertIn('expenses', table_names)
            self.assertIn('budgets', table_names)

    # --------------------------------------------------------------------------
    # 3. User Registration
    # --------------------------------------------------------------------------
    def test_03_registration(self):
        response = self.register_user(name='Alice Smith', email='alice@example.com', password='SecurePass123')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Registration successful', response.data)

        with self.app.app_context():
            user = User.query.filter_by(email='alice@example.com').first()
            self.assertIsNotNone(user)
            self.assertEqual(user.name, 'Alice Smith')
            # Verify password is hashed, not plain-text
            self.assertNotEqual(user.password, 'SecurePass123')

    # --------------------------------------------------------------------------
    # 4. Duplicate Email Registration Prevention
    # --------------------------------------------------------------------------
    def test_04_duplicate_email_prevention(self):
        self.register_user(email='duplicate@example.com')
        # Attempt to register again with same email
        response = self.register_user(name='Duplicate Person', email='duplicate@example.com')
        self.assertIn(b'Email already registered', response.data)

        with self.app.app_context():
            count = User.query.filter_by(email='duplicate@example.com').count()
            self.assertEqual(count, 1)

    # --------------------------------------------------------------------------
    # 5. Successful Login
    # --------------------------------------------------------------------------
    def test_05_login_success(self):
        self.register_user(email='bob@example.com', password='Password123')
        response = self.login_user(email='bob@example.com', password='Password123')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Financial Dashboard', response.data)
        self.assertIn(b'Welcome back', response.data)

    # --------------------------------------------------------------------------
    # 6. Invalid Login
    # --------------------------------------------------------------------------
    def test_06_invalid_login(self):
        self.register_user(email='charlie@example.com', password='Password123')
        response = self.login_user(email='charlie@example.com', password='WrongPassword')
        self.assertIn(b'Invalid email or password', response.data)

        # Non-existent email
        response_non_exist = self.login_user(email='ghost@example.com', password='Password123')
        self.assertIn(b'Invalid email or password', response_non_exist.data)

    # --------------------------------------------------------------------------
    # 7. Add Income (CRUD - Create)
    # --------------------------------------------------------------------------
    def test_07_add_income(self):
        self.register_user(email='david@example.com')
        self.login_user(email='david@example.com')

        response = self.client.post('/income/add', data={
            'source': 'Salary',
            'amount': '35000.00',
            'date': '2026-09-01',
            'description': 'Monthly Software Developer Salary'
        }, follow_redirects=True)

        self.assertIn(b'Income added successfully', response.data)

        with self.app.app_context():
            inc = Income.query.filter_by(source='Salary').first()
            self.assertIsNotNone(inc)
            self.assertEqual(inc.amount, 35000.00)
            self.assertEqual(inc.date, date(2026, 9, 1))

    # --------------------------------------------------------------------------
    # 8. Edit Income (CRUD - Update)
    # --------------------------------------------------------------------------
    def test_08_edit_income(self):
        self.register_user(email='edward@example.com')
        self.login_user(email='edward@example.com')

        self.client.post('/income/add', data={
            'source': 'Freelance',
            'amount': '10000.00',
            'date': '2026-09-02',
            'description': 'Web Design Project'
        }, follow_redirects=True)

        with self.app.app_context():
            inc = Income.query.filter_by(source='Freelance').first()
            inc_id = inc.id

        # Update the income record
        response = self.client.post(f'/income/edit/{inc_id}', data={
            'source': 'Freelance',
            'amount': '15000.00',
            'date': '2026-09-02',
            'description': 'Web Design & SEO Project'
        }, follow_redirects=True)

        self.assertIn(b'Income updated successfully', response.data)

        with self.app.app_context():
            updated_inc = Income.query.get(inc_id)
            self.assertEqual(updated_inc.amount, 15000.00)
            self.assertEqual(updated_inc.description, 'Web Design & SEO Project')

    # --------------------------------------------------------------------------
    # 9. Delete Income (CRUD - Delete)
    # --------------------------------------------------------------------------
    def test_09_delete_income(self):
        self.register_user(email='frank@example.com')
        self.login_user(email='frank@example.com')

        self.client.post('/income/add', data={
            'source': 'Part-time',
            'amount': '5000.00',
            'date': '2026-09-03',
            'description': 'Weekend Tutoring'
        }, follow_redirects=True)

        with self.app.app_context():
            inc = Income.query.filter_by(source='Part-time').first()
            inc_id = inc.id

        response = self.client.post(f'/income/delete/{inc_id}', follow_redirects=True)
        self.assertIn(b'Income deleted successfully', response.data)

        with self.app.app_context():
            deleted_inc = Income.query.get(inc_id)
            self.assertIsNone(deleted_inc)

    # --------------------------------------------------------------------------
    # 10. Add Expense (CRUD - Create)
    # --------------------------------------------------------------------------
    def test_10_add_expense(self):
        self.register_user(email='grace@example.com')
        self.login_user(email='grace@example.com')

        response = self.client.post('/expenses/add', data={
            'category': 'Food',
            'amount': '1250.50',
            'date': '2026-09-04',
            'description': 'Supermarket Groceries'
        }, follow_redirects=True)

        self.assertIn(b'Expense added successfully', response.data)

        with self.app.app_context():
            exp = Expense.query.filter_by(category='Food').first()
            self.assertIsNotNone(exp)
            self.assertEqual(exp.amount, 1250.50)

    # --------------------------------------------------------------------------
    # 11. Edit Expense (CRUD - Update)
    # --------------------------------------------------------------------------
    def test_11_edit_expense(self):
        self.register_user(email='helen@example.com')
        self.login_user(email='helen@example.com')

        self.client.post('/expenses/add', data={
            'category': 'Travel',
            'amount': '800.00',
            'date': '2026-09-04',
            'description': 'Bus Pass'
        }, follow_redirects=True)

        with self.app.app_context():
            exp = Expense.query.filter_by(category='Travel').first()
            exp_id = exp.id

        response = self.client.post(f'/expenses/edit/{exp_id}', data={
            'category': 'Travel',
            'amount': '950.00',
            'date': '2026-09-04',
            'description': 'Monthly Metro Pass'
        }, follow_redirects=True)

        self.assertIn(b'Expense updated successfully', response.data)

        with self.app.app_context():
            updated = Expense.query.get(exp_id)
            self.assertEqual(updated.amount, 950.00)
            self.assertEqual(updated.description, 'Monthly Metro Pass')

    # --------------------------------------------------------------------------
    # 12. Delete Expense (CRUD - Delete)
    # --------------------------------------------------------------------------
    def test_12_delete_expense(self):
        self.register_user(email='ian@example.com')
        self.login_user(email='ian@example.com')

        self.client.post('/expenses/add', data={
            'category': 'Entertainment',
            'amount': '450.00',
            'date': '2026-09-05',
            'description': 'Cinema Ticket'
        }, follow_redirects=True)

        with self.app.app_context():
            exp = Expense.query.filter_by(category='Entertainment').first()
            exp_id = exp.id

        response = self.client.post(f'/expenses/delete/{exp_id}', follow_redirects=True)
        self.assertIn(b'Expense deleted successfully', response.data)

        with self.app.app_context():
            self.assertIsNone(Expense.query.get(exp_id))

    # --------------------------------------------------------------------------
    # 13. Add / Update Monthly Budget
    # --------------------------------------------------------------------------
    def test_13_add_budget(self):
        self.register_user(email='jack@example.com')
        self.login_user(email='jack@example.com')

        response = self.client.post('/budget/save', data={
            'month': '2026-09',
            'amount': '25000.00'
        }, follow_redirects=True)

        self.assertIn(b'Budget updated successfully', response.data)

        with self.app.app_context():
            b = Budget.query.filter_by(month='2026-09').first()
            self.assertIsNotNone(b)
            self.assertEqual(b.amount, 25000.00)

        # Update existing budget
        self.client.post('/budget/save', data={
            'month': '2026-09',
            'amount': '30000.00'
        }, follow_redirects=True)

        with self.app.app_context():
            b_updated = Budget.query.filter_by(month='2026-09').first()
            self.assertEqual(b_updated.amount, 30000.00)

    # --------------------------------------------------------------------------
    # 14. Dashboard Calculations (Income, Expenses, Balance, Usage)
    # --------------------------------------------------------------------------
    def test_14_dashboard_calculations(self):
        self.register_user(email='karen@example.com')
        self.login_user(email='karen@example.com')

        # Add Income: ₹50,000
        self.client.post('/income/add', data={
            'source': 'Salary', 'amount': '50000.00', 'date': '2026-09-01', 'description': 'Salary'
        })
        # Add Expenses: ₹12,000 and ₹8,000 = ₹20,000
        self.client.post('/expenses/add', data={
            'category': 'Shopping', 'amount': '12000.00', 'date': '2026-09-02', 'description': 'Laptop'
        })
        self.client.post('/expenses/add', data={
            'category': 'Bills', 'amount': '8000.00', 'date': '2026-09-03', 'description': 'Electricity'
        })

        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)

        # Check calculated numbers in rendered HTML:
        # Total Income: 50,000.00
        self.assertIn(b'50,000.00', response.data)
        # Total Expenses: 20,000.00
        self.assertIn(b'20,000.00', response.data)
        # Balance: 30,000.00 (50,000 - 20,000)
        self.assertIn(b'30,000.00', response.data)

    # --------------------------------------------------------------------------
    # 15. Reports & Analytics Calculations
    # --------------------------------------------------------------------------
    def test_15_reports(self):
        self.register_user(email='leo@example.com')
        self.login_user(email='leo@example.com')

        self.client.post('/income/add', data={
            'source': 'Salary', 'amount': '60000.00', 'date': '2026-09-01', 'description': ''
        })
        self.client.post('/expenses/add', data={
            'category': 'Education', 'amount': '25000.00', 'date': '2026-09-02', 'description': 'College Fee'
        })
        self.client.post('/expenses/add', data={
            'category': 'Food', 'amount': '5000.00', 'date': '2026-09-03', 'description': 'Mess Food'
        })

        response = self.client.get('/reports')
        self.assertEqual(response.status_code, 200)
        # Savings: ₹30,000.00
        self.assertIn(b'30,000.00', response.data)
        # Highest expense category: Education
        self.assertIn(b'Education', response.data)

    # --------------------------------------------------------------------------
    # 16. User Logout
    # --------------------------------------------------------------------------
    def test_16_logout(self):
        self.register_user(email='maya@example.com')
        self.login_user(email='maya@example.com')

        response = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'You have been logged out successfully', response.data)

        # Accessing dashboard after logout must redirect to login
        dash_response = self.client.get('/dashboard')
        self.assertEqual(dash_response.status_code, 302)
        self.assertTrue('/login' in dash_response.headers.get('Location', ''))

    # --------------------------------------------------------------------------
    # 17. Unauthorized Page Access Prevention
    # --------------------------------------------------------------------------
    def test_17_unauthorized_access(self):
        protected_routes = ['/dashboard', '/income', '/expenses', '/transactions', '/budget', '/reports']
        for route in protected_routes:
            res = self.client.get(route)
            self.assertEqual(res.status_code, 302, f"Route {route} should redirect unauthenticated user.")
            self.assertTrue('/login' in res.headers.get('Location', ''))

    # --------------------------------------------------------------------------
    # 18. Strict User Data Isolation
    # --------------------------------------------------------------------------
    def test_18_user_data_isolation(self):
        # Register and log in as User A
        self.register_user(name='User A', email='usera@example.com')
        self.login_user(email='usera@example.com')

        self.client.post('/income/add', data={
            'source': 'Salary', 'amount': '77777.00', 'date': '2026-09-01', 'description': 'User A Secret'
        })
        self.client.post('/expenses/add', data={
            'category': 'Shopping', 'amount': '33333.00', 'date': '2026-09-02', 'description': 'User A Expense'
        })
        with self.app.app_context():
            user_a_income = Income.query.filter_by(amount=77777.00).first()
            user_a_income_id = user_a_income.id

        # Log out User A
        self.client.get('/logout')

        # Register and log in as User B
        self.register_user(name='User B', email='userb@example.com')
        self.login_user(email='userb@example.com')

        # User B views Dashboard: User A's numbers must NOT appear
        response = self.client.get('/dashboard')
        self.assertNotIn(b'77,777.00', response.data)
        self.assertNotIn(b'33,333.00', response.data)

        # User B attempts to edit or delete User A's record directly: must return 404
        bad_edit = self.client.post(f'/income/edit/{user_a_income_id}', data={
            'source': 'Salary', 'amount': '1.00', 'date': '2026-09-01', 'description': 'Hacked'
        })
        self.assertEqual(bad_edit.status_code, 404)

        bad_delete = self.client.post(f'/income/delete/{user_a_income_id}')
        self.assertEqual(bad_delete.status_code, 404)

        # Verify User A's record was untouched in database
        with self.app.app_context():
            untouched = Income.query.get(user_a_income_id)
            self.assertEqual(untouched.amount, 77777.00)


if __name__ == '__main__':
    print("=" * 70)
    print(" RUNNING AUTOMATED UNIT TESTS: PERSONAL BUDGET MANAGEMENT SYSTEM")
    print("=" * 70)
    unittest.main(verbosity=2)