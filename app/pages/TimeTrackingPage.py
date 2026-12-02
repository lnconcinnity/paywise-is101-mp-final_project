from terminal import *
from app.components.ActionPage import Action, ActionPage
from app.components.FormPanel import FormPanel, Text, Choice
from app.modules.Attendance import WORK_DAYS, leave_options, open_leave_options, record_week

def _weekly_form(on_back) -> FormPanel:
    def submit(v: dict[str, str]):
        days = [v[f"day{i}"] for i in range(1, WORK_DAYS + 1)]
        return record_week(v["employee"], days, v["leave"])

    return FormPanel(
        "Weekly Attendance",
        [
            Text("employee", "Employee", width=14),
            *(Text(f"day{i}", f"Day {i}", width=14) for i in range(1, WORK_DAYS + 1)),
            Choice(
                "leave", "Paid leave", leave_options(),
                available=lambda v: open_leave_options([v[f"day{i}"] for i in range(1, WORK_DAYS + 1)]),
            ),
        ],
        "Record Week",
        submit,
        on_back,
        width=42,
        rows=WORK_DAYS + 4,
        style=(BRIGHT_YELLOW,),
    )

def TimeTrackingPage() -> Page:
    return ActionPage(
        "PayWise - Attendance & Time Tracking",
        "time_tracking",
        [
            Action("Log weekly hours", _weekly_form, ("Enter hours for each work day.", "Choose a paid leave day, if any.")),
        ],
    )

__all__ = ["TimeTrackingPage"]