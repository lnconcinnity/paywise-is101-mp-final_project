from terminal import *
from app.components.ActionPage import Action, ActionPage
from app.components.FormPanel import FormPanel, Text, Choice
from app.components.LivePreview import LivePreview
from app.modules.GlobalStore import use_store
from app.modules.Payslips import MODES, generate_payslips, preview_lines

PREVIEW_ROWS = 26
PREVIEW_WIDTH = 56

def PayrollGenerationPage() -> Page:
    forms: dict[str, FormPanel] = {}

    def _generate_form(on_back) -> FormPanel:
        def submit(v: dict[str, str]):
            return generate_payslips(
                target=v["target"],
                batch=v["mode"] == MODES[1],
                overwrite=v["overwrite"] == "yes",
            )

        form = FormPanel(
            "Generate Payslips",
            [
                Choice("mode", "Mode", MODES),
                Text("target", "User / Dept", width=16),
                Choice("overwrite", "Overwrite", ("no", "yes")),
            ],
            "Generate",
            submit,
            on_back,
            width=54,
            rows=12,
            style=(BRIGHT_YELLOW,),
        )
        forms["generate"] = form
        return form

    # the preview reads the form lazily, it only polls once the page is built
    def preview_key() -> tuple:
        v = forms["generate"].values()
        # salary replaces the stored dict on every compute, so its identity marks fresh data=
        return (v["mode"], v["target"], id(use_store.get("computed_payrolls")))

    def preview_render() -> list[str]:
        v = forms["generate"].values()
        return preview_lines(v["target"], batch=v["mode"] == MODES[1])

    preview = LivePreview(preview_key, preview_render, rows=PREVIEW_ROWS, width=PREVIEW_WIDTH)

    return ActionPage(
        "Payroll Generation",
        "payroll_generation",
        [
            Action(
                "Generate Payslips",
                _generate_form,
                ("Single: one employee, once computed.", "Batch: every active employee in a department.", "The preview updates as you type."),
            ),
        ],
        side=preview,
    )

__all__ = ["PayrollGenerationPage"]
