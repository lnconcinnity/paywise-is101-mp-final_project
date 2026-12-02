import os

from app.modules.Attendance import DEFAULT_LEAVE_BALANCE
from app.lib.errors import PeriodLockedError
from app.modules.Employees import find_employees, payroll_staff
from app.modules.Periods import current_label, current_tag, ensure_open
from app.modules.GlobalStore import use_store
from app.modules.Salary import get_payrolls
from app.modules.UserRecord import UserRecord

MODES = ("Single", "Batch (Dept)")
RULE = "=" * 54
THIN_RULE = "-" * 54

PAYSLIP_ROOT = "payslips"

def period_folder(period_tag: str) -> str:
    return os.path.join(PAYSLIP_ROOT, period_tag)

def payslip_filename(username: str, period_tag: str) -> str:
    return os.path.join(period_folder(period_tag), f"payslip_{username}.txt")

def index_filename(period_tag: str) -> str:
    return os.path.join(period_folder(period_tag), "index.txt")

def render_payslip(payroll: dict, period_label: str, leave_balance: int) -> str:
    lines = [
        RULE,
        "             PAYWISE  PAYSLIP",
        RULE,
        f"Pay Period : {period_label}",
        f"Employee : {payroll['employee_name']} ({payroll['username']})",
        f"Department : {payroll['department']}",
        f"Category : {payroll['category']}",
        THIN_RULE,
        "EARNINGS",
        f"Regular Pay ({payroll['regular_hours']} hrs) : PHP {payroll['regular_pay']:,.2f}",
        f"Overtime ({payroll['overtime_type']} {payroll['overtime_multiplier']:.2f}x, {payroll['overtime_hours']} hrs) : PHP {payroll['overtime_pay']:,.2f}",
        f"GROSS PAY : PHP {payroll['gross_pay']:,.2f}",
        THIN_RULE,
        "DEDUCTIONS",
    ]

    # undertime and unpaid leave only appear when they apply
    if payroll.get("undertime_deduction", 0) > 0:
        lines.append(f"Undertime Deduction : PHP {payroll['undertime_deduction']:,.2f}")
    if payroll.get("unpaid_leave_deduction", 0) > 0:
        lines.append(f"Unpaid Leave Deduction : PHP {payroll['unpaid_leave_deduction']:,.2f}")

    lines.extend([
        f"SSS ({payroll['sss_bracket']}) : PHP {payroll['sss_deduction']:,.2f}",
        f"PhilHealth : PHP {payroll['philhealth_deduction']:,.2f}",
        f"Pag-IBIG : PHP {payroll['pagibig_deduction']:,.2f}",
        f"TOTAL DEDUCTIONS : PHP {payroll['total_deductions']:,.2f}",
        THIN_RULE,
        f"NET PAY : PHP {payroll['net_pay']:,.2f}",
        f"Remaining Leave Balance  : {leave_balance} day(s)",
        RULE,
    ])

    warnings = payroll.get("warnings", [])
    if warnings:
        lines.append("NOTICE:")
        lines.extend(f"- {note}" for note in warnings)
        lines.append(RULE)
    return "\n".join(lines) + "\n"

def update_index(period_tag: str, username: str, employee_name: str, net_pay: float, filename: str) -> str:
    path = index_filename(period_tag)
    kept: list[str] = []
    if os.path.exists(path):
        with open(path, "r") as file:
            kept = [line.strip() for line in file if line.strip() and not line.strip().startswith(username + "|")]
    kept.append(f"{username}|{employee_name}|{net_pay:.2f}|{os.path.basename(filename)}")
    with open(path, "w") as file:
        file.write("\n".join(kept) + "\n")
    return path

