# Titan Matic — Tactical Neural Matrix

## UI and runtime scope

- Python + Kivy mobile-first UI shell for app identity `Titan Matic / Tactical Neural Matrix` and package ID `org.tdn.tacticalneuralmatrix`.
- Dark terminal design tokens are centralized in `theme.py`: background, panels, borders, colors, spacing, button states, touch target and bundled Devanagari font path.
- Reusable bordered HUD, readout, status and agent cards in `ui_hud.py` and `ui_cards.py`.
- Touch-first technical chart in `tech_screen.py` uses Kivy Canvas for candles, grid, zones, crosshair and candle focus.
- Crosshair follows touch/drag; selected candle exposes Open, High, Low, Close and time.
- Candle input is accepted only from an injected data source. No sample candle series, fake prices, simulated orders or synthetic “live” status are created.
- Timeframe buttons: `5m`, `15m`, `1h`, `1D`. Layer toggles: Candles, Structure, Liquidity and S/R; toggle callbacks request immediate refresh.
- Optional zone data supports a label, kind, detail and normalized `y_low` / `y_high` plot range. Tap or drag over a zone to highlight and read its detail.
- Default chart, market strip and assistant state show `OFFLINE`, `NO LIVE DATA`, and `WAIT / NO ACTION` until verified feed data is explicitly provided.

## Conversational / voice experience

- Short, action-oriented chat area suitable for Hindi/Hinglish prompts.
- Quick controls: Mic / Listen, Mute / Speak, Stop and Copy Last Output.
- Optional backend loading is deferred to background worker threads; UI updates are scheduled onto Kivy's main thread.
- Supported generic read-only conversation hooks in `gemini_brain.py`: `respond`, `ask`, `chat`, or `generate_response`.
- Supported generic voice hooks in `voice_engine.py`: `start_listening(callback=...)`, `start_listening(on_result=...)`, `listen()`, `speak(text)`, `say(text)`, or `speak_text(text)`. Backend interfaces vary; adapt only after checking the actual project modules.
- The generic shell does not call `command_daemon.py` or any execution/trading method. A future project-specific adapter must be reviewed before wiring any action method.

## Safety defaults

- Strict default is `WAIT / NO ACTION`.
- The three role labels remain visible: `ANALYST`, `RISK`, and `CHALLENGER`, with `DISCIPLINE GUARD` and manual-confirmation copy.
- No auto-trading. No market execution is wired in this generic implementation.
- `confirm_manual_execution(...)` presents a human confirmation dialog. Without a deliberately supplied, separately reviewed executor callback, confirming only acknowledges review and executes nothing.
- Lack of an available feed, brain, or voice module is disclosed as offline; no success is implied.

## Delivery files

- `main.py`
- `theme.py` (shared tokens required by the named UI modules)
- `ui_hud.py`
- `ui_cards.py`
- `tech_screen.py`
- `FEATURE_LIST.md`
- `assets/README.md`
- `assets/NotoSansDevanagari-Regular.ttf`
- `assets/OFL.txt`

## Android / Buildozer note

This generic output does not include or modify `buildozer.spec` or `.github/workflows/build.yml`. Before building, merge these files into the actual app root, retain the existing `org.tdn.tacticalneuralmatrix` package configuration, and verify that the existing Buildozer `source.include_exts` includes `ttf` so the font is packaged. Confirm Kivy and Python versions against the project's current Buildozer configuration. The Android ARM64 APK itself cannot be validated until these files are integrated with the real repo and its untouched build configuration.
