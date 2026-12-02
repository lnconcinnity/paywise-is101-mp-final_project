from terminal import *
from app.components.ActionPage import Action, ActionPage
from app.components.FormPanel import FormPanel, Text, Choice
from app.modules.Salary import overtime_options, compute_employee_salary

def _compute_form(on_back) -> FormPanel:
    def submit(v: dict[str, str]):
        return compute_employee_salary(
            query=v["employee"],
            overtime_type=v["overtime_type"],
            days_worked=v["days_worked"],
        )

    return FormPanel(
        "Compute Salary",
        [
            Text("employee", "Name / username", width=16),
            Choice("overtime_type", "OT Type", overtime_options()),
            Text("days_worked", "Days (1-15)", width=16, default="15"),
        ],
        "Compute Pay",
        submit,
        on_back,
        width=50,
        rows=11,
        style=(BRIGHT_YELLOW,),
    )

def SalaryOvertimePage() -> Page:
    return ActionPage(
        "PayWise - Salary & Overtime Compensation",
        "salary_overtime",
        [
            Action(
                "Compute Pay",
                _compute_form,
                ("Hours come from the logged week.", "Pick the overtime type.", "Days worked prorates fixed pay."),
            ),
        ],
    )

__all__ = ["SalaryOvertimePage"]
