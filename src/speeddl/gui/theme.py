"""
Monet-inspired dynamic color theming.

Generates a full Material You style tonal palette from a single seed
color, the same way Android's wallpaper-based "Monet" engine derives
primary/secondary/surface roles from one accent. The palette is then
rendered into a Qt stylesheet so the whole app reacts to one setting
instead of scattering hex codes across every widget.
"""
import colorsys
from dataclasses import dataclass


def _hex_to_rgb(hex_color: str) -> tuple:
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb: tuple) -> str:
    return '#{:02x}{:02x}{:02x}'.format(*(max(0, min(255, int(c))) for c in rgb))


def _tone(hex_color: str, lightness: float, saturation_scale: float = 1.0) -> str:
    """Return a tonal variant of hex_color at a target lightness (0-1)."""
    r, g, b = (c / 255 for c in _hex_to_rgb(hex_color))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    s = max(0.0, min(1.0, s * saturation_scale))
    r2, g2, b2 = colorsys.hls_to_rgb(h, lightness, s)
    return _rgb_to_hex((r2 * 255, g2 * 255, b2 * 255))


@dataclass
class MonetPalette:
    """Material-You-style tonal roles derived from a single seed color."""
    seed: str
    dark_mode: bool

    def __post_init__(self):
        s = self.seed
        if self.dark_mode:
            self.primary = _tone(s, 0.80)
            self.on_primary = _tone(s, 0.14)
            self.primary_container = _tone(s, 0.30)
            self.on_primary_container = _tone(s, 0.90)

            self.secondary = _tone(s, 0.72, 0.35)
            self.secondary_container = _tone(s, 0.26, 0.35)

            self.surface = _tone(s, 0.09, 0.25)
            self.surface_variant = _tone(s, 0.16, 0.30)
            self.surface_container = _tone(s, 0.13, 0.28)
            self.surface_container_high = _tone(s, 0.18, 0.28)
            self.surface_container_highest = _tone(s, 0.22, 0.28)

            self.on_surface = _tone(s, 0.92, 0.10)
            self.on_surface_variant = _tone(s, 0.78, 0.15)

            self.outline = _tone(s, 0.45, 0.20)
            self.error = "#f2b8b5"
            self.on_error_container = "#601410"
        else:
            self.primary = _tone(s, 0.42)
            self.on_primary = "#ffffff"
            self.primary_container = _tone(s, 0.90)
            self.on_primary_container = _tone(s, 0.16)

            self.secondary = _tone(s, 0.40, 0.35)
            self.secondary_container = _tone(s, 0.88, 0.35)

            self.surface = _tone(s, 0.98, 0.10)
            self.surface_variant = _tone(s, 0.90, 0.20)
            self.surface_container = _tone(s, 0.94, 0.15)
            self.surface_container_high = _tone(s, 0.91, 0.18)
            self.surface_container_highest = _tone(s, 0.88, 0.18)

            self.on_surface = _tone(s, 0.10, 0.10)
            self.on_surface_variant = _tone(s, 0.30, 0.15)

            self.outline = _tone(s, 0.55, 0.15)
            self.error = "#8c1d18"
            self.on_error_container = "#f9dedc"

        self.success = _tone(s, 0.65 if self.dark_mode else 0.35, 0.55)


# A handful of curated Monet seed colors, similar to the wallpaper swatches
# Android offers when you long-press the home screen.
PRESET_SEEDS = {
    "Amethyst": "#7C5CFF",
    "Ocean": "#2F8FCE",
    "Forest": "#4CAF7D",
    "Sunset": "#FF7A59",
    "Rose": "#E75A8C",
    "Slate": "#5C6BC0",
}

DEFAULT_SEED = PRESET_SEEDS["Amethyst"]


