
from terminal import *
from app.components.FormPanel import FormPanel, Text, Choice
from app.components.Navigation import go_home
from app.modules.GlobalStore import use_store
from app.modules.Salary import overtime_options, compute_employee_salary


def SalaryOvertimePage() -> Page:
    title = TextLabel(
        "PayWise - Salary & Overtime Compensation",
        style=(BOLD, UNDERLINE, BRIGHT_BLUE),
    )

    def submit(v):
        payrolls = use_store.get("computed_payrolls")
        if payrolls is None:
            payrolls = {}
            use_store.set("computed_payrolls", payrolls)

        locked = bool(use_store.get("is_period_locked"))

        return compute_employee_salary(
            query=v["employee"],
            regular_hours_text=v["regular_hours"],
            overtime_hours_text=v["overtime_hours"],
            overtime_type=v["overtime_type"],
            days_worked_text=v["days_worked"],
            computed_payrolls=payrolls,
            is_period_locked=locked,
        )

    form = FormPanel(
        "Compute Salary",
        [
            Text("employee", "Name / username", width=16),
            Text("regular_hours", "Regular Hrs", width=16, default="40"),
            Text("overtime_hours", "Overtime Hrs", width=16, default="0"),
            Choice("overtime_type", "OT Type", overtime_options()),
            Text("days_worked", "Days (1-15)", width=16, default="15"),
        ],
        "Compute Pay",
        submit,
        go_home,
        width=48,
        rows=10,
        side=True,
    )

    stack = StackLayout(
        title,
        form,
        spacing=1,
        align="center",
        position=(0.5, 0.5),
        anchor_point=(0.5, 0.5),
    )
    return Page(stack, name="salary_overtime", onEnter=form.open, onExit=form.close)


__all__ = ["SalaryOvertimePage"]