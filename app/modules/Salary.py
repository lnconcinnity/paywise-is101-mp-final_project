#mod 3

from app.modules.Employees import find_employees

OVERTIME_MULTIPLIERS = {
    "weekday": 1.25,
    "restday": 1.30,
    "holiday": 2.00,
}

# uppergross lim, bracket numb, employee share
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


def overtime_options():
    return ("Weekday", "RestDay", "Holiday")


def compute_sss(gross_pay):
    for upper_limit, bracket_num, amount in SSS_BRACKETS:
        if gross_pay <= upper_limit:
            return f"Bracket {bracket_num}", amount
    return "Bracket 9", 1125.00


def compute_philhealth(gross_pay):
    if gross_pay <= 0:
        return 0
    share = round(gross_pay * 0.025, 2)
    if share < 100.00:
        return 100.00
    elif share > 1250.00:
        return 1250.00
    return share


def compute_pagibig(gross_pay):
    if gross_pay <= 0:
        return 0.0
    if gross_pay <= 1500.00:
        rate = 0.01
    else:
        rate = 0.02
    share = round(gross_pay * rate, 2)
    if share > 100.00:
        return 100.00
    return share


def compute_employee_salary(
    query,
    regular_hours_text,
    overtime_hours_text,
    overtime_type,
    days_worked_text="",
    computed_payrolls=None,
    is_period_locked=False,
):
    if is_period_locked:
        return False, ["ERROR: This payroll period is locked. No further edits allowed."]

    matches = find_employees(query.strip())
    if not matches:
        return False, [f"ERROR: No employee found matching '{query}'."]
    if len(matches) > 1:
        return False, ["Multiple matches found. Enter exact username."]

    # employee
    emp = matches[0]
    emp_key = emp.username

    try:
        regular_hours = float(regular_hours_text)
        overtime_hours = float(overtime_hours_text)
        if days_worked_text.strip() == "":
            days_worked = 15
        else:
            days_worked = int(days_worked_text)
    except ValueError:
        return False, ["ERROR: Hours and days worked must be valid numbers."]

    if regular_hours < 0 or overtime_hours < 0 or days_worked < 0 or days_worked > 15:
        return False, ["ERROR: Invalid hours or days worked (must be 0-15)."]

    if emp.deactivated:
        return False, [f"ERROR: {emp.name} ({emp_key}) is deactivated."]

    props = emp.manifest.get("properties", {})
    full_name = emp.name
    department = props.get("department", "unassigned")
    category = str(props.get("category", "regular")).strip().lower()
    salary_type = str(props.get("salary", "hourly")).strip().lower()
    rate = float(props.get("salary_rate", 0.0))



    pro_rated = False
    if salary_type == "hourly":
        hourly_rate = rate
        regular_pay = round(regular_hours * hourly_rate, 2)
    else:
        if days_worked < 15:
            regular_pay = round(rate * (days_worked / 15), 2)
            pro_rated = True
        else:
            regular_pay = round(rate, 2)
        hourly_rate = rate / (15 * 8)



    ot_key = overtime_type.strip().lower().replace(" ", "")
    if ot_key not in OVERTIME_MULTIPLIERS:
        return False, ["ERROR: Overtime type must be Weekday, RestDay, or Holiday."]

    ot_multiplier = OVERTIME_MULTIPLIERS[ot_key]
    overtime_pay = round(overtime_hours * hourly_rate * ot_multiplier, 2)

    # to pull from attendance
    attendance = props.get("attendance", [])
    latest_week = attendance[-1] if attendance else {}
    week_hours = latest_week.get("hours", [])
    paid_leave_day = latest_week.get("leave_day")
    logged_undertime = sum(max(0.0, 8.0 - h) for h in week_hours if h > 0)
    logged_unpaid = sum(
        1 for i, h in enumerate(week_hours, start=1) if h <= 0 and i != paid_leave_day
    )

    undertime_hours = float(getattr(emp, "undertime_hours", 0.0) or props.get("undertime_hours", logged_undertime))
    unpaid_leave_days = int(getattr(emp, "unpaid_leave_days", 0) or props.get("unpaid_leave_days", logged_unpaid))
    undertime_deduction = round(undertime_hours * hourly_rate, 2)
    unpaid_leave_deduction = round(unpaid_leave_days * 8 * hourly_rate, 2)


    gross_pay = round(
        regular_pay + overtime_pay - undertime_deduction - unpaid_leave_deduction,
        2,
    )

    notes = []
    if category == "contractual":
        sss_bracket = "Exempt"
        sss_deduction = 0.0
        philhealth_deduction = 0.0
        pagibig_deduction = 0.0
        notes.append("Contractual employee; government deductions skipped.")
    else:
        sss_bracket, sss_deduction = compute_sss(gross_pay)
        philhealth_deduction = compute_philhealth(gross_pay)
        pagibig_deduction = compute_pagibig(gross_pay)

    if pro_rated:
        notes.append(f"Pro-rated pay applied ({days_worked}/15 days worked).")

    total_deductions = round(sss_deduction + philhealth_deduction + pagibig_deduction, 2)
    net_pay = round(gross_pay - total_deductions, 2)

    if net_pay < 0:
        notes.append("FLAGGED: Negative net pay requires manual HR review.")

    record = {
        "username": emp_key,
        "employee_name": full_name,
        "department": department,
        "category": category.title(),
        "salary_type": salary_type.title(),
        "regular_hours": regular_hours,
        "regular_pay": regular_pay,
        "overtime_hours": overtime_hours,
        "overtime_type": overtime_type.strip().title(),
        "overtime_multiplier": ot_multiplier,
        "overtime_pay": overtime_pay,
        "undertime_deduction": undertime_deduction,
        "unpaid_leave_deduction": unpaid_leave_deduction,
        "gross_pay": gross_pay,
        "sss_bracket": sss_bracket,
        "sss_deduction": sss_deduction,
        "philhealth_deduction": philhealth_deduction,
        "pagibig_deduction": pagibig_deduction,
        "total_deductions": total_deductions,
        "net_pay": net_pay,
        "warnings": notes,
    }

    if computed_payrolls is not None:
        computed_payrolls[emp_key] = record

    output_lines = [
        f"Employee: {full_name} ({emp_key})",
        f"Regular Pay: PHP {regular_pay:,.2f}",
        f"Overtime ({record['overtime_type']} {ot_multiplier:.2f}x): PHP {overtime_pay:,.2f}",
        f"Gross Pay: PHP {gross_pay:,.2f}",
        f"SSS ({sss_bracket}): PHP {sss_deduction:,.2f}",
        f"PhilHealth: PHP {philhealth_deduction:,.2f} | Pag-IBIG: PHP {pagibig_deduction:,.2f}",
        f"NET PAY: PHP {net_pay:,.2f}",
    ]
    for note in notes:
        output_lines.append(note)

    return True, output_lines