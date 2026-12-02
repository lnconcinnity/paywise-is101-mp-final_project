from terminal import *
from app.components.ActionPage import Action, ActionPage
from app.components.FormPanel import FormPanel, Text, Choice
from app.modules.Persistence import load, save
from app.modules.Reports import department_summary, lock_period, overtime_cost

DEFAULT_FILE = "saves/roster.json"
WIDTH = 46
ROWS = 8

def _department_field() -> Text:
    return Text("department", "Department (blank = all)", width=18)

def _summary_form(on_back) -> FormPanel:
    return FormPanel(
        "Department Summary",
        [_department_field()],
        "Show",
        lambda v: department_summary(v["department"]),
        on_back,
        width=WIDTH,
        rows=ROWS,
        keep_on_success=True,
        style=(BRIGHT_YELLOW,),
    )

def _overtime_form(on_back) -> FormPanel:
    return FormPanel(
        "Overtime Cost",
        [_department_field()],
        "Show",
        lambda v: overtime_cost(v["department"]),
        on_back,
        width=WIDTH,
        rows=ROWS,
        keep_on_success=True,
        style=(BRIGHT_YELLOW,),
    )

def _lock_form(on_back) -> FormPanel:
    return FormPanel(
        "Lock Period",
        [Choice("confirm", "Lock this period?", ("no", "yes"))],
        "Lock",
        lambda v: lock_period(v["confirm"]),
        on_back,
        width=WIDTH,
        rows=ROWS,
        style=(BRIGHT_RED,),
    )

def _save_form(on_back) -> FormPanel:
    return FormPanel(
        "Save Data",
        [Text("file", "File", width=26, default=DEFAULT_FILE)],
        "Save",
        lambda v: save(v["file"]),
        on_back,
        width=WIDTH,
        rows=ROWS,
        keep_on_success=True,
        style=(BRIGHT_YELLOW,),
    )

def _load_form(on_back) -> FormPanel:
    return FormPanel(
        "Load Data",
        [Text("file", "File", width=26, default=DEFAULT_FILE)],
        "Load",
        lambda v: load(v["file"]),
        on_back,
        width=WIDTH,
        rows=ROWS,
        keep_on_success=True,
        style=(BRIGHT_RED,),
    )

def ReportsPeriodLockingPage() -> Page:
    return ActionPage(
        "PayWise - Reports & Period Locking",
        "reports_period_locking",
        [
            Action("Department Summary", _summary_form, ("Totals by department.", "Leave blank for company-wide.")),
            Action("Overtime Cost", _overtime_form, ("Overtime hours and pay.", "Leave blank for company-wide.")),
            Action("Lock Period", _lock_form, ("Freezes attendance, salary and payslips.", "Every employee must be computed first.", "Cannot be undone.")),
            Action("Save Data", _save_form, ("Writes users and payroll to a file.", "A checksum is stored with it.")),
            Action("Load Data", _load_form, ("Restores a saved file.", "Refused if the checksum fails.")),
        ],
    )

__all__ = ["ReportsPeriodLockingPage"]