"""Render the real Windows widgets with synthetic rooms, without displaying a window."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from overlay.window import Orbit, Qt, application

app = application()
dest = Path("screens")
dest.mkdir(exist_ok=True)
win = Orbit(True, True)
win.setAttribute(Qt.WA_DontShowOnScreen)
win.hotkey = "F6"
for lang, width, height in (("en", 1184, 764), ("tw", 945, 634), ("zh", 1080, 700)):
    win.language(lang)
    win.resize(width, height)
    win.show()
    win.refresh()
    win.show_status()
    win.view.setFocus()
    app.processEvents()
    assert win.grab().scaledToWidth(width, Qt.SmoothTransformation).save(str(dest / f"{lang}.png"))
    print(lang, win.size(), win.panel.minimumSizeHint())
win.close()
