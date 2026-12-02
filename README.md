# Introduction
**PayWise** is a terminal-based payroll and HR system built for a small company. It handles employee records, time tracking *(attendance),* salary computation, payslip generation, and period locking, and it separates duties between an HR manager and a Payroll Manager. We, Gian Dwayne L. Romero, and Aroll Anne M. Guiang, built it as our **IS00101 Final Project** for Term 1, Year 1 at De La Salle University.

## AI Acknowledgement and Disclosure
We used Claude (Anthropic), specifically the models Haiku 5.5 Low (Gian Romero) and Sonnet 5.5 (Aroll Guiang), as a coding assistant during this project. Claude helped us draft and refactor several modules, including `changes.py`, `LivePreview.py`, `ResultsPager.py`, `Reports.py`, `Salary.py`, and explained alternative approaches when we were deciding how to structure the code. Some specific issues, such as `_measure_vertical_scale` from `Renderer.py` when using GitHub Codespaces' cloud terminal and `InputHandler`'s multi-terminal inclusion, were found by us and fixed with Claude's help. Claude also generated the unit tests in tests/paywise.py after the core project was complete. We reviewed, ran, and modified all generated code, and we can explain how each module works and interacts with the others. The requirements, the role separation, the period-locking rules, and the final design choices were our own. The brief bans AI in the recorded demonstration but doesn't address AI-assisted code. We used AI to speed up drafting and refactoring, and to explore architecture options. Every decision and line of code was reviewed and tested by us.

# Project Details
This section describes how the code is organized, who can use each feature, and the rules the system enforces.

## Module Map and Process Diagram
The heart of code, `app/` is split into shared logic in `app/modules`, reusable UI in `app/components`, and one screen per file in `app/pages`, with internal menthods and processes in `app/lib`. When drawing, `app/pages` and `app/components` imports `tui`, the project's dedicated terminal user interface framework made from scratch that includes color and text format styling.

[![Architecture diagram of lnconcinnity/paywise-is101-mp-final_project](https://gitdiagram.com/lnconcinnity/paywise-is101-mp-final_project/diagram.png)](https://gitdiagram.com/lnconcinnity/paywise-is101-mp-final_project?utm_source=readme&utm_medium=picture)

## Role Matrix
An HR Manager records employees and attendance. A Payroll Manager computes pay, generates payslips, and locks the period.

| Action | HR Manager | Payroll Manager|
| --- | --- | --- |
| **Log in** | Yes | Yes |
| **Add, view, search, and deactivate employees** | Yes | No |
| **Log weekly hours and leave** | Yes | No |
| **Compute Pay** | No | Yes |
| **Generate Payslips** | No | Yes |
| **Query Report Summariies** | No | Yes |
| **Lock Periods** | No | Yes |
| **Save and Load Period Data** | No | Yes |

> *Staff accounts, including the HR Manager and Payroll Manager, cannot be paid or logged, even by the other role.*

## Edge Cases Handled
| Situation | What PayWise does | Checked by |
|---|---|---|
| Staff account used for pay or attendance | Refused with "is a staff account, not a payroll employee." | `test_staff_accounts_cannot_be_paid_or_logged` |
| Hours that are not numbers, negative, NaN, infinite, or over 24 | Rejected with an error on that day | `test_hours_must_be_numbers_in_range` |
| Blank or `0` for a day | Treated as an empty (absent) day | `test_blank_and_zero_both_mean_empty_day` |
| Leave filed on a day with hours logged | Refused | `test_leave_on_a_day_with_hours_is_refused` |
| Leave past the balance | Recorded as unpaid and deducted from pay | `test_excess_leave_is_unpaid_and_deducted` |
| Days worked outside 0 to 15 | Refused | `test_days_worked_out_of_range_is_refused` |
| Fixed-pay employee with fewer days worked | Pay pro-rated by days | `test_fixed_pay_is_pro_rated_by_days_worked` |
| Payslip already exists | Refused unless Overwrite is yes | `test_duplicate_payslip_needs_overwrite` |
| Locked period | Attendance, pay, and payslip edits refused | `test_locked_period_refuses_edits` |
| Corrupt newest save | Startup loads the newest valid save instead | `test_corrupt_newest_save_falls_back_to_older_valid_one` |
| Only corrupt saves exist | Starts fresh, nothing loaded | `test_only_corrupt_save_loads_nothing` |

The rules above are checked by `tests/paywise.py`. Screen behavior is tested by hand.

# Getting Started
PayWise requires Python 3.12 or newer. It uses only the standard library, so there's nothing to install.

From the project root, run:
```bash
python main.py
```

The first run starts fresh with the bootstrap accounts. You can access the initial accounts by typing their first name and last name together, no whitespace and all lowercase.

Each change is saved automatically, and the next run loads the newest valid save. To save a named snapshot, use **Reports & Period Locking > Save Data**.

## Testing
Run the rule tests from the project root:
```bash
python -m unittest tests.paywise -v
```

These tests check the business rules directly, without opening the screens. The screens are tested by hand.

## Data Files
PayWise creates these folders when it needs them:

- `saves/`: manual snapshots and `autosave.json`
- `payslips/`: generated payslips, one folder per period, each with an `index.txt`

Both folders are listed in `.gitignore`, so they won't be committed.

# Limitations

PayWise is an MVP built within the course timeline. These are the parts we chose not to build, or found during testing and did not fix.


- **Salary uses only the latest logged week.** If an employee has more than one week logged in a period, only the most recent week counts toward pay.
- **Corrupt autosave is overwritten on the next change.** If `saves/autosave.json` is corrupt at startup, PayWise reports it and loads nothing. The next edit then autosaves over it. An older valid save, if one exists, is still usable.
- **Startup load messages are not shown.** Load results are computed but not displayed, so a failed load is silent.
- **One payroll period at a time.** PayWise has no way to open the next period. Locking closes the current one.
- **Passwords are stored in plain text.** This is acceptable for a classroom demonstration but not for a real system.
- **The checksum detects corruption, not tampering.** Anyone who edits a save file and recalculates its checksum can change it without detection.
- **Summary and overtime lists show up to 8 rows.** Longer lists show "+N more" rather than paging through every row.
- **No confirmation before re-logging attendance.** Logging a week again replaces the earlier entry without asking first.
- **Hourly pay on resignation uses logged hours only.** There is no separation date. Fixed-pay employees are pro-rated by days worked.
- **The screens differ from the brief's sample layouts.** PayWise uses a terminal UI with navigable pages instead of the sample text screens.