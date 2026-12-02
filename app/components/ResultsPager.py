import math

class ResultPager:
    def __init__(self, per_page: int = 3):
        self.per_page = per_page
        self.items: list = []
        self.page = 0

    def load(self, items: list) -> None:
        self.items = items
        self.page = 0

    @property
    def pages(self) -> int:
        return max(1, math.ceil(len(self.items) / self.per_page))

    def turn(self, delta: int) -> None:
        self.page = min(max(self.page + delta, 0), self.pages - 1)

    def visible(self) -> list:
        start = self.page * self.per_page
        return self.items[start:start + self.per_page]

__all__ = ["ResultPager"]