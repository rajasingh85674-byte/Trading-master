"""Single source of truth for Titan Matic / Tactical Neural Matrix UI tokens."""
from pathlib import Path

from kivy.metrics import dp

ROOT_DIR = Path(__file__).resolve().parent
ASSET_DIR = ROOT_DIR / "assets"
DEVANAGARI_FONT = ASSET_DIR / "NotoSansDevanagari-Regular.ttf"

COLORS = {
    "background": "#0B0E14",
    "panel": "#121722",
    "panel_alt": "#171E2B",
    "border": "#293244",
    "border_strong": "#3C4A60",
    "text": "#E7ECF4",
    "muted": "#929DB0",
    "dim": "#626E82",
    "accent": "#55D6BE",
    "accent_dark": "#123C3A",
    "blue": "#71A7FF",
    "green": "#52D69A",
    "red": "#FF6878",
    "amber": "#F2BD5C",
    "white": "#FFFFFF",
}

SPACING = {
    "xs": dp(4),
    "sm": dp(8),
    "md": dp(12),
    "lg": dp(16),
    "xl": dp(22),
    "xxl": dp(28),
}

BUTTON_STATES = {
    "normal": {"fill": "#171E2B", "text": COLORS["text"], "border": COLORS["border"]},
    "active": {"fill": "#123C3A", "text": COLORS["accent"], "border": COLORS["accent"]},
    "pressed": {"fill": "#245C59", "text": COLORS["white"], "border": COLORS["accent"]},
    "disabled": {"fill": "#141923", "text": COLORS["dim"], "border": "#222A37"},
}

BORDER_WIDTH = dp(1)
CORNER_RADIUS = dp(10)
TOUCH_TARGET = dp(50)


def color(value, alpha=None):
    """Convert a #RRGGBB token to a Kivy RGBA tuple."""
    if isinstance(value, str):
        value = value.lstrip("#")
        rgb = tuple(int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    else:
        rgb = tuple(value[:3])
    return rgb + (1.0 if alpha is None else float(alpha),)


def font_name():
    """Return the bundled Devanagari font path if available; otherwise Kivy default."""
    return str(DEVANAGARI_FONT) if DEVANAGARI_FONT.is_file() else "Roboto"
