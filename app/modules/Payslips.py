import os

def payslip_text(employee, payroll_data, period_label):
    leave_balance = employee.get("leave_balance", 12)

    payslip_layout = [
        "======================================================",
        "             PAYWISE  PAYSLIP             ",
        "======================================================",
        f"Pay Period : {period_label}",
        f"Employee : {payroll_data['employee_name']} ({payroll_data['username']})",
        f"Department : {payroll_data['department']}",
        f"Category : {payroll_data['category']}",
        "------------------------------------------------------",
        "EARNINGS",
        f"Regular Pay ({payroll_data['regular_hours']} hrs) : PHP {payroll_data['regular_pay']:,.2f}",
        f"Overtime ({payroll_data['overtime_type']} {payroll_data['overtime_multiplier']:.2f}x, {payroll_data['overtime_hours']} hrs) : PHP {payroll_data['overtime_pay']:,.2f}",
        f"GROSS PAY : PHP {payroll_data['gross_pay']:,.2f}",
        "------------------------------------------------------",
        "DEDUCTIONS",
    ]

    # upd8: pag walang undertime or unpaid leave, omit them nlng sa print. BAT AYAW GUMANA -> kulang ng append x-x

    undertime = payroll_data.get("undertime_deduction", 0)
    unpaid_leave = payroll_data.get("unpaid_leave_deduction", 0)

    if undertime > 0:
        payslip_layout.append(f"Undertime Deduction : PHP {undertime:,.2f}")
    if unpaid_leave > 0:
        payslip_layout.append(f"Unpaid Leave Deduction : PHP {unpaid_leave:,.2f}")

    payslip_layout.extend([
        f"SSS ({payroll_data['sss_bracket']}) : PHP {payroll_data['sss_deduction']:,.2f}",
        f"PhilHealth : PHP {payroll_data['philhealth_deduction']:,.2f}",
        f"Pag-IBIG : PHP {payroll_data['pagibig_deduction']:,.2f}",
        f"TOTAL DEDUCTIONS : PHP {payroll_data['total_deductions']:,.2f}",
        "------------------------------------------------------",
        f"NET PAY : PHP {payroll_data['net_pay']:,.2f}",
        f"Remaining Leave Balance  : {leave_balance} day(s)",
        "======================================================",
    ])

    warnings = payroll_data.get("warnings" ,[])
    if len(warnings) > 0:
        payslip_layout.append("NOTICE:")
        for note in warnings:
            payslip_layout.append("- " + str(note))
        payslip_layout.append("======================================================")
    return "\n".join(payslip_layout) + "\n"


def update_master_index(period_tag, username, employee_name, net_pay, filename):
    index_filename = f"payslip_index_{period_tag}.txt"
    kept_lines = []

    if os.path.exists(index_filename):
        file = open(index_filename, "r")
        for line in file:
            clean = line.strip()
            if clean != "":
                if not clean.startswith(username + "|"):
                    kept_lines.append(clean)
        file.close()

    new_entry = f"{username}|{employee_name}|{net_pay:.2f}|{filename}"
    kept_lines.append(new_entry)

    file = open(index_filename, "w")
    for entry in kept_lines:
        file.write(entry + "\n")
    file.close()

    return index_filename

def generate_single_payslip(employee, payroll_data, period_label, period_tag, overwrite=False):
    username = employee["username"]
    filename = "payslip_" + username + "_" + period_tag + ".txt"

    if os.path.exists(filename) and overwrite == False:
        messages = [
            f"DUPLICATE: '{filename}' already exists.",
            "Set Overwrite to 'y' to replace it.",
        ]
        return False, messages

    rendered_payslip = payslip_text(employee, payroll_data, period_label)

    try:
        file = open(filename, "w")
        file.write(rendered_payslip)
        file.close()

        index_file = update_master_index(
            period_tag,
            username,
            payroll_data["employee_name"],
            payroll_data["net_pay"],
            filename,
        )
        messages = [
            f"Generated: {filename}",
            f"Indexed in: {index_file}",
            f"Employee: {payroll_data['employee_name']}",
            f"Net Pay: PHP {payroll_data['net_pay']:,.2f}",
        ]
        return True, messages
    except OSError as err:
       return False, [f"ERROR: Could not save file ({err})."]

def batch_generate_department(employees_dict, computed_payrolls, department_name, period_label, period_tag, overwrite=False):
    target_dept = department_name.strip().lower()
    if target_dept == "":
        return False, ["ERROR: Please enter a department name."]

    generated_files = []
    skipped_users = []

    for username, employee in employees_dict.items():
        emp_dept = employee.get("department", "").strip().lower()
        emp_status = employee.get("status", "active").strip().lower()

        if emp_dept == target_dept and emp_status == "active":
            if username not in computed_payrolls:
                skipped_users.append(f"{username} (not computed yet)")
            else:
                payroll_data = computed_payrolls[username]
                ok, _ = generate_single_payslip(
                    employee,
                    payroll_data,
                    period_label,
                    period_tag,
                    overwrite=overwrite,
                )
                if ok:
                    generated_files.append("payslip_" + username + "_" + period_tag + ".txt")
                else:
                    skipped_users.append(f"{username} (already exists)")
                # di na q natutuwa

    total_checked = len(generated_files) + len(skipped_users)
    if total_checked == 0:
        return False, [f"ERROR: No active employees found in '{department_name}'."]

    index_file = f"payslip_index_{period_tag}.txt"
    messages = [
        f"Department: {department_name}",
        f"Generated: {len(generated_files)} file(s)",
        f"Skipped: {len(skipped_users)} employee(s)",
        f"Index: {index_file}",
    ]

    for fname in generated_files:
        messages.append("+ " + fname)
    for item in skipped_users:
        messages.append("- " + item)

    has_generated = len(generated_files) > 0
    return has_generated, messages


# do : connect to the rest of the app ;-;