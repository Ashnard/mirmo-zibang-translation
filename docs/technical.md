# Technical notes

| Path | Contents |
|---|---|
| `script/en/`, `script/es/` | The script in each language, one message per line: `<id> <text>`. `\|` starts a new line, `@N` moves to pixel N; other text wraps by itself. |
| `script/pointers.txt` | Where each message is used, and in which kind of window |
| `script/font.txt` | The dialogue font |
| `script/font_es.txt` | Extra dialogue letters for Spanish |
| `gfx/labels.txt` | Lettering in sprites and tile sheets |
| `gfx/headings.txt` | Lettering in background layers |
| `gfx/logo.txt`, `gfx/strokes.txt` | The title logo and its letter shapes |
| `gfx/copyright.txt`, `gfx/credits.txt` | Copyright notice and staff credits |
| `gfx/*_font.txt`, `gfx/small_caps.txt` | Fonts for the redrawn graphics |
| `gfx/banners.txt` | The big words in the battle fields |
| `gfx/es/` | Spanish versions of the `gfx` files; a file that is missing here is taken from `gfx/` |
| `gfx/sprites.txt` | Sprites that had to be rearranged |
| `tools/` | The build scripts |

`tools/build.py` builds English by default and Spanish with `-l es`.

The build stops with an error if a message does not fit its window or if two
labels disagree about a tile they share.

The repository also includes a small patcher:

```sh
python tools/bps.py original.gba patch/mirmo-zibang-magic-orb-battle-en.bps english.gba
```
