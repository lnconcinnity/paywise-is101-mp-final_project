from app.lib.errors import PeriodLockedError
from app.modules.GlobalStore import use_store

PERIOD_LOCKED_MESSAGE = "This payroll period is locked. No further edits allowed."
DEFAULT_TAG = "Aug2026"
DEFAULT_LABEL = "Aug 1-15, 2026"

def current_tag() -> str:
    return use_store.get("period_tag") or DEFAULT_TAG

def current_label() -> str:
    return use_store.get("period_label") or DEFAULT_LABEL

def is_locked() -> bool:
    return bool(use_store.get("is_period_locked"))

def ensure_open() -> None:
    if is_locked():
        raise PeriodLockedError(PERIOD_LOCKED_MESSAGE)

def lock() -> None:
    use_store.set("is_period_locked", True)

__all__ = ["PERIOD_LOCKED_MESSAGE", "current_tag", "current_label", "is_locked", "ensure_open", "lock"]
