from app.lib import changes
from app.lib.errors import PeriodLockedError
from app.modules.Attendance import STANDARD_HOURS, WORK_DAYS
from app.modules.Employees import find_employees
from app.modules.GlobalStore import use_store
from app.modules.Periods import ensure_open
from app.modules.UserRecord import UserRecord

PERIOD_DAYS = 15
CONTRACTUAL = "contractual"
OVERTIME_MULTIPLIERS = {
    "weekday": 1.25,
    "restday": 1.30,
    "holiday": 2.00,
}

SSS_BRACKETS = (
    (3000.00, 1, 135.00),
    (4500.00, 2, 202.50),
    (5500.00, 3, 247.50),
    (6500.00, 4, 281.30),
    (8000.00, 5, 337.50),
    (10000.00, 6, 450.00),
    (15000.00, 7, 675.00),
    (20000.00, 8, 900.00),
    (999999999.00, 9, 1125.00),
)

def overtime_options() -> tuple[str, ...]:
    return ("Weekday", "RestDay", "Holiday")

def get_payrolls() -> dict:
    return use_store.get("computed_payrolls") or {}

def compute_sss(gross_pay: float) -> tuple[str, float]:
    for upper_limit, bracket_num, amount in SSS_BRACKETS:
        if gross_pay <= upper_limit:
            return f"Bracket {bracket_num}", amount
    return "Bracket 9", 1125.00

def compute_philhealth(gross_pay: float) -> float:
    if gross_pay <= 0:
        return 0.0
    share = round(gross_pay * 0.025, 2)
    return min(max(share, 100.00), 1250.00)

def compute_pagibig(gross_pay: float) -> float:
    if gross_pay <= 0:
        return 0.0
    rate = 0.01 if gross_pay <= 1500.00 else 0.02
    return min(round(gross_pay * rate, 2), 100.00)

def _latest_week(record: UserRecord) -> tuple[list[float], int | None]:
    attendance = record.manifest["properties"].get("attendance", [])
    if not attendance:
        return [], None
    latest = attendance[-1]
    return latest.get("hours", []), latest.get("leave_day")

def _parse_days(days_text: str) -> tuple[int, str]:
    if days_text.strip() == "":
        return PERIOD_DAYS, ""
    try:
        days = int(days_text)
    except ValueError:
        return 0, "Days worked must be a whole number."
    if not 0 <= days <= PERIOD_DAYS:
        return 0, f"Days worked must be 0 to {PERIOD_DAYS}."
    return days, ""

def compute_employee_salary(query: str, overtime_type: str, days_worked: str = "") -> tuple[bool, list[str]]:
    try:
        ensure_open()
    except PeriodLockedError as err:
        return False, [str(err)]

    matches = find_employees(query)
    if not matches:
        return False, ["No employee found."]
    if len(matches) > 1:
        return False, ["Multiple matches. Use the exact username."]

    record = matches[0]
    if record.role != "employee":
        return False, [f"{record.name} is a staff account, not a payroll employee."]
    if record.deactivated:
        return False, [f"{record.name} is deactivated."]

    ot_key = overtime_type.strip().lower().replace(" ", "")
    if ot_key not in OVERTIME_MULTIPLIERS:
        return False, ["Overtime type must be Weekday, RestDay, or Holiday."]

    days, error = _parse_days(days_worked)
    if error:
        return False, [error]

    week_hours, paid_leave_day = _latest_week(record)
    if not week_hours:
        return False, [f"No attendance logged for {record.username}."]

    props = record.manifest["properties"]
    category = str(props.get("category", "regular")).strip().lower()
    salary_type = str(props.get("salary", "hourly")).strip().lower()
    rate = float(props.get("salary_rate", 0.0))

    regular_hours = float(STANDARD_HOURS * WORK_DAYS)
    overtime_hours = round(sum(max(0.0, h - STANDARD_HOURS) for h in week_hours if h > 0), 2)

    pro_rated = False
    if salary_type == "hourly":
        hourly_rate = rate
        regular_pay = round(regular_hours * rate, 2)
    else:
        pro_rated = days < PERIOD_DAYS
        regular_pay = round(rate * (days / PERIOD_DAYS), 2) if pro_rated else round(rate, 2)
        hourly_rate = rate / (PERIOD_DAYS * STANDARD_HOURS)

    multiplier = OVERTIME_MULTIPLIERS[ot_key]
    overtime_pay = round(overtime_hours * hourly_rate * multiplier, 2)

    undertime_hours = sum(max(0.0, STANDARD_HOURS - h) for h in week_hours if h > 0)
    unpaid_days = sum(1 for i, h in enumerate(week_hours, start=1) if h <= 0 and i != paid_leave_day)
    undertime_deduction = round(undertime_hours * hourly_rate, 2)
    unpaid_leave_deduction = round(unpaid_days * STANDARD_HOURS * hourly_rate, 2)

    gross_pay = round(regular_pay + overtime_pay - undertime_deduction - unpaid_leave_deduction, 2)

    notes: list[str] = []
    if category == CONTRACTUAL:
        sss_bracket, sss, philhealth, pagibig = "Exempt", 0.0, 0.0, 0.0
        notes.append("Contractual employee; government deductions skipped.")
    else:
        sss_bracket, sss = compute_sss(gross_pay)
        philhealth = compute_philhealth(gross_pay)
        pagibig = compute_pagibig(gross_pay)

    if pro_rated:
        notes.append(f"Pro-rated pay applied ({days}/{PERIOD_DAYS} days worked).")

    total_deductions = round(sss + philhealth + pagibig, 2)
    net_pay = round(gross_pay - total_deductions, 2)
    if net_pay < 0:
        notes.append("FLAGGED: Negative net pay requires manual HR review.")

    payroll = {
        "username": record.username,
        "employee_name": record.name,
        "department": props.get("department", "unassigned"),
        "category": category.title(),
        "salary_type": salary_type.title(),
        "regular_hours": regular_hours,
        "regular_pay": regular_pay,
        "overtime_hours": overtime_hours,
        "overtime_type": overtime_type.strip().title(),
        "overtime_multiplier": multiplier,
        "overtime_pay": overtime_pay,
        "undertime_deduction": undertime_deduction,
        "unpaid_leave_deduction": unpaid_leave_deduction,
        "gross_pay": gross_pay,
        "sss_bracket": sss_bracket,
        "sss_deduction": sss,
        "philhealth_deduction": philhealth,
        "pagibig_deduction": pagibig,
        "total_deductions": total_deductions,
        "net_pay": net_pay,
        "warnings": notes,
    }
    use_store.set("computed_payrolls", {**get_payrolls(), record.username: payroll})
    changes.notify()

    lines = [
        f"Employee: {payroll['employee_name']} ({record.username})",
        f"From log: {regular_hours:g} regular, {overtime_hours:g} overtime hrs",
        f"Regular Pay: PHP {regular_pay:,.2f}",
        f"Overtime ({payroll['overtime_type']} {multiplier:.2f}x): PHP {overtime_pay:,.2f}",
        f"Gross Pay: PHP {gross_pay:,.2f}",
        f"SSS ({sss_bracket}): PHP {sss:,.2f}",
        f"PhilHealth: PHP {philhealth:,.2f} | Pag-IBIG: PHP {pagibig:,.2f}",
        f"NET PAY: PHP {net_pay:,.2f}",
        *notes,
    ]
    return True, lines

__all__ = ["overtime_options", "compute_employee_salary", "get_payrolls"]