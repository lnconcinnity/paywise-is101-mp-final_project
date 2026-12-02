from dataclasses import dataclass, field
from app.modules.GlobalStore import use_store

@dataclass(frozen=True)
class Section:
    label: str
    page: str
    actions: tuple[str, ...] = field(default_factory=tuple)

EMPLOYEE_ACTIONS = (
    "Add New Employee",
    "View Employee",
    "Search Filter",
    "Deactivate Employee",
)

TIME_ACTIONS = (
    "Log weekly hours",
)

SALARY_ACTIONS = (
    "Compute Pay",
)

PAYROLL_ACTIONS = (
    "Generate Payslips",
)

REPORT_ACTIONS = (
    "Department Summary",
    "Overtime Cost",
    "Lock Period",
    "Save Data",
    "Load Data",
)

SECTIONS: dict[str, tuple[Section, ...]] = {
    "hr_manager": (
        Section("Employee Records", "employee_records", EMPLOYEE_ACTIONS),
        Section("Time Tracking", "time_tracking", TIME_ACTIONS),
    ),
    "payroll_manager": (
        Section("Salary & Overtime Compensation", "salary_overtime", SALARY_ACTIONS),
        Section("Payroll Generation", "payroll_generation", PAYROLL_ACTIONS),
        Section("Reports & Period Locking", "reports_period_locking", REPORT_ACTIONS),
    ),
}

ROLE_TITLES = {
    "hr_manager": "HR Manager",
    "payroll_manager": "Payroll Manager",
}

def navigate(name: str) -> bool:
    try:
        use_store.get("pagination").goto(name)
    except KeyError:
        return False
    return True

def go_home() -> None:
    if use_store.get("current_user") is None or not navigate("navigation"):
        navigate("login")

__all__ = ["Section", "SECTIONS", "EMPLOYEE_ACTIONS", "TIME_ACTIONS", "SALARY_ACTIONS", "PAYROLL_ACTIONS", "REPORT_ACTIONS", "ROLE_TITLES", "navigate", "go_home"]