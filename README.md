# Agata Cursors

Cursor themes that match the Agata desktop themes, with rounded arrows and the
**Nord** and **Gruvbox** palettes. Based on the Qogir cursors.

| Theme | Body | Outline | Accent |
|---|---|---|---|
| `Agata-Nord-Dark-cursors` | `#2E3440` | `#81A1C1` | `#81A1C1` |
| `Agata-Nord-Light-cursors` | `#ECEFF4` | `#2E3440` | `#81A1C1` |
| `Agata-Gruvbox-Dark-cursors` | `#282828` | `#EBDBB2` | `#83A598` |
| `Agata-Gruvbox-Light-cursors` | `#F9F5D7` | `#3C3836` | `#458588` |

"Dark" and "Light" refer to the color of the cursor itself. The contrasting
outline keeps every variant visible on both light and dark backgrounds.

Sizes: 18, 24, 32, 48, 64 and 72.

![Agata Nord Dark](docs/Agata-Nord-Dark.png)
![Agata Nord Light](docs/Agata-Nord-Light.png)
![Agata Gruvbox Dark](docs/Agata-Gruvbox-Dark.png)
![Agata Gruvbox Light](docs/Agata-Gruvbox-Light.png)

## Installation

Download the package of the theme you want from the
[Releases page](https://github.com/deividsonorio/Agata-cursors/releases/latest)
and extract it to `~/.icons`:

```bash
mkdir -p ~/.icons
tar -xf Agata-Nord-Dark-cursors.tar.xz -C ~/.icons
```

From a copy of this repository, build the themes first (see [Building](#building))
and run the installer:

```bash
./install.sh                                      # all four themes
./install.sh Agata-Nord-Dark Agata-Gruvbox-Dark   # only some of them
```

Then select the cursor in your desktop's theme settings. Applications that are
already open may need to be restarted.

## Building

Requires Python 3, `rsvg-convert` and `xcursorgen`. The previews also need Pillow.

```bash
python3 scripts/build.py    # themes and packages in dist/
python3 scripts/check.py    # validates the result
python3 scripts/previa.py   # images in docs/
python3 scripts/pagina.py   # previas/cursores.html: hover to try every cursor
```

- Colors: `VARIANTES` in `scripts/build.py`
- Outline thickness: `CONTORNO` in `scripts/build.py`
- Arrow rounding: `NIVEL` in `scripts/build.py` (`leve`, `medio` or `amplo`)

## Credits and license

- [Qogir icon theme](https://github.com/vinceliuice/Qogir-icon-theme), by Vince Liuice
- [capitaine-cursors](https://github.com/keeferrourke/capitaine-cursors), by Keefer Rourke, on which the Qogir cursors are based

Licensed under GPL-3.0. See `LICENSE` and `credits/`.
