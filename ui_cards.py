"""Reusable card widgets for structured status and agent HUDs."""
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

try:
    from .theme import COLORS, CORNER_RADIUS, SPACING, color, font_name
    from .ui_hud import TerminalLabel
except ImportError:
    from theme import COLORS, CORNER_RADIUS, SPACING, color, font_name
    from ui_hud import TerminalLabel


class PanelCard(BoxLayout):
    """Thin-bordered terminal panel with safe defaults for small phone layouts."""
    def __init__(self, **kwargs):
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("padding", SPACING["md"])
        kwargs.setdefault("spacing", SPACING["sm"])
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*color(COLORS["panel"]))
            self._background = RoundedRectangle(pos=self.pos, size=self.size, radius=[CORNER_RADIUS])
            Color(*color(COLORS["border"]))
            self._outline = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, CORNER_RADIUS), width=dp(1))
        self.bind(pos=self._sync_shape, size=self._sync_shape)

    def _sync_shape(self, *_):
        self._background.pos, self._background.size = self.pos, self.size
        self._outline.rounded_rectangle = (self.x, self.y, self.width, self.height, CORNER_RADIUS)


class AgentStatusCard(PanelCard):
    """Displays the fixed ANALYST / RISK / CHALLENGER / Discipline Guard roles."""
    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(154))
        super().__init__(**kwargs)
        title = TerminalLabel(text="THREE-AGENT REVIEW", color=color(COLORS["accent"]),
                             font_size="12sp", bold=True, size_hint_y=None, height=dp(22))
        self.add_widget(title)
        self.status_labels = {}
        for role, status in (("ANALYST", "WAIT"), ("RISK", "WAIT"), ("CHALLENGER", "WAIT")):
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(23), spacing=SPACING["sm"])
            name = TerminalLabel(text=role, color=color(COLORS["muted"]), font_size="11sp", bold=True, size_hint_x=0.45)
            state = TerminalLabel(text=status, color=color(COLORS["amber"]), font_size="11sp", bold=True)
            row.add_widget(name)
            row.add_widget(state)
            self.status_labels[role] = state
            self.add_widget(row)
        guard = TerminalLabel(text="DISCIPLINE GUARD  •  MANUAL CONFIRMATION REQUIRED",
                              color=color(COLORS["green"]), font_size="10sp", bold=True,
                              size_hint_y=None, height=dp(25))
        self.add_widget(guard)

    def set_role_status(self, role, status, safe=False):
        label = self.status_labels.get(str(role).upper())
        if label:
            label.text = str(status).upper()
            label.color = color(COLORS["green"] if safe else COLORS["amber"])


class KeyValueCard(PanelCard):
    """Small card for one explicit value/status pair."""
    def __init__(self, title="STATUS", value="WAIT / NO ACTION", detail="", **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(96))
        super().__init__(**kwargs)
        self.title_label = TerminalLabel(text=title.upper(), color=color(COLORS["muted"]),
                                         font_size="10sp", bold=True, size_hint_y=None, height=dp(18))
        self.value_label = TerminalLabel(text=value, color=color(COLORS["accent"]),
                                         font_size="14sp", bold=True)
        self.detail_label = TerminalLabel(text=detail, color=color(COLORS["muted"]),
                                          font_size="10sp", size_hint_y=None, height=dp(18))
        self.add_widget(self.title_label)
        self.add_widget(self.value_label)
        self.add_widget(self.detail_label)
