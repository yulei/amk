# Optional key preview for Navi and 8XV3

The stock build is unchanged. To enable previews, install Pillow (10 or newer),
supply your own Furore Regular font and run from the repository root with the
normal AMK build dependencies installed. Generate only the size you need.

```sh
python util/key_preview.py /path/to/Furore.otf 128 build/preview_128.h
make navi KEY_PREVIEW=yes OUTPUT_DIR=build/navi-on

python util/key_preview.py /path/to/Furore.otf 60 build/preview_60.h
make 8xv3 KEY_PREVIEW=yes OUTPUT_DIR=build/8xv3-on
```

Navi defaults to the nine-LED V2 PCB. For the original three-LED board,
use `make navi NAVI_REV=1 KEY_PREVIEW=yes OUTPUT_DIR=build/navi-v1-on`.
This selects the original LCD orientation and LED outputs 36 through 28.
The revision option also works without previews. Use a separate output
directory for each hardware revision.

Keep separate output directories for stock and preview builds. Regenerate the
header after cleaning build/ or changing the font or artwork. No font or
generated bitmap is included here.

Assign F17 in Vial to cycle through wallpaper with key previews (default),
black background with key previews, and wallpaper alone. The firmware
consumes both edges of F17 and saves the mode in QMK's user EEPROM word.
F16 controls panel power independently. The default layout stays unchanged.

The screen shows the latest supported key for 500 ms, then resumes playback.
This can reveal sensitive input to anyone who can see the screen. Turn the
screen off before typing secrets. No history is kept. The display uses US HID
legends, not host layout or IME output. Letters are uppercase. Space shows an open-top bar. Shift selects
alternate punctuation. Ctrl, GUI and Alt suppress printable shortcut keys.
F1 through F12 use one fixed cap height per panel and variable widths.

Layer-Tap and Mod-Tap use QMK's tap decision. A layer hold is silent.
A held Mod-Tap or a One Shot Mod shows the modifier icon for single
modifiers only. Grave Escape follows QMK's override settings and the
same shortcut filter as ordinary printable keys.

Both sides of each modifier share a symbol. Menu and Application share three
bars. Keypad Enter uses a tall return arrow. With Num Lock off, keypad 0 through 9
show Insert, End, Down, Page Down, Left, 5, Right, Home, Up and Page Up,
respectively. Keypad decimal shows Delete. Num Lock and Caps Lock use the inverted hollow Shift arrow.

The icons are rasterized directly on each panel's pixel grid. Print Screen,
Scroll Lock and Pause use a printer, boxed down arrow and circled waveform.
Insert uses a downward chevron and Delete a right-facing tag with a cross.
Home and End point upper-left and lower-right. Both page-key bars match the arrowhead width.
Keypad arithmetic uses division and multiplication signs instead of slash
and asterisk. The four operators share a compact footprint. Navigation arrows use
solid triangular heads. Edit icons(size) to adjust the artwork.
