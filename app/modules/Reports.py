from app.lib import changes
from app.modules.Employees import payroll_staff
from app.modules.GlobalStore import use_store
from app.modules.Periods import current_label, current_tag, is_locked, lock
from app.modules.Salary import get_payrolls

MAX_ROWS = 8

def _label() -> str:
    return current_label()

def _fit(lines: list[str]) -> list[str]:
    if len(lines) <= MAX_ROWS:
        return lines
    return [*lines[:MAX_ROWS - 1], f"+{len(lines) - (MAX_ROWS - 1)} more, narrow the filter."]

def department_totals() -> dict[str, dict[str, float]]:
    totals: dict[str, dict[str, float]] = {}
    for payroll in get_payrolls().values():
        t = totals.setdefault(payroll["department"], {"count": 0, "gross": 0.0, "net": 0.0, "ot_hours": 0.0, "ot_pay": 0.0})
        t["count"] += 1
        t["gross"] += payroll["gross_pay"]
        t["net"] += payroll["net_pay"]
        t["ot_hours"] += payroll["overtime_hours"]
        t["ot_pay"] += payroll["overtime_pay"]
    return totals

def _departments() -> set[str]:
    return {r.manifest["properties"]["department"] for r in payroll_staff(status="any")}

def department_summary(department: str) -> tuple[bool, list[str]]:
    totals = department_totals()
    target = department.strip().lower()
    if target:
        if target not in _departments():
            return False, [f"No department named {department.strip()}."]
        t = totals.get(target)
        if t is None:
            return False, [f"{target}: nobody computed yet."]
        return True, [
            f"{target} ({_label()})",
            f"Employees: {t['count']:g}",
            f"Gross: PHP {t['gross']:,.2f}",
            f"Net: PHP {t['net']:,.2f}",
            f"Overtime pay: PHP {t['ot_pay']:,.2f}",
        ]
    if not totals:
        return False, ["Nothing computed yet."]
    lines = [f"{'Department':<16}{'Net pay':>16}"]
    lines += [f"{dept:<16}{totals[dept]['net']:>16,.2f}" for dept in sorted(totals)]
    lines.append(f"{'Company':<16}{sum(t['net'] for t in totals.values()):>16,.2f}")
    pending = sorted(_departments() - set(totals))
    if pending:
        lines.append(f"Not computed: {', '.join(pending)}")
    return True, _fit(lines)

def overtime_cost(department: str) -> tuple[bool, list[str]]:
    totals = department_totals()
    target = department.strip().lower()
    if target:
        if target not in _departments():
            return False, [f"No department named {department.strip()}."]
        t = totals.get(target)
        if t is None:
            return False, [f"{target}: nobody computed yet."]
        return True, [
            f"{target} overtime ({_label()})",
            f"Overtime hours: {t['ot_hours']:,.2f}",
            f"Overtime pay: PHP {t['ot_pay']:,.2f}",
        ]
    if not totals:
        return False, ["Nothing computed yet."]
    lines = [f"{'Department':<16}{'Hours':>8}{'Pay':>16}"]
    lines += [f"{dept:<16}{totals[dept]['ot_hours']:>8,.2f}{totals[dept]['ot_pay']:>16,.2f}" for dept in sorted(totals)]
    lines.append(f"{'Company':<16}{sum(t['ot_hours'] for t in totals.values()):>8,.2f}{sum(t['ot_pay'] for t in totals.values()):>16,.2f}")
    return True, _fit(lines)

def missing_employees() -> list[str]:
    payrolls = get_payrolls()
    return [r.username for r in payroll_staff() if r.username not in payrolls]

def lock_period(confirm: str) -> tuple[bool, list[str]]:
    if confirm != "yes":
        return False, ["Lock cancelled."]
    if is_locked():
        return False, ["This period is already locked."]
    missing = missing_employees()
    if missing:
        return False, [f"{len(missing)} employee(s) not computed:", *missing[: MAX_ROWS - 1]]
    lock()
    changes.notify()
    return True, [f"Period '{_label()}' ({current_tag()}) locked.", "Attendance, salary and payslips are now frozen."]

__all__ = ["department_summary", "overtime_cost", "lock_period", "missing_employees", "department_totals"]