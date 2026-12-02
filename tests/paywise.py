import os
import shutil
import tempfile
import time
import unittest

import app
from app.lib import changes
from app.modules.GlobalStore import use_store
from app.modules.Attendance import record_week
from app.modules.Employees import add_employee
from app.modules.Payslips import generate_payslips
from app.modules.Persistence import load_latest, save
from app.modules.Salary import compute_employee_salary, get_payrolls


class PayWiseTestCase(unittest.TestCase):
    def setUp(self):
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.mkdtemp()
        os.chdir(self._tmp)  # saves/ and payslips/ are written here, not in the project
        app.run_automatic_bootstrapper()
        use_store.set("is_period_locked", False)

    def tearDown(self):
        use_store.set("is_period_locked", False)
        os.chdir(self._old_cwd)
        shutil.rmtree(self._tmp, ignore_errors=True)

    def hire(self, first, last, salary="hourly", rate="100"):
        add_employee(first, last, "Sales", "regular", salary, rate)
        return f"{first.lower()}.{last.lower()}"


class HourlyPayTests(PayWiseTestCase):
    def test_full_week_pays_forty_hours(self):
        user = self.hire("Ana", "Reyes")
        record_week(user, ["8", "8", "8", "8", "8"], "none")
        ok, lines = compute_employee_salary(user, "Weekday")
        self.assertTrue(ok)
        self.assertIn("Regular Pay: PHP 4,000.00", lines)

    def test_blank_and_zero_both_mean_empty_day(self):
        user = self.hire("Ben", "Cruz")
        ok, lines = record_week(user, ["", "0", "8", "8", "8"], "none")
        self.assertTrue(ok)
        self.assertIn("Day 1: Absent", lines)
        self.assertIn("Day 2: Absent", lines)

    def test_hours_must_be_numbers_in_range(self):
        user = self.hire("Cora", "Diaz")
        for bad in ["abc", "-1", "25", "nan", "inf"]:
            ok, _ = record_week(user, [bad, "8", "8", "8", "8"], "none")
            self.assertFalse(ok, bad)

    def test_leave_on_a_day_with_hours_is_refused(self):
        user = self.hire("Dan", "Lim")
        ok, lines = record_week(user, ["8", "8", "8", "8", "8"], "Day 1")
        self.assertFalse(ok)
        self.assertIn("Day 1 has hours logged and a leave filed.", lines)

    def test_excess_leave_is_unpaid_and_deducted(self):
        user = self.hire("Eva", "Santos")
        for _ in range(12):  # the default balance is 12 paid leave days
            record_week(user, ["0", "8", "8", "8", "8"], "Day 1")
        ok, lines = record_week(user, ["0", "8", "8", "8", "8"], "Day 1")
        self.assertTrue(ok)
        self.assertIn("Day 1: On Leave (Unpaid, balance used up)", lines)
        compute_employee_salary(user, "Weekday")
        payroll = get_payrolls()[user]
        self.assertEqual(payroll["unpaid_leave_deduction"], 800.00)
        self.assertEqual(payroll["gross_pay"], 3200.00)


class FixedPayTests(PayWiseTestCase):
    def test_days_worked_out_of_range_is_refused(self):
        user = self.hire("Faye", "Mendoza", salary="fixed", rate="30000")
        record_week(user, ["8", "8", "8", "8", "8"], "none")
        ok, lines = compute_employee_salary(user, "Weekday", "16")
        self.assertFalse(ok)
        self.assertEqual(lines, ["Days worked must be 0 to 15."])

    def test_fixed_pay_is_pro_rated_by_days_worked(self):
        user = self.hire("Gio", "Torres", salary="fixed", rate="30000")
        record_week(user, ["8", "8", "8", "8", "8"], "none")
        compute_employee_salary(user, "Weekday", "10")
        self.assertEqual(get_payrolls()[user]["regular_pay"], 20000.00)


class RoleTests(PayWiseTestCase):
    def test_staff_accounts_cannot_be_paid_or_logged(self):
        staff = "gian_dwayne.romero"  # bootstrap HR Manager account
        ok, lines = record_week(staff, ["8", "8", "8", "8", "8"], "none")
        self.assertFalse(ok)
        self.assertIn("staff account", lines[0])
        ok, lines = compute_employee_salary(staff, "Weekday")
        self.assertFalse(ok)
        self.assertIn("staff account", lines[0])


class PeriodLockTests(PayWiseTestCase):
    def test_locked_period_refuses_edits(self):
        user = self.hire("Hana", "Vega")
        use_store.set("is_period_locked", True)
        ok, lines = record_week(user, ["8", "8", "8", "8", "8"], "none")
        self.assertFalse(ok)
        self.assertIn("locked", lines[0].lower())


class PayslipTests(PayWiseTestCase):
    def test_duplicate_payslip_needs_overwrite(self):
        user = self.hire("Ivy", "Garcia")
        record_week(user, ["8", "8", "8", "8", "8"], "none")
        compute_employee_salary(user, "Weekday")
        ok, _ = generate_payslips(user, batch=False, overwrite=False)
        self.assertTrue(ok)
        ok, lines = generate_payslips(user, batch=False, overwrite=False)
        self.assertFalse(ok)
        self.assertTrue(lines[0].startswith("Duplicate"))
        ok, _ = generate_payslips(user, batch=False, overwrite=True)
        self.assertTrue(ok)


class PersistenceTests(PayWiseTestCase):
    def test_corrupt_newest_save_falls_back_to_older_valid_one(self):
        user = self.hire("Jose", "Lopez")
        os.makedirs("saves", exist_ok=True)
        ok, _ = save(os.path.join("saves", "good.json"))
        self.assertTrue(ok)
        time.sleep(0.05)
        corrupt = os.path.join("saves", "autosave.json")
        with open(corrupt, "w") as file:
            file.write("garbage")
        ok, lines = load_latest()
        self.assertTrue(ok)
        self.assertIn("Loaded saves/good.json.", lines)

    def test_only_corrupt_save_loads_nothing(self):
        os.makedirs("saves", exist_ok=True)
        with open(os.path.join("saves", "autosave.json"), "w") as file:
            file.write("garbage")
        ok, _ = load_latest()
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
