"""Touch-first technical chart screen. Market data must be injected by a real feed."""
from math import isfinite

from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

try:
    from .theme import COLORS, SPACING, color, font_name
    from .ui_cards import PanelCard
    from .ui_hud import TerminalButton, TerminalLabel
except ImportError:
    from theme import COLORS, SPACING, color, font_name
    from ui_cards import PanelCard
    from ui_hud import TerminalButton, TerminalLabel


class CandleCanvas(Widget):
    """Canvas-drawn candles with drag crosshair; defaults to OFFLINE / NO LIVE DATA."""
    def __init__(self, candles=None, zones=None, on_selection=None, **kwargs):
        super().__init__(**kwargs)
        self.candles = []
        self.zones = []
        self.layers = {"Candles", "Structure", "Liquidity", "S/R"}
        self.selected_index = None
        self.selected_zone = None
        self.on_selection = on_selection
        self._plot = (0, 0, 0, 0)
        self.empty_label = Label(text="OFFLINE  /  NO LIVE DATA\nConnect a verified market feed to display candles",
                                 font_name=font_name(), font_size="13sp", color=color(COLORS["muted"]),
                                 halign="center", valign="middle")
        self.add_widget(self.empty_label)
        self.bind(pos=self.redraw, size=self.redraw)
        self.set_market_data(candles or [], zones or [])

    @staticmethod
    def _valid_candle(item):
        try:
            vals = [float(item[k]) for k in ("open", "high", "low", "close")]
            return all(isfinite(v) for v in vals) and vals[1] >= max(vals[0], vals[3]) and vals[2] <= min(vals[0], vals[3])
        except (KeyError, TypeError, ValueError):
            return False

    def set_market_data(self, candles=None, zones=None):
        self.candles = [dict(c) for c in (candles or []) if isinstance(c, dict) and self._valid_candle(c)][-80:]
        self.zones = [dict(z) for z in (zones or []) if isinstance(z, dict)]
        self.selected_index = min(self.selected_index, len(self.candles) - 1) if self.candles and self.selected_index is not None else None
        if not self.candles:
            self.selected_zone = None
        self.redraw()
        self._notify_selection()

    def set_selected_zone(self, zone):
        self.selected_zone = zone
        self.redraw()
        self._notify_selection()

    def set_layers(self, layers):
        self.layers = set(layers)
        if "Candles" not in self.layers:
            self.selected_index = None
        if self.selected_zone is not None and self.selected_zone < len(self.zones):
            if not self._zone_layer_enabled(self.zones[self.selected_zone]):
                self.selected_zone = None
        self.redraw()
        self._notify_selection()

    def _zone_layer_enabled(self, zone):
        kind = str(zone.get("kind", "")).lower()
        if "liquid" in kind:
            return "Liquidity" in self.layers
        if "structure" in kind or "break" in kind or "swing" in kind:
            return "Structure" in self.layers
        return "S/R" in self.layers

    def _notify_selection(self):
        if callable(self.on_selection):
            candle = self.candles[self.selected_index] if self.selected_index is not None and self.candles else None
            self.on_selection(candle, self.selected_zone)

    def _sync_empty(self):
        self.empty_label.pos = self.pos
        self.empty_label.size = self.size
        self.empty_label.text_size = (max(0, self.width - dp(28)), max(0, self.height - dp(20)))
        candles_visible = bool(self.candles and "Candles" in self.layers)
        self.empty_label.opacity = 0 if candles_visible else 1
        self.empty_label.text = ("CANDLES LAYER HIDDEN\nEnable Candles to show verified feed data"
                                 if self.candles else
                                 "OFFLINE  /  NO LIVE DATA\nConnect a verified market feed to display candles")

    def redraw(self, *_):
        self._sync_empty()
        self.canvas.clear()
        with self.canvas:
            Color(*color(COLORS["panel"]))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            Color(*color(COLORS["border"]))
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(8)), width=dp(1))
            left, right, bottom, top = self.x + dp(34), self.right - dp(12), self.y + dp(18), self.top - dp(22)
            self._plot = (left, bottom, max(0, right - left), max(0, top - bottom))
            px, py, pw, ph = self._plot
            Color(*color(COLORS["border"], 0.55))
            for fraction in (0.25, 0.5, 0.75):
                gy = bottom + ph * fraction
                Line(points=[left, gy, right, gy], width=dp(0.6))
            if pw <= 0 or ph <= 0:
                return
            if not self.candles or "Candles" not in self.layers:
                for index, zone in enumerate(self.zones):
                    if not self._zone_layer_enabled(zone):
                        continue
                    try:
                        zlo = min(1.0, max(0.0, float(zone.get("y_low", 0.35))))
                        zhi = min(1.0, max(0.0, float(zone.get("y_high", 0.45))))
                    except (TypeError, ValueError):
                        continue
                    if zhi < zlo:
                        zlo, zhi = zhi, zlo
                    active = index == self.selected_zone
                    tint = COLORS["amber"] if "resistance" in str(zone.get("kind", "")).lower() else COLORS["blue"]
                    Color(*color(tint, 0.22 if active else 0.08))
                    Rectangle(pos=(left, bottom + ph * zlo), size=(pw, max(dp(3), ph * (zhi - zlo))))
                    Color(*color(tint, 0.9 if active else 0.42))
                    Line(points=[left, bottom + ph * zhi, right, bottom + ph * zhi], width=dp(1.4 if active else 0.8))
                return
            lows = [float(c["low"]) for c in self.candles]
            highs = [float(c["high"]) for c in self.candles]
            lo, hi = min(lows), max(highs)
            span = max(hi - lo, abs(hi) * 0.001, 1e-8)

            def ymap(value):
                return bottom + ((float(value) - lo) / span) * ph

            # Zones use optional normalized y_low/y_high in [0, 1], bottom-to-top.
            for index, zone in enumerate(self.zones):
                if not self._zone_layer_enabled(zone):
                    continue
                try:
                    zlo = min(1.0, max(0.0, float(zone.get("y_low", 0.35))))
                    zhi = min(1.0, max(0.0, float(zone.get("y_high", 0.45))))
                    if zhi < zlo:
                        zlo, zhi = zhi, zlo
                except (TypeError, ValueError):
                    continue
                active = index == self.selected_zone
                tint = COLORS["amber"] if "resistance" in str(zone.get("kind", "")).lower() else COLORS["blue"]
                Color(*color(tint, 0.22 if active else 0.08))
                Rectangle(pos=(left, bottom + ph * zlo), size=(pw, max(dp(3), ph * (zhi - zlo))))
                Color(*color(tint, 0.9 if active else 0.42))
                Line(points=[left, bottom + ph * zhi, right, bottom + ph * zhi], width=dp(1.4 if active else 0.8))

            count = len(self.candles)
            slot = pw / max(1, count)
            body_width = max(dp(2), min(dp(12), slot * 0.58))
            for index, candle in enumerate(self.candles):
                cx = left + slot * (index + 0.5)
                op, cl = float(candle["open"]), float(candle["close"])
                selected = self.selected_index == index
                alpha = (1.0 if selected else 0.25) if self.selected_index is not None else 0.82
                tint = COLORS["green"] if cl >= op else COLORS["red"]
                Color(*color(tint, alpha))
                Line(points=[cx, ymap(candle["low"]), cx, ymap(candle["high"])], width=dp(1.2 if selected else 0.8))
                body_bottom = ymap(min(op, cl))
                body_height = max(dp(2), abs(ymap(cl) - ymap(op)))
                Rectangle(pos=(cx - body_width / 2, body_bottom), size=(body_width, body_height))

            if self.selected_index is not None:
                cx = left + slot * (self.selected_index + 0.5)
                Color(*color(COLORS["accent"], 0.88))
                Line(points=[cx, bottom, cx, top], width=dp(1), dash_length=dp(3), dash_offset=dp(2))

    def _zone_at(self, normalized_y):
        for index, zone in enumerate(self.zones):
            if not self._zone_layer_enabled(zone):
                continue
            try:
                low = float(zone.get("y_low", 0.35))
                high = float(zone.get("y_high", 0.45))
                if min(low, high) <= normalized_y <= max(low, high):
                    return index
            except (TypeError, ValueError):
                pass
        return None

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        if not self.candles and not self.zones:
            return True
        touch.grab(self)
        self._select_at(touch.x, touch.y)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            self._select_at(touch.x, touch.y)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self._select_at(touch.x, touch.y)
            return True
        return super().on_touch_up(touch)

    def _select_at(self, x, y):
        left, bottom, width, height = self._plot
        if width <= 0 or height <= 0:
            return
        if not self.candles:
            self.selected_zone = self._zone_at((y - bottom) / height)
            self.redraw()
            self._notify_selection()
            return
        if "Candles" in self.layers:
            ratio = min(0.999999, max(0.0, (x - left) / width))
            self.selected_index = min(len(self.candles) - 1, int(ratio * len(self.candles)))
        else:
            self.selected_index = None
        zone = self._zone_at((y - bottom) / height)
        if zone is not None:
            self.selected_zone = zone
        self.redraw()
        self._notify_selection()


