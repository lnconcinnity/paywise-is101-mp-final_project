_listeners: list = []

def subscribe(listener) -> None:
    _listeners.append(listener)

def notify() -> None:
    for listener in _listeners:
        listener()

__all__ = ["subscribe", "notify"]