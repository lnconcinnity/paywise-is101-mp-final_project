from terminal import *
from app.components.ActionPage import Action, ActionPage
from app.components.EmployeeForms import add_form, view_form, search_form, deactivate_form

def EmployeeRecordsPage() -> Page:
    return ActionPage(
        "Employee Records",
        "employee_records",
        [
            Action("Add New Employee", add_form, ("Register a new employee account.", "Enter cycles a choice.")),
            Action("View Employee", view_form, ("Find by first name, last name", "or username.")),
            Action("Search Filter", search_form, ("Filter by department,", "category or status.")),
            Action("Deactivate Employee", deactivate_form, ("Disable an employee's account.",)),
        ],
    )

__all__ = ["EmployeeRecordsPage"]