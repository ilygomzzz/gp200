"""Hoy (spec 008 E): a daily session of four blocks picked from what is oldest and weakest, plus minutes per day and days in a row."""
import re
from datetime import date, timedelta

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

BLOCKS, BLOCK_S = 4, 240
WARM = ("tech", "scales", "neck")  # first block: something for the fingers


def valid(d):
    """{"days": {iso: seconds}, "log": {"lesson:exercise": iso}}"""
    if not isinstance(d, dict) or not isinstance(d.get("days", {}), dict) or not isinstance(d.get("log", {}), dict):
        return False
    iso = lambda s: isinstance(s, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", s)  # noqa: E731
    return all(iso(k) and type(v) is int for k, v in d.get("days", {}).items()) and all(re.fullmatch(r"[a-z]+:\d", k) and iso(v) for k, v in d.get("log", {}).items())


def streak(days, today, least=60):
    """Days in a row with at least a minute; today may still be missing."""
    n, d = 0, today if days.get(today.isoformat(), 0) >= least else today - timedelta(days=1)
    while days.get(d.isoformat(), 0) >= least:
        n, d = n + 1, d - timedelta(days=1)
    return n


def plan(exercises, pct, log):
    """exercises {lesson: count} -> [(lesson, ex)]: the lessons left alone the longest, then the weakest; inside each, its oldest exercise."""
    old = lambda les: max((log.get(f"{les}:{e}", "") for e in range(1, exercises[les] + 1)), default="")  # noqa: E731
    order = sorted(exercises, key=lambda les: (old(les), pct.get(les, 0)))
    warm = next((les for les in order if les in WARM), order[0])
    rest = [les for les in order if les != warm][:BLOCKS - 1]
    return [(les, min(range(1, exercises[les] + 1), key=lambda e: (log.get(f"{les}:{e}", ""), e))) for les in [warm, *rest]]


class Routine(QObject):
    changed = pyqtSignal()
    opened = pyqtSignal(str, int)  # go to this lesson and exercise

    def __init__(self, trainer, exercises, pct, current):
        """exercises {lesson: count}; pct() -> {lesson: %}; current() -> (lesson, ex, running)."""
        super().__init__()
        self.t, self.exercises, self.pct, self.current = trainer, exercises, pct, current
        self.data = trainer.data.setdefault("today", {})
        self.days, self.log = self.data.setdefault("days", {}), self.data.setdefault("log", {})
        self.blocks, self.i, self.left, self.unsaved, self.done = [], 0, 0, 0, False
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.second)

    def plan(self):
        return plan(self.exercises, self.pct(), self.log)

    def start(self):
        self.blocks, self.i, self.left, self.done = self.plan(), 0, BLOCK_S, False
        self.opened.emit(*self.blocks[0])
        self.changed.emit()

    def next(self):
        if not self.blocks:
            return
        self.i, self.left = self.i + 1, BLOCK_S
        if self.i >= len(self.blocks):
            self.done = True
            return self.end()
        self.opened.emit(*self.blocks[self.i])
        self.changed.emit()

    def end(self):
        self.blocks = []
        self.save()
        self.changed.emit()

    def second(self):
        """Only time with an exercise running counts."""
        les, ex, running = self.current()
        if not running:
            return self.save()
        today = date.today().isoformat()
        self.days[today] = self.days.get(today, 0) + 1
        self.log[f"{les}:{ex}"] = today
        self.unsaved += 1
        if self.unsaved >= 30:
            self.save()
        if self.blocks and (les, ex) == self.blocks[self.i]:
            self.left -= 1
            if self.left <= 0:
                return self.next()
        self.changed.emit()

    def save(self):
        if self.unsaved:
            self.unsaved = 0
            self.t._save()

    def minutes(self):
        return self.days.get(date.today().isoformat(), 0) // 60

    def streak(self):
        return streak(self.days, date.today())