def save_payslip(record: UserRecord, payroll: dict, period_label: str, period_tag: str, overwrite: bool) -> tuple[bool, list[str]]:
    filename = payslip_filename(payroll["username"], period_tag)
    if os.path.exists(filename) and not overwrite:
        return False, [f"Duplicate: {filename} exists.", "Set overwrite to y to replace it."]

    leave_balance = record.manifest["properties"].get("leave_balance", DEFAULT_LEAVE_BALANCE)
    try:
        os.makedirs(period_folder(period_tag), exist_ok=True)
        with open(filename, "w") as file:
            file.write(render_payslip(payroll, period_label, leave_balance))
        index = update_index(period_tag, payroll["username"], payroll["employee_name"], payroll["net_pay"], filename)
    except OSError as err:
        return False, [f"Could not save file ({err})."]

    return True, [
        f"Generated: {filename}",
        f"Indexed in: {index}",
        f"Employee: {payroll['employee_name']}",
        f"Net pay: PHP {payroll['net_pay']:,.2f}",
    ]

def _resolve_payroll(target: str) -> tuple[UserRecord | None, dict | None, str]:
    target = target.strip()
    if not target:
        return None, None, "Enter a username or name."
    found = find_employees(target)
    if not found:
        return None, None, "No employee found."
    if len(found) > 1:
        return None, None, f"{len(found)} matches. Use the username."
    record = found[0]
    if record.role != "employee":
        return None, None, f"{record.name} is a staff account, not a payroll employee."
    payroll = get_payrolls().get(record.username)
    if payroll is None:
        return record, None, f"Compute salary for {record.username} first."
    return record, payroll, ""

def _generate_single(target: str, period_label: str, period_tag: str, overwrite: bool) -> tuple[bool, list[str]]:
    record, payroll, error = _resolve_payroll(target)
    if payroll is None:
        return False, [error]
    return save_payslip(record, payroll, period_label, period_tag, overwrite)

def preview_lines(target: str, batch: bool) -> list[str]:
    label = current_label()
    if not batch:
        record, payroll, error = _resolve_payroll(target)
        if payroll is None:
            return [error]
        leave_balance = record.manifest["properties"].get("leave_balance", DEFAULT_LEAVE_BALANCE)
        return render_payslip(payroll, label, leave_balance).splitlines()

    department = target.strip()
    if not department:
        return ["Enter a department name."]
    staff = payroll_staff(department)
    if not staff:
        return [f"No active employees in {department}."]
    payrolls = get_payrolls()
    lines = [f"{'Employee':<24}{'Net pay':>14}  Status"]
    for record in staff:
        payroll = payrolls.get(record.username)
        if payroll is None:
            lines.append(f"{record.username:<24}{'-':>14}  not computed")
        else:
            lines.append(f"{record.username:<24}{payroll['net_pay']:>14,.2f}  ready")
    return lines

def _generate_department(department: str, period_label: str, period_tag: str, overwrite: bool) -> tuple[bool, list[str]]:
    if not department:
        return False, ["Enter a department name."]

    staff = payroll_staff(department)
    if not staff:
        return False, [f"No active employees found in {department}."]

    payrolls = get_payrolls()
    generated: list[str] = []
    skipped: list[str] = []
    for record in staff:
        payroll = payrolls.get(record.username)
        if payroll is None:
            skipped.append(f"{record.username} (not computed yet)")
            continue
        ok, _ = save_payslip(record, payroll, period_label, period_tag, overwrite)
        if ok:
            generated.append(payslip_filename(record.username, period_tag))
        else:
            skipped.append(f"{record.username} (already exists)")

    lines = [
        f"Department: {department}",
        f"Generated: {len(generated)} file(s)",
        f"Skipped: {len(skipped)} employee(s)",
        f"Folder: {period_folder(period_tag)}",
        *(f"+ {name}" for name in generated),
        *(f"- {item}" for item in skipped),
    ]
    return bool(generated), lines

def generate_payslips(target: str, batch: bool, overwrite: bool) -> tuple[bool, list[str]]:
    try:
        ensure_open()
    except PeriodLockedError as err:
        return False, [str(err)]
    tag = current_tag()
    label = current_label()
    target = target.strip()
    if batch:
        return _generate_department(target, label, tag, overwrite)
    return _generate_single(target, label, tag, overwrite)

__all__ = ["MODES", "generate_payslips", "preview_lines", "render_payslip", "save_payslip"]