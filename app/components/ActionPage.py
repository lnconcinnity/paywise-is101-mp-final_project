from dataclasses import dataclass
from typing import Callable
from terminal import *
from terminal.tui.Drawable import Drawable
from app.components.Navigation import go_home

@dataclass(frozen=True)
class Action:
    label: str
    build: Callable[[Callable[[], None]], Drawable]  # receives back(), returns a form with open()/close()
    hints: tuple[str, ...] = ()

def ActionPage(title: str, name: str, actions: list[Action], side: Drawable | None = None) -> Page:
    title_label = TextLabel(title, style=(BOLD, UNDERLINE, BRIGHT_BLUE))

    width = max(len(a.label) for a in actions)
    width = max([width] + [len(line) for a in actions for line in a.hints])
    rows = max(len(a.hints) for a in actions)
    heading = TextLabel("", size=(width, 1), style=(BOLD,))
    body = [TextLabel("", size=(width, 1)) for _ in range(rows)]
    preview = StackLayout(heading, *body)
    descriptions = {a.label: a.hints for a in actions}

    active: Drawable | None = None

    def show(label: str | None) -> None:
        heading.set_text(label or "")
        lines = descriptions.get(label, ())
        for i, row in enumerate(body):
            row.set_text(lines[i] if i < len(lines) else "")
        preview.visible = True

    def back() -> None:
        nonlocal active
        if active:
            active.close()
            active = None
        if side:
            side.visible = False
        left.focus()

    forms = {a.label: a.build(back) for a in actions}

    def opener(label: str):
        def action() -> None:
            nonlocal active
            active = forms[label]
            preview.visible = False
            left.blur()
            active.open()
            if side:
                side.visible = True
        return action

    items = [
        MenuItem(a.label, onSelect=opener(a.label), onFocus=lambda l=a.label: show(l))
        for a in actions
    ]
    items.append(MenuItem("=" * max(len(a.label) for a in actions), style=(DIM,), selectable=False))
    items.append(MenuItem("Back", style=(BRIGHT_RED,), onSelect=go_home, onFocus=lambda: show(None)))
    left = Menu(items)

    sizes = [d.measure((10_000, 10_000)) for d in (preview, *forms.values())]
    slot = StackLayout(preview, *forms.values(), size=(max(s[0] for s in sizes), max(s[1] for s in sizes)))
    for form in forms.values():
        form.close()
    if side:
        side.visible = False

    row = StackLayout(left, slot, *([side] if side else []), orientation="horizontal", spacing=4)
    stack = StackLayout(
        title_label,
        row,
        spacing=1,
        align="center",
        position=(0.5, 0.5),
        anchor_point=(0.5, 0.5),
    )

    def reset() -> None:
        nonlocal active
        for form in forms.values():
            form.close()
        active = None
        if side:
            side.visible = False
        left.blur()
        left.set_index(left.sel.first())
        left.focus()

    reset()
    return Page(stack, name=name, onEnter=reset)

__all__ = ["Action", "ActionPage"]