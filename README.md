# Mirmo Zibang! Magic Orb Battle - English translation (Game Boy Advance)

**English** | [Español](README.es.md)

An unofficial English fan translation of *Wagamama Fairy Mirumo de Pon! Taisen Mahoudama*
(わがまま☆フェアリー ミルモでポン! 対戦まほうだま, Konami, 2003).
The story, tutorials, items, menus, staff credits and text drawn as graphics are in English, including the title logo.

**Version 1.0-rc2** (release candidate) - [download the patch](https://github.com/Ashnard/mirmo-zibang-translation/releases)

A Latin American Spanish patch is also available: [read about it in Spanish](README.es.md).

## Screenshots

| ![Title screen: Mirmo Zibang! Magic Orb Battle](screenshots/title.png) | ![Mode Select menu](screenshots/mode.png) | ![Character Select](screenshots/character.png) |
|---|---|---|
| ![Mirmo meets Gabin in the Golden Meadow](screenshots/meadow.png) | ![Katie: Azumi! What are you doing to Dylan!?](screenshots/azumi.png) | ![Warumo Gang: How can we beat that rotten Mirmo...?](screenshots/gang.png) |
| ![Yatch, Sazo and Hanzo in the Skysea](screenshots/skysea.png) | ![Round 1: Mirmo vs. Katie](screenshots/versus.png) | ![Magic Orb battle](screenshots/battle.png) |
| ![LOSE and WIN banners after a battle](screenshots/result.png) | ![Tutorial: Uh-oh! What a mess!](screenshots/tutorial.png) | ![Options menu](screenshots/options.png) |

## How to patch

You need your own copy of the Japanese ROM. No ROM is included here.

1. Download `mirmo_zibang_en_v1.0-rc2.bps` from the [releases page](https://github.com/Ashnard/mirmo-zibang-translation/releases).
2. Open a BPS patcher: [RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/) runs in your browser,
   or use [Floating IPS (Flips)](https://github.com/Alcaro/Flips) on your computer.
3. Choose your Japanese ROM as the original file and the `.bps` file as the patch.
4. Apply the patch and save the result as a new `.gba` file.
5. Open the new file in a Game Boy Advance emulator.

If the patcher reports a wrong checksum, your ROM is not the clean Japanese version. Compare it with these values:

| | Japanese original | Patched v1.0-rc2 |
|---|---|---|
| Size | 8,388,608 bytes | 8,388,608 bytes |
| CRC32 | `F5DA0DCC` | `5076B609` |
| SHA-1 | `dc226a1156744edc55e7f261b250b933056471da` | `e97b118cdbd46e79999265098d9e843f7e185a46` |

Start a fresh game or use a normal in-game save. Do not use emulator savestates made with the Japanese version.
When you update, patch the original Japanese ROM again, not an already patched one.

## Translation notes

The title and names follow the American localization of the series, as used on ShoPro Entertainment's 2004 website:

| Japanese | English | | Japanese | English |
|---|---|---|---|---|
| Mirumo | Mirmo | | Kaede | Katie |
| Rirumu | Rima | | Setsu Yuuki | Dylan |
| Murumo | Mulu | | Kaoru Matsutake | Kyle |
| Yashichi | Yatch | | Azumi | Azumi |
| Sasuke | Sazo | | Peeta | Peter |
| Saria | Sara | | Bikee | Bike |

- Fairies are called "muglox".
- Characters the website does not mention, such as Akumi, Dark and Saori, keep their Japanese names.
- Speech quirks that do not work in English (Mulu's "dechu", Hanzo's "no ra") are replaced by tone.
- Voice clips are still in Japanese.

## Known limits

- Story mode has been tested with no issues found. Not every other mode and unlockable has been played through.
- Not tested on real hardware.
- Link play needs two consoles and has not been tested.

If you find a mistake or a glitch, please open an issue with a screenshot.

## Building from source

You need Python 3 with `numpy`. Put your own Japanese ROM in this folder as `mirmo.gba`, then run:

```sh
python tools/build.py mirmo.gba    # writes the patched ROM and the patch to build/
python tools/build.py mirmo.gba -l es    # the same in Spanish
```

The English text is in `script/en/` and the Spanish text in `script/es/`. See the [technical notes](docs/technical.md) for the other files.

## Credits

- **Original game:** Konami and Konami Computer Entertainment Studios
- **Original series:** Hiromu Shinozuka
- **English translation patch:** [Ashnard](https://github.com/Ashnard)

This is an unofficial fan project, not affiliated with or endorsed by Konami or the other rights holders.
Please do not share patched ROMs.

### License

The tools and the translations are under the [MIT License](LICENSE).
The game, its characters and its original artwork belong to their respective owners and are not covered by it.

### AI disclaimer

<sub>The translation, code and graphics text in this patch were made with extensive help from AI (Anthropic's Claude), and it has not been reviewed by a professional translator. Mistakes are possible, and corrections are welcome.</sub>