class TechScreen(BoxLayout):
    """Compact chart controls and compact OHLC / structure detail readouts."""
    TIMEFRAMES = ("5m", "15m", "1h", "1D")
    LAYERS = ("Candles", "Structure", "Liquidity", "S/R")

    def __init__(self, candles=None, zones=None, on_data_request=None, **kwargs):
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("spacing", SPACING["sm"])
        kwargs.setdefault("padding", SPACING["sm"])
        super().__init__(**kwargs)
        self.on_data_request = on_data_request
        self.timeframe = "15m"
        self.enabled_layers = {"Candles", "Structure", "Liquidity", "S/R"}
        self.add_widget(TerminalLabel(text="TECHNICAL MATRIX", color=color(COLORS["accent"]), font_size="13sp", bold=True,
                                      size_hint_y=None, height=dp(28)))
        self.timeframe_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        self.timeframe_buttons = {}
        for tf in self.TIMEFRAMES:
            button = TerminalButton(text=tf, active=tf == self.timeframe, font_size="12sp")
            button.bind(on_release=lambda _button, value=tf: self.select_timeframe(value))
            self.timeframe_buttons[tf] = button
            self.timeframe_row.add_widget(button)
        self.add_widget(self.timeframe_row)
        self.chart = CandleCanvas(candles=candles, zones=zones, on_selection=self._selection_changed,
                                  size_hint_y=0.50)
        self.add_widget(self.chart)
        self.ohlc_panel = PanelCard(size_hint_y=None, height=dp(86), padding=dp(10), spacing=dp(3))
        self.ohlc_label = TerminalLabel(text="OHLC  •  OFFLINE / NO LIVE DATA", font_size="11sp", bold=True,
                                       color=color(COLORS["muted"]))
        self.time_label = TerminalLabel(text="Time: —    Open: —    High: —    Low: —    Close: —",
                                        font_size="10sp", color=color(COLORS["muted"]))
        self.ohlc_panel.add_widget(self.ohlc_label)
        self.ohlc_panel.add_widget(self.time_label)
        self.add_widget(self.ohlc_panel)
        self.layer_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(5))
        self.layer_buttons = {}
        for layer in self.LAYERS:
            button = TerminalButton(text=layer, active=True, font_size="10sp")
            button.bind(on_release=lambda _button, value=layer: self.toggle_layer(value))
            self.layer_buttons[layer] = button
            self.layer_row.add_widget(button)
        self.add_widget(self.layer_row)
        self.zone_panel = PanelCard(size_hint_y=None, height=dp(90), padding=dp(10), spacing=dp(4))
        self.zone_title = TerminalLabel(text="STRUCTURE / LIQUIDITY", color=color(COLORS["accent"]),
                                        font_size="10sp", bold=True, size_hint_y=None, height=dp(18))
        self.zone_detail = TerminalLabel(text="Tap a plotted zone for details. No zones supplied.",
                                         color=color(COLORS["muted"]), font_size="11sp")
        self.zone_panel.add_widget(self.zone_title)
        self.zone_panel.add_widget(self.zone_detail)
        self.add_widget(self.zone_panel)

    def select_timeframe(self, timeframe):
        if timeframe not in self.TIMEFRAMES:
            return
        self.timeframe = timeframe
        for key, button in self.timeframe_buttons.items():
            button.active = key == timeframe
        if callable(self.on_data_request):
            self.on_data_request(timeframe, set(self.enabled_layers))
        self.chart.redraw()

    def toggle_layer(self, layer):
        if layer in self.enabled_layers:
            self.enabled_layers.remove(layer)
            active = False
        else:
            self.enabled_layers.add(layer)
            active = True
        self.layer_buttons[layer].active = active
        self.chart.set_layers(self.enabled_layers)
        if callable(self.on_data_request):
            self.on_data_request(self.timeframe, set(self.enabled_layers))
        self.chart.redraw()

    def update_market_data(self, candles=None, zones=None):
        self.chart.set_market_data(candles, zones)
        self.zone_detail.text = "Tap a plotted zone for details. No zones supplied." if not zones else "Tap a plotted zone for details."

    def _selection_changed(self, candle, zone_index):
        if candle:
            self.ohlc_label.text = "OHLC  •  VERIFIED FEED DATA"
            self.ohlc_label.color = color(COLORS["accent"])
            self.time_label.text = "Time: {time}    Open: {open}    High: {high}    Low: {low}    Close: {close}".format(
                time=candle.get("time", "—"), open=candle.get("open", "—"), high=candle.get("high", "—"),
                low=candle.get("low", "—"), close=candle.get("close", "—"))
        else:
            self.ohlc_label.text = "OHLC  •  OFFLINE / NO LIVE DATA"
            self.ohlc_label.color = color(COLORS["muted"])
            self.time_label.text = "Time: —    Open: —    High: —    Low: —    Close: —"
        if zone_index is None or zone_index >= len(self.chart.zones):
            if not self.chart.zones:
                self.zone_detail.text = "Tap a plotted zone for details. No zones supplied."
            return
        zone = self.chart.zones[zone_index]
        self.zone_title.text = "{}  •  {}".format(str(zone.get("kind", "ZONE")).upper(), str(zone.get("name", "Selected")))
        self.zone_detail.text = str(zone.get("detail", "No extra zone detail supplied."))