def build_stylesheet(seed: str = DEFAULT_SEED, dark_mode: bool = True) -> str:
    p = MonetPalette(seed, dark_mode)

    return f"""
    * {{
        font-family: "Inter", "Segoe UI", "Noto Sans", sans-serif;
        outline: none;
    }}

    QMainWindow, QDialog {{
        background-color: {p.surface};
        color: {p.on_surface};
    }}

    QWidget {{
        color: {p.on_surface};
    }}

    QLabel {{
        background: transparent;
    }}

    QToolBar {{
        background-color: {p.surface_container};
        border: none;
        padding: 6px;
        spacing: 6px;
    }}

    QToolBar QToolButton {{
        background-color: transparent;
        color: {p.on_surface_variant};
        border-radius: 18px;
        padding: 8px 14px;
        font-weight: 600;
    }}

    QToolBar QToolButton:hover {{
        background-color: {p.surface_container_high};
    }}

    QToolBar QToolButton:pressed {{
        background-color: {p.secondary_container};
    }}

    QLineEdit {{
        background-color: {p.surface_container_high};
        border: 1px solid {p.outline};
        border-radius: 12px;
        padding: 8px 12px;
        selection-background-color: {p.primary};
        selection-color: {p.on_primary};
    }}

    QLineEdit:focus {{
        border: 2px solid {p.primary};
        padding: 7px 11px;
    }}

    QPushButton {{
        background-color: {p.primary_container};
        color: {p.on_primary_container};
        border: none;
        border-radius: 12px;
        padding: 8px 18px;
        font-weight: 600;
    }}

    QPushButton:hover {{
        background-color: {p.primary};
        color: {p.on_primary};
    }}

    QPushButton:pressed {{
        background-color: {p.secondary};
    }}

    QPushButton:disabled {{
        background-color: {p.surface_container_high};
        color: {p.outline};
    }}

    QPushButton#destructive {{
        background-color: transparent;
        color: {p.error};
        border: 1px solid {p.error};
    }}

    QPushButton#destructive:hover {{
        background-color: {p.on_error_container};
    }}

    QPushButton#primaryAction {{
        background-color: {p.primary};
        color: {p.on_primary};
    }}

    QTableWidget {{
        background-color: {p.surface};
        alternate-background-color: {p.surface_container};
        gridline-color: transparent;
        border: none;
        border-radius: 14px;
        selection-background-color: {p.secondary_container};
        selection-color: {p.on_surface};
    }}

    QTableWidget::item {{
        padding: 8px;
        border-bottom: 1px solid {p.surface_variant};
    }}

    QHeaderView::section {{
        background-color: {p.surface_container};
        color: {p.on_surface_variant};
        padding: 10px;
        border: none;
        font-weight: 600;
    }}

    QProgressBar {{
        background-color: {p.surface_variant};
        border: none;
        border-radius: 8px;
        height: 14px;
        text-align: center;
        color: {p.on_surface};
    }}

    QProgressBar::chunk {{
        background-color: {p.primary};
        border-radius: 8px;
    }}

    QStatusBar {{
        background-color: {p.surface_container};
        color: {p.on_surface_variant};
    }}

    QMenu {{
        background-color: {p.surface_container_high};
        color: {p.on_surface};
        border: 1px solid {p.outline};
        border-radius: 10px;
        padding: 6px;
    }}

    QMenu::item {{
        padding: 8px 20px;
        border-radius: 8px;
    }}

    QMenu::item:selected {{
        background-color: {p.primary_container};
        color: {p.on_primary_container};
    }}

    QTabWidget::pane {{
        border: none;
        background-color: {p.surface_container};
        border-radius: 12px;
    }}

    QTabBar::tab {{
        background-color: transparent;
        color: {p.on_surface_variant};
        padding: 10px 18px;
        margin-right: 4px;
        border-top-left-radius: 10px;
        border-top-right-radius: 10px;
    }}

    QTabBar::tab:selected {{
        background-color: {p.primary_container};
        color: {p.on_primary_container};
        font-weight: 600;
    }}

    QGroupBox {{
        background-color: {p.surface_container};
        border: 1px solid {p.surface_variant};
        border-radius: 12px;
        margin-top: 12px;
        padding: 14px;
        font-weight: 600;
    }}

    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 12px;
        padding: 0 6px;
        color: {p.primary};
    }}

    QCheckBox {{
        spacing: 8px;
    }}

    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border-radius: 5px;
        border: 2px solid {p.outline};
    }}

    QCheckBox::indicator:checked {{
        background-color: {p.primary};
        border: 2px solid {p.primary};
    }}

    QSpinBox, QComboBox {{
        background-color: {p.surface_container_high};
        border: 1px solid {p.outline};
        border-radius: 10px;
        padding: 6px 10px;
    }}

    QComboBox QAbstractItemView {{
        background-color: {p.surface_container_high};
        color: {p.on_surface};
        selection-background-color: {p.primary_container};
        selection-color: {p.on_primary_container};
        border-radius: 8px;
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 0;
    }}

    QScrollBar::handle:vertical {{
        background: {p.outline};
        border-radius: 5px;
        min-height: 24px;
    }}

    QScrollBar::handle:vertical:hover {{
        background: {p.primary};
    }}

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}

    QToolTip {{
        background-color: {p.surface_container_highest};
        color: {p.on_surface};
        border: 1px solid {p.outline};
        border-radius: 6px;
        padding: 4px 8px;
    }}
    """


def status_color(status_value: str, dark_mode: bool = True, seed: str = DEFAULT_SEED) -> str:
    """Return an accent color for a given download status, tied to the seed."""
    p = MonetPalette(seed, dark_mode)
    mapping = {
        "downloading": p.primary,
        "queued": p.on_surface_variant,
        "paused": "#e8a33d",
        "completed": p.success,
        "failed": p.error,
        "cancelled": p.outline,
    }
    return mapping.get(status_value, p.on_surface)
