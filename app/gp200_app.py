"""GP-200JR desktop app (Qt Quick, spec 004): pedalboard, workbench and chat with Claude. Run: bin/gp200-app"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # app/ modules are top-level (theme, model, chat, bridge)

from PyQt6.QtCore import QUrl  # noqa: E402
from PyQt6.QtGui import QGuiApplication  # noqa: E402
from PyQt6.QtQml import QQmlApplicationEngine  # noqa: E402
from PyQt6.QtQuick import QQuickWindow  # noqa: E402
from PyQt6.QtQuickControls2 import QQuickStyle  # noqa: E402

import art  # noqa: E402
import theme  # noqa: E402
from audio import Listener
from bridge import Board, ChatView, ScalesView, TrainerView, wire_lessons  # noqa: E402
from chat import ChatHub  # noqa: E402
from model import Pedal, Workbench, g  # noqa: E402
from scales import Metronome, Scales
from synth import Player
from trainer import Trainer  # noqa: E402

QML = Path(__file__).resolve().parent / "qml" / "Main.qml"


class Shell:
    """Owns the model objects and the engine; wiring only (what 003's MainWindow did)."""

    def __init__(self, app, pedal=None, hub=None, listener=None, trainer=None, metro=None, player=None):
        theme.apply(app.platformName())
        QQuickStyle.setStyle("Basic")
        self.pedal = pedal or Pedal()
        self.hub = hub or ChatHub(self.pedal)
        self.wb = Workbench(self.pedal)
        self.board = Board(self.wb)
        self.slot_chat, self.global_chat = ChatView(self.hub, self.wb), ChatView(self.hub, self.wb, True)
        self.hub.wrote_slots.connect(self._wrote)
        self.listener = listener or Listener()
        t = trainer or Trainer()
        self.trainer = TrainerView(self.listener, t)
        self.scales = Scales(t, metro or Metronome())  # the Metronome creates its QSoundEffects only when a metronome run starts
        self.trainer.scales = self.scales
        self.scales_view = ScalesView(self.scales, self.trainer)
        self.drill, self.today, self.route = wire_lessons(self.trainer, player or Player())
        self.engine = QQmlApplicationEngine()
        ctx = self.engine.rootContext()
        for name, obj in (("T", theme.qml_tokens()), ("R", art.load_manifest(theme.render_dir + "/manifest.json")), ("board", self.board), ("slotChat", self.slot_chat),
                          ("globalChat", self.global_chat), ("pedal", self.pedal), ("trainer", self.trainer), ("scalesView", self.scales_view),
                          ("drill", self.drill), ("today", self.today), ("route", self.route)):
            ctx.setContextProperty(name, obj)
        self.engine.warnings.connect(lambda ws: [print(w.toString(), file=sys.stderr) for w in ws])
        self.engine.load(QUrl.fromLocalFile(str(QML)))
        app.aboutToQuit.connect(self.pedal.stop)
        app.aboutToQuit.connect(lambda: self.trainer.setListening(False))
        self.board.rescan()

    def _wrote(self, slots):
        self.wb.reload_after_claude(slots)
        if slots:
            self.pedal.scan(slots)


def main():
    if theme.os.environ.get("GP200_GLASS") != "0":
        QQuickWindow.setDefaultAlphaBuffer(True)  # needed for the translucent glass window
    app = QGuiApplication(sys.argv)
    app.setDesktopFileName("gp200")  # Wayland app_id = gp200 (desktop entry, icon, Hyprland rule)
    shell = Shell(app)
    if not shell.engine.rootObjects():
        sys.exit(1)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
