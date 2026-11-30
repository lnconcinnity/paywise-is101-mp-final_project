from terminal import *
from app.components.FormPanel import FormPanel, Text, Choice
from app.components.Navigation import go_home
from app.modules.GlobalStore import use_store
from app.modules.Employees import find_employees, search_employees
from app.modules.Payslips import generate_single_payslip, batch_generate_department


def user_to_dict(emp):
    props = emp.manifest.get("properties", {})
    status = "off" if emp.deactivated else "active"
    return {
        "username": emp.username,
        "department": props.get("department", ""),
        "status": status,
        "leave_balance": props.get("leave_balance", 12),
    }


def PayrollGenerationPage() -> Page:
    title = TextLabel("Payroll Generation", style=(BOLD, UNDERLINE, BRIGHT_BLUE))

    def submit(v: dict[str, str]) -> tuple[bool, list[str]]:
        payrolls = use_store.get("computed_payrolls") or {}
        period_label = use_store.get("period_label") or "Aug 1-15, 2026"
        period_tag = v["period_tag"].strip() or "Aug2026"
        overwrite = v["overwrite"].strip().lower() == "y"
        target = v["target"].strip()

        if v["mode"] == "Single":
            matches = find_employees(target)
            if not matches:
                return False, [f"ERROR: No employee found matching '{target}'."]
            if len(matches) > 1:
                return False, ["ERROR: Multiple matches found. Enter exact username."]

            emp_dict = user_to_dict(matches[0])
            username = emp_dict["username"]

            if username not in payrolls:
                return False, [f"ERROR: Compute salary for '{username}' in Module 3 first."]

            return generate_single_payslip(
                employee=emp_dict,
                payroll_data=payrolls[username],
                period_label=period_label,
                period_tag=period_tag,
                overwrite=overwrite,
            )

        active_users = search_employees(department="any", category="any", status="active")
        employees_dict = {}
        for emp in active_users:
            employees_dict[emp.username] = user_to_dict(emp)

        return batch_generate_department(
            employees_dict=employees_dict,
            computed_payrolls=payrolls,
            department_name=target,
            period_label=period_label,
            period_tag=period_tag,
            overwrite=overwrite,
        )

    form = FormPanel(
        "Generate Payslips",
        [
            Choice("mode", "Mode", ("Single", "Batch (Dept)")),
            Text("target", "User / Dept", width=16),
            Text("period_tag", "Period Tag", width=16, default="Aug2026"),
            Text("overwrite", "Overwrite (y/n)", width=16, default="n"),
        ],
        "Generate",
        submit,
        go_home,
        width=54,
        rows=12,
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

    def reset() -> None:
        form.open()

    reset()
    return Page(stack, name="payroll_generation", onEnter=reset)


__all__ = ["PayrollGenerationPage"]