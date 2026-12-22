# Assets

## Noto Sans Devanagari Regular

- File: `NotoSansDevanagari-Regular.ttf`
- Used by `theme.py` through the single token `DEVANAGARI_FONT`.
- License: SIL Open Font License, version 1.1; see [`OFL.txt`](OFL.txt).
- The font file is included so Hindi/Devanagari UI text can render consistently. Keep the license alongside the font when redistributing it.

For Android packaging, the existing `buildozer.spec` needs to include the `ttf` extension in its source inclusion list. This generic delivery does not edit that protected file; verify its current setting before building the APK.
