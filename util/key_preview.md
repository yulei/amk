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

Keep separate output directories for stock and preview builds. Regenerate the
header after cleaning build/ or changing the font or artwork. No font or
generated bitmap is included here.

The screen shows the latest supported key for 600 ms, then resumes playback.
This can reveal sensitive input to anyone who can see the screen. Turn the
screen off before typing secrets. No history is kept. The display uses US HID
legends, not host layout or IME output. Letters are uppercase. Shift selects
alternate punctuation. Ctrl, GUI and Alt suppress printable shortcut keys.
F1 through F12 use individually fitted composite legends.

Both sides of each modifier share a symbol. Menu and Application share three
bars. Keypad Enter uses the return arrow. With Num Lock off, keypad 0 through 9
show Insert, End, Down, Page Down, Left, 5, Right, Home, Up and Page Up,
respectively. Keypad decimal shows Delete. Num Lock itself shows a padlock.

The icons are original approximations. Print Screen, Scroll Lock and Pause use
a monitor, a down arrow between bars and two vertical bars. Insert and Delete
use plus and cross. Home and End point upper-left and lower-left. Page keys
point toward a horizontal bar. Edit icons() to adjust the artwork.
