# Button SFX

Place sound effect files here to enable UI button sounds (hover and click).

Expected filename (optional):

- `button_hover.wav` — short subtle hover/rollover sound (used for both hover and click)

Supported formats: WAV, OGG, or any format `pygame.mixer` supports.

How to add:
- Copy your WAV files into `assets/sfx/` with the filenames above.

Example tools:
- You can export short sounds from Audacity or use small free SFX from freesound.org.
- Keep samples short (<= 200 ms) and at low volume to avoid being intrusive.

If no files are present the game will continue silently without sound effects.
