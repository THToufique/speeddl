"""
Bundled application icon.

Loads the Monet-styled icon set shipped under resources/icons at
several sizes so Qt can pick the sharpest one for the window, tray,
and taskbar without any extra resource-compiler step.
"""
from pathlib import Path
from PyQt6.QtGui import QIcon

_ICON_DIR = Path(__file__).resolve().parent.parent / "resources" / "icons"
_SIZES = (16, 32, 48, 128, 256)

_cached_icon = None


def app_icon() -> QIcon:
    """Return the SpeedDL application icon, built from all bundled sizes"""
    global _cached_icon
    if _cached_icon is not None:
        return _cached_icon

    icon = QIcon()
    for size in _SIZES:
        path = _ICON_DIR / f"icon{size}.png"
        if path.exists():
            icon.addFile(str(path))

    _cached_icon = icon
    return icon
