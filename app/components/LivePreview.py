from typing import Callable, Hashable
from terminal import *

class LivePreview(StackLayout):
    def __init__(self, key: Callable[[], Hashable], render: Callable[[], list[str]], rows: int, width: int, style: tuple[int, ...] = ()):
        self._labels = [TextLabel("", size=(width, 1), style=style) for _ in range(rows)]
        super().__init__(*self._labels)
        self._key = key
        self._render = render
        self._seen: object = object()

    def poll(self, input) -> None:
        current = self._key()
        if current != self._seen:
            self._seen = current
            lines = self._render()
            for i, label in enumerate(self._labels):
                label.set_text(lines[i] if i < len(lines) else "")
        super().poll(input)

__all__ = ["LivePreview"]
