import sqlite3
from models import Employee


class DatabaseManager:
    def __init__(self, db_name="employees.db"):
        self.conn = sqlite3.connect(db_name)
        self.create_tables()

    def create_tables(self):
        cursor = self.conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            institute TEXT,
            group_name TEXT,
            join_year INTEGER
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS employee_workplaces (
            employee_id INTEGER,
            workplace TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            PRIMARY KEY (employee_id, workplace)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS employee_positions (
            employee_id INTEGER,
            position TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            PRIMARY KEY (employee_id, position)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS employee_committees (
            employee_id INTEGER,
            committee TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            PRIMARY KEY (employee_id, committee)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS employee_achievements (
            employee_id INTEGER,
            achievement TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            PRIMARY KEY (employee_id, achievement)
        )
        """)

        self.conn.commit()

    def save_employee(self, employee):
        cursor = self.conn.cursor()

        if employee.id is None:
            cursor.execute("""
            INSERT INTO employees (full_name, institute, group_name, join_year)
            VALUES (?, ?, ?, ?)
            """, (employee.full_name, employee.institute, employee.group, employee.join_year))
            employee.id = cursor.lastrowid
        else:
            cursor.execute("""
            UPDATE employees
            SET full_name = ?, institute = ?, group_name = ?, join_year = ?
            WHERE id = ?
            """, (employee.full_name, employee.institute, employee.group, employee.join_year, employee.id))

            cursor.execute("DELETE FROM employee_workplaces WHERE employee_id = ?", (employee.id,))
            cursor.execute("DELETE FROM employee_positions WHERE employee_id = ?", (employee.id,))
            cursor.execute("DELETE FROM employee_committees WHERE employee_id = ?", (employee.id,))
            cursor.execute("DELETE FROM employee_achievements WHERE employee_id = ?", (employee.id,))

        for workplace in employee.workplaces:
            cursor.execute("""
            INSERT INTO employee_workplaces (employee_id, workplace)
            VALUES (?, ?)
            """, (employee.id, workplace))

        for position in employee.positions:
            cursor.execute("""
            INSERT INTO employee_positions (employee_id, position)
            VALUES (?, ?)
            """, (employee.id, position))

        for committee in employee.committees:
            cursor.execute("""
            INSERT INTO employee_committees (employee_id, committee)
            VALUES (?, ?)
            """, (employee.id, committee))

        for achievement in employee.achievements:
            cursor.execute("""
            INSERT INTO employee_achievements (employee_id, achievement)
            VALUES (?, ?)
            """, (employee.id, achievement))

        self.conn.commit()

    def delete_employee(self, employee_id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
        self.conn.commit()

    def load_employees(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, full_name, institute, group_name, join_year FROM employees")
        employees = []

        for row in cursor.fetchall():
            employee = Employee()
            employee.id = row[0]
            employee.full_name = row[1]
            employee.institute = row[2]
            employee.group = row[3]
            employee.join_year = row[4]

            cursor.execute("SELECT workplace FROM employee_workplaces WHERE employee_id = ?", (employee.id,))
            employee.workplaces = [row[0] for row in cursor.fetchall()]

            cursor.execute("SELECT position FROM employee_positions WHERE employee_id = ?", (employee.id,))
            employee.positions = [row[0] for row in cursor.fetchall()]

            cursor.execute("SELECT committee FROM employee_committees WHERE employee_id = ?", (employee.id,))
            employee.committees = [row[0] for row in cursor.fetchall()]

            cursor.execute("SELECT achievement FROM employee_achievements WHERE employee_id = ?", (employee.id,))
            employee.achievements = [row[0] for row in cursor.fetchall()]

            employees.append(employee)

        return employees

    def __del__(self):
        if hasattr(self, 'conn'):
            self.conn.close()