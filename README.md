# Mirmo Zibang! Magic Orb Battle – English translation

An English translation patch for the Game Boy Advance puzzle game
*Wagamama Fairy Mirumo de Pon! Taisen Mahoudama* (わがまま☆フェアリー ミルモでポン!
対戦まほうだま, Konami, 2003).

Everything is translated: story, tutorials, items, menus and staff credits. The
lettering in the graphics (title logo, buttons, name plates, ribbons, battle
captions and so on) is redrawn to match the original art. Dialogue uses a
proportional font. Voice clips are still in Japanese.

## Playing

You need your own copy of the original Japanese ROM:

| | |
|---|---|
| Size | 8,388,608 bytes |
| SHA-1 | `dc226a1156744edc55e7f261b250b933056471da` |

Apply [`patch/mirmo-zibang-magic-orb-battle-en.bps`](patch/mirmo-zibang-magic-orb-battle-en.bps)
with any BPS patcher, or with the one included here:

    python tools/bps.py original.gba patch/mirmo-zibang-magic-orb-battle-en.bps english.gba

## Names

The title and names follow the American localization, as used by ShoPro
Entertainment on its 2004 website (mirmo-zibang.com):

| Japanese | English | | Japanese | English |
|---|---|---|---|---|
| Mirumo | Mirmo | | Kaede | Katie |
| Rirumu | Rima | | Setsu Yuuki | Dylan |
| Murumo | Mulu | | Kaoru Matsutake | Kyle |
| Yashichi | Yatch | | Azumi | Azumi |
| Sasuke | Sazo | | Peeta | Peter |
| Saria | Sara | | Bikee | Bike |

Fairies are "muglox". Characters that the website does not mention, such as
Akumi, Dark and Saori, keep their Japanese names. Speech quirks that do not
work in English (Mulu's "dechu", Hanzo's "no ra") are replaced by tone.

## Building

Python 3 and NumPy are needed.

    python tools/build.py original.gba

This writes the patched ROM and a new BPS patch to `build/`.

| Path | Contents |
|---|---|
| `script/en/` | The script, one message per line: `<id> <text>`. `\|` starts a new line, `@N` moves to pixel N; other text wraps by itself. |
| `script/pointers.txt` | Where each message is used, and in which kind of window |
| `script/font.txt` | The dialogue font |
| `gfx/labels.txt` | Lettering in sprites and tile sheets |
| `gfx/headings.txt` | Lettering in background layers |
| `gfx/logo.txt`, `gfx/strokes.txt` | The title logo and its letter shapes |
| `gfx/copyright.txt`, `gfx/credits.txt` | Copyright notice and staff credits |
| `gfx/display_font.txt`, `gfx/small_caps.txt` | Fonts for the redrawn graphics |
| `gfx/sprites.txt` | Sprites that had to be rearranged |
| `tools/` | The build scripts |

The build stops with an error if a message does not fit its window or if two
labels disagree about a tile they share.

This is an unofficial fan project. The game and its characters belong to their
respective owners; no ROM is included.
