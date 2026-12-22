"""Titan Matic / Tactical Neural Matrix: generic Kivy Android UI shell.

Backend contract is intentionally conservative: optional voice_engine hooks and
read-only conversational gemini_brain hooks are called only from worker threads.
No trading method is discovered or called. Add a project-specific, reviewed
adapter only after matching the real backend API and preserving manual approval.
"""
import importlib
import inspect
import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

try:
    from .theme import COLORS, SPACING, color, font_name
    from .tech_screen import TechScreen
    from .ui_cards import AgentStatusCard, KeyValueCard, PanelCard
    from .ui_hud import MarketReadout, TerminalButton, TerminalLabel
except ImportError:
    from theme import COLORS, SPACING, color, font_name
    from tech_screen import TechScreen
    from ui_cards import AgentStatusCard, KeyValueCard, PanelCard
    from ui_hud import MarketReadout, TerminalButton, TerminalLabel

APP_ID = "org.tdn.tacticalneuralmatrix"
APP_NAME = "Titan Matic / Tactical Neural Matrix"


class TitanMaticApp(App):
    title = APP_NAME

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.last_output = "WAIT / NO ACTION. No verified live feed is connected."
        self.listening = False
        self.muted = False
        self._busy = False
        self._active_workers = 0
        self.modules = {}
        self.active_tab = "AGENT"

    def build(self):
        root = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
        with root.canvas.before:
            Color(*color(COLORS["background"]))
            self._background = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=self._sync_background, size=self._sync_background)

        root.add_widget(self._build_header())
        root.add_widget(self._build_market_strip())
        root.add_widget(self._build_safety_banner())
        root.add_widget(self._build_navigation())

        self.content = BoxLayout(orientation="vertical")
        root.add_widget(self.content)
        self.views = {"AGENT": self._build_agent_view(), "TECH": self._build_tech_view(), "STATUS": self._build_status_view()}
        self._show_tab("AGENT")
        return root

    def _sync_background(self, widget, *_):
        self._background.pos = widget.pos
        self._background.size = widget.size

    def _build_header(self):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(7))
        title = TerminalLabel(text="TITAN MATIC", font_size="17sp", bold=True, color=color(COLORS["accent"]), size_hint_x=0.62)
        subtitle = TerminalLabel(text="TACTICAL NEURAL MATRIX  •  ARM64", font_size="9sp", color=color(COLORS["muted"]),
                                 halign="right", size_hint_x=0.38)
        row.add_widget(title)
        row.add_widget(subtitle)
        return row

    def _build_market_strip(self):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(78), spacing=dp(6))
        self.feed_readout = MarketReadout(title="MARKET FEED", value="OFFLINE", detail="NO LIVE DATA", size_hint_x=1)
        self.instrument_readout = MarketReadout(title="INSTRUMENT", value="NOT SET", detail="NO VERIFIED SYMBOL", size_hint_x=1)
        self.price_readout = MarketReadout(title="LAST PRICE", value="—", detail="NOT CONNECTED", size_hint_x=1)
        for item in (self.feed_readout, self.instrument_readout, self.price_readout):
            row.add_widget(item)
        return row

    def _build_safety_banner(self):
        label = TerminalLabel(text="WAIT  /  NO ACTION     •     MANUAL CONFIRMATION BEFORE EXECUTION     •     AUTO-TRADING DISABLED",
                              size_hint_y=None, height=dp(30), color=color(COLORS["amber"]), font_size="10sp", bold=True,
                              halign="center")
        return label

    def _build_navigation(self):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        self.nav_buttons = {}
        for name in ("AGENT", "TECH", "STATUS"):
            button = TerminalButton(text=name, active=name == "AGENT", font_size="12sp")
            button.bind(on_release=lambda _button, tab=name: self._show_tab(tab))
            self.nav_buttons[name] = button
            row.add_widget(button)
        return row

    def _build_agent_view(self):
        scroller = ScrollView(do_scroll_x=False, bar_width=dp(3))
        body = BoxLayout(orientation="vertical", spacing=dp(8), padding=(0, dp(3)), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        self.agent_card = AgentStatusCard()
        body.add_widget(self.agent_card)

        control_card = PanelCard(size_hint_y=None, height=dp(120), padding=dp(10), spacing=dp(7))
        control_card.add_widget(TerminalLabel(text="VOICE CONSOLE", color=color(COLORS["accent"]), font_size="11sp", bold=True,
                                              size_hint_y=None, height=dp(20)))
        controls = BoxLayout(orientation="horizontal", spacing=dp(6))
        self.mic_button = TerminalButton(text="MIC / LISTEN", font_size="10sp")
        self.mic_button.bind(on_release=self._toggle_listening)
        self.speak_button = TerminalButton(text="MUTE / SPEAK", font_size="10sp")
        self.speak_button.bind(on_release=self._toggle_mute)
        stop_button = TerminalButton(text="STOP", font_size="10sp")
        stop_button.bind(on_release=self._stop_voice)
        copy_button = TerminalButton(text="COPY LAST", font_size="10sp")
        copy_button.bind(on_release=self._copy_last)
        for button in (self.mic_button, self.speak_button, stop_button, copy_button):
            controls.add_widget(button)
        control_card.add_widget(controls)
        self.voice_status = TerminalLabel(text="VOICE: OFFLINE / BACKEND NOT CONNECTED", color=color(COLORS["amber"]),
                                          font_size="10sp", size_hint_y=None, height=dp(20))
        control_card.add_widget(self.voice_status)
        body.add_widget(control_card)

        self.chat_card = PanelCard(size_hint_y=None, height=dp(248), padding=dp(10), spacing=dp(6))
        self.chat_card.add_widget(TerminalLabel(text="CONVERSATION  •  SHORT, ACTION-ORIENTED", color=color(COLORS["muted"]),
                                                font_size="10sp", bold=True, size_hint_y=None, height=dp(18)))
        self.chat_output = TerminalLabel(text=self.last_output, color=color(COLORS["text"]), font_size="13sp", valign="top")
        self.chat_card.add_widget(self.chat_output)
        self.input = Label(text="", font_name=font_name(), font_size="13sp", color=color(COLORS["text"]),
                           size_hint_y=None, height=dp(0), opacity=0)
        # Text input is created lazily to keep this module's UI controls simple and touch-friendly.
        from kivy.uix.textinput import TextInput
        self.input = TextInput(hint_text="Ask in Hindi / Hinglish…", multiline=False, size_hint_y=None, height=dp(50),
                               font_name=font_name(), font_size="13sp", foreground_color=color(COLORS["text"]),
                               hint_text_color=color(COLORS["muted"]), background_normal="", background_active="",
                               background_color=color(COLORS["panel_alt"]), cursor_color=color(COLORS["accent"]),
                               padding=(dp(12), dp(12)))
        self.chat_card.add_widget(self.input)
        send = TerminalButton(text="SEND TO AGENT  •  NO EXECUTION", active=True, font_size="11sp")
        send.bind(on_release=self._send_message)
        self.chat_card.add_widget(send)
        body.add_widget(self.chat_card)
        scroller.add_widget(body)
        return scroller

    def _build_tech_view(self):
        self.tech_screen = TechScreen(size_hint_y=1, on_data_request=self._on_chart_request)
        return self.tech_screen

    def _build_status_view(self):
        scroller = ScrollView(do_scroll_x=False, bar_width=dp(3))
        body = BoxLayout(orientation="vertical", spacing=dp(8), padding=(0, dp(4)), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        body.add_widget(AgentStatusCard())
        body.add_widget(KeyValueCard(title="DEFAULT DECISION", value="WAIT / NO ACTION", detail="No verified data; no execution."))
        body.add_widget(KeyValueCard(title="LIVE DATA", value="OFFLINE", detail="No market feed connected."))
        body.add_widget(KeyValueCard(title="EXECUTION POLICY", value="MANUAL CONFIRMATION", detail="This generic shell never auto-trades."))
        body.add_widget(KeyValueCard(title="COMMAND DAEMON", value="SAFE / NOT INVOKED", detail="No daemon action API is guessed or called."))
        note = TerminalLabel(text="Optional backend modules are not assumed present. This build calls only read-only conversational hooks. Add a reviewed project-specific adapter before enabling any execution path.",
                             color=color(COLORS["muted"]), font_size="11sp", size_hint_y=None, height=dp(90), valign="top")
        body.add_widget(note)
        scroller.add_widget(body)
        return scroller

    def _show_tab(self, name):
        self.active_tab = name
        for key, button in self.nav_buttons.items():
            button.active = key == name
        self.content.clear_widgets()
        self.content.add_widget(self.views[name])

    def _set_output(self, text):
        safe_text = str(text).strip() or "No response received. WAIT / NO ACTION."
        self.last_output = safe_text[:3000]
        if hasattr(self, "chat_output"):
            self.chat_output.text = self.last_output

    def _worker(self, task, success, failure=None):
        self._active_workers += 1
        Clock.schedule_once(lambda _dt: self._set_working_state(True), 0)

        def run():
            try:
                result = task()
                def complete_success(_dt):
                    self._active_workers = max(0, self._active_workers - 1)
                    self._set_working_state(self._active_workers > 0)
                    success(result)
                Clock.schedule_once(complete_success, 0)
            except Exception as exc:  # Backend errors stay visible; no fabricated success status.
                message = str(exc) or exc.__class__.__name__
                def report_error(_dt):
                    self._active_workers = max(0, self._active_workers - 1)
                    self._set_working_state(self._active_workers > 0)
                    if failure:
                        failure(message)
                    else:
                        self._set_output("Offline/error: {}. WAIT / NO ACTION.".format(message))
                Clock.schedule_once(report_error, 0)
        threading.Thread(target=run, name="titan-io", daemon=True).start()

    def _set_working_state(self, busy):
        self._busy = bool(busy)
        if hasattr(self, "voice_status") and self._busy:
            self.voice_status.text = "WORKING…  •  UI THREAD FREE"
            self.voice_status.color = color(COLORS["blue"])
        elif hasattr(self, "voice_status"):
            self.voice_status.text = "VOICE: LISTENING" if self.listening else "VOICE: OFFLINE / BACKEND NOT CONNECTED"
            self.voice_status.color = color(COLORS["green"] if self.listening else COLORS["amber"])

    def _optional_module(self, module_name):
        if module_name not in self.modules:
            try:
                self.modules[module_name] = importlib.import_module(module_name)
            except Exception:
                self.modules[module_name] = None
        return self.modules[module_name]

    @staticmethod
    def _call_text_hook(module, names, text):
        """Call only explicitly-listed conversational hooks using a text argument."""
        if module is None:
            raise RuntimeError("optional backend module is unavailable")
        for name in names:
            hook = getattr(module, name, None)
            if callable(hook):
                signature = inspect.signature(hook)
                positional = [p for p in signature.parameters.values()
                              if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
                              and p.default is p.empty]
                if positional or any(p.kind == p.VAR_POSITIONAL for p in signature.parameters.values()):
                    return hook(text)
                return hook()
        raise RuntimeError("no supported read-only hook found")

    def _send_message(self, *_):
        message = self.input.text.strip()
        if not message:
            return
        self.input.text = ""
        self._set_output("Aapka message mila. Short response ke liye check kar raha hoon…")

        def ask_brain():
            brain = self._optional_module("gemini_brain")
            return self._call_text_hook(brain, ("respond", "ask", "chat", "generate_response"), message)

        def show(result):
            text = result if isinstance(result, str) else str(result)
            self._set_output(text)
            self._speak_last_output()

        self._worker(ask_brain, show, lambda error: self._set_output(
            "Agent offline: gemini_brain read-only hook unavailable ({}). WAIT / NO ACTION.".format(error)))

    def _toggle_listening(self, *_):
        if self.listening:
            self._stop_voice()
            return

        def begin_listening():
            engine = self._optional_module("voice_engine")
            if engine is None:
                raise RuntimeError("voice_engine module unavailable")
            callback_received = threading.Event()
            callback_result = {"text": ""}

            def on_text(*args, **kwargs):
                callback_result["text"] = str(kwargs.get("text") or (args[0] if args else ""))
                callback_received.set()

            hook = getattr(engine, "start_listening", None)
            if callable(hook):
                signature = inspect.signature(hook)
                if "callback" in signature.parameters:
                    result = hook(callback=on_text)
                elif "on_result" in signature.parameters:
                    result = hook(on_result=on_text)
                else:
                    result = hook()
                return ("started", result, callback_received, callback_result)
            hook = getattr(engine, "listen", None)
            if callable(hook):
                result = hook()
                return ("result", result, callback_received, callback_result)
            raise RuntimeError("expected start_listening(callback/on_result) or listen()")

        def listening_ready(result):
            mode, value, event, holder = result
            self.listening = True
            self.mic_button.active = True
            self.mic_button.text = "LISTENING  •  TAP TO STOP"
            self.voice_status.text = "VOICE: LISTENING"
            self.voice_status.color = color(COLORS["green"])
            if mode == "result" and value:
                self.input.text = str(value)
            # Callback APIs may deliver later; poll without blocking the Kivy thread.
            if mode == "started":
                def check_result(_dt):
                    if event.is_set() and holder["text"]:
                        self.input.text = holder["text"][:1000]
                        self._set_output("Voice text ready. Review it, then tap SEND; nothing is executed automatically.")
                        return False
                    return self.listening
                Clock.schedule_interval(check_result, 0.25)

        def failed(error):
            self.listening = False
            self.mic_button.active = False
            self._set_output("Voice offline: {}. You can type instead. WAIT / NO ACTION.".format(error))
            self.voice_status.text = "VOICE: OFFLINE"
            self.voice_status.color = color(COLORS["amber"])

        self._worker(begin_listening, listening_ready, failed)

    def _toggle_mute(self, *_):
        self.muted = not self.muted
        self.speak_button.text = "UNMUTE / SPEAK" if self.muted else "MUTE / SPEAK"
        self.speak_button.active = self.muted
        if not self.muted:
            self._speak_last_output()

    def _speak_last_output(self):
        if self.muted or not self.last_output:
            return
        def speak_task():
            engine = self._optional_module("voice_engine")
            if engine is None:
                raise RuntimeError("voice_engine module unavailable")
            return self._call_text_hook(engine, ("speak", "say", "speak_text"), self.last_output)
        self._worker(speak_task, lambda _result: None,
                     lambda error: self._set_voice_note("VOICE OUTPUT OFFLINE: {}".format(error)))

    def _set_voice_note(self, text):
        self.voice_status.text = str(text)[:120]
        self.voice_status.color = color(COLORS["amber"])

    def _stop_voice(self, *_):
        self.listening = False
        if hasattr(self, "mic_button"):
            self.mic_button.active = False
            self.mic_button.text = "MIC / LISTEN"
        def stop_task():
            engine = self._optional_module("voice_engine")
            if engine is None:
                return "voice backend unavailable"
            for name in ("stop_listening", "stop"):
                hook = getattr(engine, name, None)
                if callable(hook):
                    return hook()
            return "no safe stop hook"
        self._worker(stop_task, lambda _result: self._set_working_state(False),
                     lambda _error: self._set_working_state(False))

    def _copy_last(self, *_):
        Clipboard.copy(self.last_output)
        self.voice_status.text = "LAST OUTPUT COPIED"
        self.voice_status.color = color(COLORS["accent"])

    def _on_chart_request(self, timeframe, layers):
        # Deliberately no generated or placeholder price series. A feed adapter can call
        # tech_screen.update_market_data(real_candles, verified_zones) after verification.
        return None

    def confirm_manual_execution(self, action_summary, executor=None):
        """Explicit human-confirmation gate for a future, separately reviewed adapter.

        This generic build has no executor. Even after confirmation, it will not run an
        action unless a project maintainer deliberately supplies a reviewed callable.
        """
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(14))
        content.add_widget(TerminalLabel(text="MANUAL CONFIRMATION REQUIRED", color=color(COLORS["amber"]),
                                         font_size="13sp", bold=True))
        content.add_widget(TerminalLabel(text="Review only — no action will run automatically.\n\n{}".format(action_summary),
                                         color=color(COLORS["text"]), font_size="12sp"))
        buttons = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        popup = Popup(title="DISCIPLINE GUARD", content=content, size_hint=(0.92, None), height=dp(250),
                      auto_dismiss=False, separator_color=color(COLORS["border"]))
        cancel = TerminalButton(text="CANCEL")
        confirm = TerminalButton(text="CONFIRM", active=True)
        buttons.add_widget(cancel)
        buttons.add_widget(confirm)
        content.add_widget(buttons)
        cancel.bind(on_release=lambda *_: popup.dismiss())
        def on_confirm(*_):
            popup.dismiss()
            if callable(executor):
                # Caller owns validation and must pass a reviewed executor explicitly.
                self._worker(lambda: executor(action_summary),
                             lambda result: self._set_output("Confirmed action result: {}".format(result)))
            else:
                self._set_output("Confirmed review only. No executor is connected; nothing was executed.")
        confirm.bind(on_release=on_confirm)
        popup.open()


if __name__ == "__main__":
    TitanMaticApp().run()
