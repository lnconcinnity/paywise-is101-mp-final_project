from typing import Any
from terminal import *
from app.components.SplitView import SplitView
from app.modules.GlobalStore import use_store

MAX_LOGIN_ATTEMPTS = 3

def LoginPage() -> Page:
    title = TextLabel("PayWise CLI", style=(BOLD, UNDERLINE, BRIGHT_BLUE))
    header = TextLabel("")
    status = TextLabel("", style=(RED,))
    password = TextInput(prompt="Password: ", clear_text_on_submit=False, hidden=True, style=(BRIGHT_BLUE,))

    account: str | None = None       # username of the selected row
    entries: dict[str, dict] = {}    # username -> store entry
    labels: dict[str, str] = {}      # username -> Title Case display name
    left: Menu | None = None
    form: Menu | None = None
    panel: StackLayout | None = None
    split: StackLayout | None = None

    def clear_password() -> None:
        password.text_buffer = ""
        password.cursor = 0

    def reset_form() -> None:
        clear_password()
        status.set_text("")
        form.set_index(form.sel.first())

    def hide_form() -> None:
        form.blur()
        reset_form()
        form.visible = False

    def show_preview(username: str) -> None:
        nonlocal account
        account = username
        label = labels[username]
        locked = entries[username]["security"]["locked"]
        header.set_text(f"{label} is locked." if locked else f"Sign in as {label}?")
        hide_form()
        panel.visible = True

    def hide_panel() -> None:
        nonlocal account
        account = None
        hide_form()
        panel.visible = False

    def sign_in(entry: dict) -> None:
        entry["security"]["login_attempts"] = 0
        use_store.set("current_user", entry["account"])
        use_store.get("pagination").goto("navigation")

    def enter_form() -> None:
        entry = entries[account]
        if entry["security"]["locked"]:
            return
        if entry["account"].passwordless:
            sign_in(entry)
            return
        reset_form()
        form.visible = True
        left.blur()
        form.focus()

    def back() -> None:
        form.blur()
        left.focus()

    def attempt() -> None:
        entered = password.text_buffer
        clear_password()
        entry = entries[account]
        security = entry["security"]
        if entry["account"].authenticate(entered):
            sign_in(entry)
            return
        security["login_attempts"] += 1
        if security["login_attempts"] >= MAX_LOGIN_ATTEMPTS:
            security["locked"] = True
            back()
            return
        status.set_text("Invalid password.")

    def reset_page() -> None:
        form.blur()
        left.blur()
        left.focus()

    def rebuild(*_: Any) -> None:
        nonlocal left, form, panel, split, account
        entries.clear()
        labels.clear()
        for entry in (use_store.get("user_accounts") or {}).values():
            record = entry["account"]
            if record.deactivated:
                continue
            entries[record.username] = entry
            labels[record.username] = record.name.title()

        width = max(
            [len("Invalid password.")]
            + [len(f"Sign in as {label}?") for label in labels.values()]
            + [len(f"{label} is locked.") for label in labels.values()]
        )
        header.size = (width, 1)
        status.size = (width, 1)
        header.set_text("")
        status.set_text("")
        account = None

        password.onSubmit = lambda _: attempt()

        form = Menu([
            MenuItem(password),
            MenuItem("=" * width, selectable=False, style=(DIM,)),
            MenuItem("Login", onSelect=attempt, style=(BRIGHT_YELLOW, BOLD)),
            MenuItem("Back", onSelect=back, style=(DIM,)),
            MenuItem(status, selectable=False),
        ], autofocus=False)

        items = [
            MenuItem(label, onSelect=enter_form, onFocus=lambda u=username: show_preview(u))
            for username, label in labels.items()
        ]
        if labels:
            items.append(MenuItem("=" * max(len(label) for label in labels.values()), style=(DIM,), selectable=False))
        items.append(MenuItem("Exit", style=(BOLD, BRIGHT_RED), onSelect=Scheduler.stop, onFocus=hide_panel))
        left = Menu(items)

        # Keep everything visible while the SplitView measures the right slot,
        # exactly as the original page did at startup.
        panel = StackLayout(header, form, spacing=1)
        if split is not None:
            stack.remove_child(split)
        split = SplitView(left, panel)
        stack.add_child(split)
        reset_page()

    stack = StackLayout(
        title,
        spacing=1,
        align="center",
        position=(0.5, 0.5),
        anchor_point=(0.5, 0.5),
    )

    use_store.subscribe("user_accounts", rebuild)
    rebuild()

    return Page(stack, name="login", onEnter=reset_page)

__all__ = ["LoginPage"]