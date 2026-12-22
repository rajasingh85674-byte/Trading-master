"""Reusable dark-terminal HUD widgets."""
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

try:
    from .theme import BUTTON_STATES, COLORS, CORNER_RADIUS, SPACING, TOUCH_TARGET, color, font_name
except ImportError:
    from theme import BUTTON_STATES, COLORS, CORNER_RADIUS, SPACING, TOUCH_TARGET, color, font_name


class TerminalLabel(Label):
    """Label with app font fallback and consistent terminal palette defaults."""
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", font_name())
        kwargs.setdefault("color", color(COLORS["text"]))
        kwargs.setdefault("halign", "left")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.bind(size=self._sync_text_size)

    def _sync_text_size(self, *_):
        self.text_size = (max(0, self.width), None)


class TerminalButton(Button):
    """Large-hit-area button with immediate normal/active/pressed/disabled feedback."""
    active = BooleanProperty(False)

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", font_name())
        kwargs.setdefault("font_size", "14sp")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", TOUCH_TARGET)
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("color", color(COLORS["text"]))
        kwargs.setdefault("markup", False)
        super().__init__(**kwargs)
        self.padding = (SPACING["sm"], SPACING["xs"])
        with self.canvas.before:
            self._fill_color = Color(*color(BUTTON_STATES["normal"]["fill"]))
            self._fill = RoundedRectangle(pos=self.pos, size=self.size, radius=[CORNER_RADIUS])
        with self.canvas.after:
            self._border_color = Color(*color(BUTTON_STATES["normal"]["border"]))
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, CORNER_RADIUS), width=dp(1))
        self.bind(pos=self._sync_shape, size=self._sync_shape, state=self._sync_state,
                  disabled=self._sync_state, active=self._sync_state)
        self._sync_state()

    def _sync_shape(self, *_):
        self._fill.pos = self.pos
        self._fill.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, CORNER_RADIUS)

    def _sync_state(self, *_):
        if self.disabled:
            state = BUTTON_STATES["disabled"]
        elif self.state == "down":
            state = BUTTON_STATES["pressed"]
        elif self.active:
            state = BUTTON_STATES["active"]
        else:
            state = BUTTON_STATES["normal"]
        self._fill_color.rgba = color(state["fill"])
        self._border_color.rgba = color(state["border"])
        self.color = color(state["text"])


class MarketReadout(BoxLayout):
    """Compact instrument/status readout that never substitutes simulated values."""
    def __init__(self, title="FEED", value="OFFLINE", detail="NO LIVE DATA", **kwargs):
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(76))
        kwargs.setdefault("padding", (SPACING["md"], SPACING["sm"]))
        kwargs.setdefault("spacing", dp(2))
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*color(COLORS["panel"]))
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[CORNER_RADIUS])
            Color(*color(COLORS["border"]))
            self._outline = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, CORNER_RADIUS), width=dp(1))
        self.bind(pos=self._sync_shape, size=self._sync_shape)
        self.title_label = TerminalLabel(text=title, color=color(COLORS["muted"]), font_size="10sp", bold=True, size_hint_y=None, height=dp(16))
        self.value_label = TerminalLabel(text=value, color=color(COLORS["text"]), font_size="14sp", bold=True)
        self.detail_label = TerminalLabel(text=detail, color=color(COLORS["amber"]), font_size="10sp", size_hint_y=None, height=dp(16))
        self.add_widget(self.title_label)
        self.add_widget(self.value_label)
        self.add_widget(self.detail_label)

    def _sync_shape(self, *_):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._outline.rounded_rectangle = (self.x, self.y, self.width, self.height, CORNER_RADIUS)

    def set_readout(self, title, value, detail, online=False):
        self.title_label.text = str(title)
        self.value_label.text = str(value)
        self.detail_label.text = str(detail)
        self.detail_label.color = color(COLORS["green"] if online else COLORS["amber"])
