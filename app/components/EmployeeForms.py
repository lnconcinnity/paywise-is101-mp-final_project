from typing import Callable
from app.components.FormPanel import FormPanel, Text, Choice, Result
from app.components.ResultsPager import ResultPager
from app.modules.Employees import (
    CATEGORIES, SALARY_TYPES, STATUSES, add_employee, find_employees,
    search_employees, deactivate_employee, profile, summary_lines,
)
from terminal.colors import BRIGHT_RED, BRIGHT_YELLOW

RESULT_ROWS = 8
PER_PAGE = 3

def add_form(on_back: Callable[[], None]) -> FormPanel:
    def submit(v: dict) -> Result:
        record, error = add_employee(
            v["first"], v["last"], v["department"].lower(),
            v["category"], v["salary"], v["rate"],
        )
        return (True, [f"Created {record.username}."]) if record else (False, [error])

    return FormPanel(
        "Add New Employee",
        [
            Text("first", "First Name",),
            Text("last", "Last Name"),
            Text("department", "Department", default="Sales"),
            Choice("category", "Category", CATEGORIES),
            Choice("salary", "Pay Type", SALARY_TYPES),
            Text("rate", "Rate", default="0"),
        ],
        "Create Employee", submit, on_back, rows=RESULT_ROWS,
        style=(BRIGHT_YELLOW,)
    )

def paged(pager: ResultPager) -> Result:
    if not pager.items:
        return False, ["No employee found."]
    if len(pager.items) == 1:
        return True, profile(pager.items[0])
    lines = [f"{len(pager.items)} found, page {pager.page + 1} of {pager.pages}"]
    for record in pager.visible():
        lines.extend(summary_lines(record))
    return True, lines

def _turn(pager: ResultPager, delta: int) -> Callable[[], Result]:
    def action() -> Result:
        pager.turn(delta)
        return paged(pager)
    return action

def _listing_form(title: str, fields: list, label: str, find: Callable[[dict], list], on_back: Callable[[], None]) -> FormPanel:
    pager = ResultPager(PER_PAGE)

    def submit(v: dict) -> Result:
        pager.load(find(v))
        return paged(pager)

    return FormPanel(
        title, fields, label, submit, on_back,
        rows=RESULT_ROWS, keep_on_success=True, style=(BRIGHT_YELLOW,),
        actions=[("< Previous Page", _turn(pager, -1)), ("Next Page >", _turn(pager, 1))],
    )

def view_form(on_back: Callable[[], None]) -> FormPanel:
    return _listing_form(
        "View Employee",
        [Text("query", "Name / Username")],
        "Look up",
        lambda v: find_employees(v["query"]),
        on_back,
    )

def search_form(on_back: Callable[[], None]) -> FormPanel:
    return _listing_form(
        "Search Filter",
        [
            Text("department", "Department"),
            Choice("category", "Category", ("any", *CATEGORIES)),
            Choice("status", "Status", ("any", *STATUSES)),
        ],
        "Search",
        lambda v: search_employees(v["department"], v["category"], v["status"]),
        on_back,
    )

def deactivate_form(on_back: Callable[[], None]) -> FormPanel:
    def submit(v: dict) -> Result:
        ok, message = deactivate_employee(v["query"], v["reason"])
        return ok, [message]

    return FormPanel(
        "Deactivate Employee",
        [Text("query", "Username"), Text("reason", "Reason (optional)", width=30)],
        "Deactivate", submit, on_back, rows=RESULT_ROWS,
        style=(BRIGHT_RED,)
    )

__all__ = ["add_form", "view_form", "search_form", "deactivate_form"]