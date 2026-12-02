import glob
import hashlib
import json
import os

from app.lib import changes
from app.lib.errors import DataFileError, IntegrityError
from app.modules.Databases import users_db
from app.modules.GlobalStore import use_store
from app.modules.Periods import current_label, current_tag
from app.modules.Salary import get_payrolls
from app.modules.UserRecord import UserRecord

SAVES_DIR = "saves"
AUTOSAVE = os.path.join(SAVES_DIR, "autosave.json")

def _digest(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()

def _snapshot() -> dict:
    return {
        "users": {str(rid): row for rid, row in users_db.rows.items()},
        "next_id": users_db.next_id,
        "payrolls": get_payrolls(),
        "period_tag": current_tag(),
        "period_label": current_label(),
        "locked": bool(use_store.get("is_period_locked")),
    }

def _verified_body(data) -> dict:
    try:
        body, checksum = data["body"], data["checksum"]
    except (KeyError, TypeError) as err:
        raise DataFileError("The file has no checksum.") from err
    if _digest(body) != checksum:
        raise IntegrityError("Integrity check failed. The file was changed or damaged; nothing was loaded.")
    return body

def _restore(body: dict) -> None:
    users_db.rows.clear()
    users_db.hash.clear()
    for key, row in body["users"].items():
        rid = int(key)
        users_db.rows[rid] = row
        users_db.hash[row[users_db.indexer]] = rid
    users_db.next_id = body["next_id"]
    use_store.set("computed_payrolls", body["payrolls"])
    use_store.set("period_tag", body["period_tag"])
    use_store.set("period_label", body["period_label"])
    use_store.set("is_period_locked", body["locked"])
    use_store.set("user_accounts", {
        row["username"]: {"account": UserRecord(int(key)), "security": {"login_attempts": 0, "locked": False}}
        for key, row in body["users"].items()
    })

def save(path: str) -> tuple[bool, list[str]]:
    body = _snapshot()
    data = {"checksum": _digest(body), "body": body}
    temp = f"{path}.tmp"
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(temp, "w") as file:
            json.dump(data, file, indent=2)
        os.replace(temp, path)
    except OSError as err:
        return False, [f"Could not save: {err}"]
    return True, [f"Saved to {path}.", f"{len(body['users'])} record(s), checksum recorded."]

def load(path: str) -> tuple[bool, list[str]]:
    try:
        with open(path) as file:
            data = json.load(file)
    except FileNotFoundError:
        return False, [f"No file named {path}."]
    except (OSError, json.JSONDecodeError):
        return False, [f"{path} is not a valid data file."]
    try:
        body = _verified_body(data)
    except (IntegrityError, DataFileError) as err:
        return False, [str(err)]
    _restore(body)
    changes.notify()
    return True, [f"Loaded {path}.", f"{len(body['users'])} record(s) restored."]

def autosave() -> None:
    save(AUTOSAVE)

def load_latest() -> tuple[bool, list[str]]:
    files = sorted(glob.glob(os.path.join(SAVES_DIR, "*.json")), key=os.path.getmtime, reverse=True)
    problems: list[str] = []
    for path in files:
        ok, messages = load(path)
        if ok:
            return True, messages
        problems.extend(messages)
    if problems:
        return False, problems
    return False, ["No saved data. Starting fresh."]

__all__ = ["save", "load", "autosave", "load_latest"]