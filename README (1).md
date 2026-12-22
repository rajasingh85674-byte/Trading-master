# assets

Put the Hindi (Devanagari) font in this folder with exactly this name:

    NotoSansDevanagari-Regular.ttf

The app finds it through the token system in ui_hud.py (TOKENS["font_hi_file"], function hi_font()), and the LEARN tab looks
for it here first, then in the phone's own fonts. Without it the app still opens, but Hindi may look broken.

Optional pictures (the app works without them): logo.png and avatar.png.

Do not put keys, passwords or .env files here.
