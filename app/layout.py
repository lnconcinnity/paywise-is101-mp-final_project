from app.modules.UserRecord import UserRecord
from terminal import *
from app.modules.GlobalStore import use_store
import app.pages as pages


def layout() -> Pagination:
    pagination = Pagination(
        pages.LoginPage(),
        pages.NavigationPage(),
        pages.EmployeeRecordsPage(),
        pages.TimeTrackingPage(),
        pages.SalaryOvertimePage(),
        pages.PayrollGenerationPage(),
        pages.ReportsPeriodLockingPage(),
    )
    use_store.set("pagination", pagination)
    return pagination