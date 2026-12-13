"""Opt-in smoke test. Read public lobbies using the packaged worker, never join."""

import sys
from pathlib import Path
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtTest import QTest

from overlay.window import Orbit, Qt, application

app = application()
exe = Path("dist/OrbitHD2/OrbitHD2.exe").resolve()
assert exe.is_file()
win = Orbit(testing=True)
win.setAttribute(Qt.WA_DontShowOnScreen)
win.register()
win.build()
win.show()
win.scope = None
win.started = monotonic()
win.scanning = True
win.worker.start(str(exe), ["--scan"])
deadline = monotonic() + 70
while win.scanning and monotonic() < deadline:
    QTest.qWait(75)
assert not win.scanning and not win.error, (win.error, win.detail)
assert win.data["rooms"], "No Steam results"
assert all(r["privacy"] == 0 for r in win.data["rooms"])
win.show_status()
app.processEvents()
print(
    "Hotkey",
    win.hotkey,
    "public",
    len(win.data["rooms"]),
    "joinable",
    len(win.model.rows),
    "planets",
    len(win.data["planets"]),
    "seconds",
    round(monotonic() - win.started, 1),
)
assert win.model.rows and win.selected()
if "--preview" in sys.argv:
    Path("screens").mkdir(exist_ok=True)
    assert win.grab().scaledToWidth(win.width(), Qt.SmoothTransformation).save("screens/live.png")
win.search.setText("sos")
assert all(r["sos"] or "sos" in r["_terms"] for r in win.model.rows)
win.close()
