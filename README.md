# HD-Diversity

An unofficial add-on mod for [Freelancer: HD Edition](https://www.moddb.com/mods/freelancer-hd-edition) 0.8, single player. It makes ships feel different from each other again:

- each of the 31 player ships comes with its own engine and powerplant, and you can buy, sell and swap them at the equipment dealer
- every engine has its own combat speed, cruise speed and cruise charge time
- upgrades from Mk I to Mk V, plus special models (Courier, Interceptor, Capacitor, Rapid Cycle)
- energy modules in a slot of their own, and armor upgrades
- three scanners and two tractor beams to buy in place of the standard ones
- NPCs fly with different engines, depending on ship, level and faction

This repository holds the source: the script that generates the mod, the installer, the plugin and the tests. To play, you only need the download.

## Download and install

Get `HD-Diversity-1.2.1.zip` from the [releases](https://github.com/zajinx/hd-diversity/releases) or from [ModDB](https://www.moddb.com/mods/hd-diversity). It is the same file.

1. Close the game.
2. Extract the whole ZIP to any folder. Do not run it from inside the ZIP.
3. Double-click `Install.bat`.
4. Check the game and save folders it shows, then type `y` to confirm.

If you have 1.2 installed, only one file changed: copy `files\EXE\HDDiversity.dll` from the ZIP into the `EXE` folder of the game. You keep everything you bought.

If you have 1.0 or 1.1 installed, run the `Uninstall.bat` of that version first. Items bought from the mod disappear from your saves when you uninstall.

You need Freelancer (2003) with HD Edition 0.8 installed, and Windows with Windows PowerShell 5.1 (included in Windows 10 and 11). The `README.txt` in the ZIP has the tables of ships, engines and prices, and says what was tested in play and what was not.

## Made with AI

This mod was made with AI (Anthropic's Claude). The scripts, the installer, the item values and descriptions, and the texts were written by AI, following the ideas and decisions of ZaJinx, who also play-tested the mod. It contains no AI-generated models, textures, sounds or voices.

## Building

The comments in the scripts and the messages they print are in Romanian.

You need Python (1.2.1 was built with 3.14) and a clean copy of Freelancer: HD Edition 0.8, without this mod. The game files are read from that copy and are not in this repository.

```powershell
$env:HDD_GAME = "D:\path\to\clean\Freelancer HD Edition"
python -X utf8 src/build.py
```

The package ends up in `dist/HD-Diversity`. `python -X utf8 src/test/pack.py` makes the ZIP.

Visual Studio Build Tools and the Windows SDK are needed only if you change an item name or description, or `HDDiversity.c`. Otherwise the build uses the DLLs in `src/prebuilt`.

| Path | What it is |
|---|---|
| `src/build.py` | generates the whole mod: values, shops, NPC engines, texts, package |
| `src/ini.py`, `src/save.py` | small helpers for ini files and saves |
| `src/hdd/HDDiversity.c` | the plugin made for this mod |
| `src/pkg/` | the installer, the uninstaller and the template of `README.txt` |
| `src/prebuilt/` | compiled `HDDiversity.dll` and `HDDResources.dll` (item names and descriptions) |
| `src/ec/`, `src/mcx/` | EngClass and MultiCruise, unmodified |
| `src/test/` | checks of the build, the installer, the plugin and the running game |

Tests that need no running game (they use `HDD_GAME` too):

- `src/test/check_build.py`: the scanners and tractor beams in the built package
- `src/test/roundtrip.py <folder with saves>`: install and uninstall on a temporary copy of the game and of the saves
- `src/test/plugin_test.py`: runs the plugin's code in an emulator; needs `pip install unicorn pefile`

## License

The code made for this mod is under the [MIT License](LICENSE). That covers everything in this repository except:

- `src/ec/` (EngClass, by Jason Hood) and `src/mcx/` (MultiCruise, by M0tah), which stay under their authors' own terms
- the modified HD Edition files that the build produces and the ZIP contains, which stay under the HD Edition license (`licenses/HD-Edition-LICENSE.txt` in the ZIP)

## Credits

Included, unmodified:

- EngClass 2.02 by Jason Hood (adoxa): mountable engines and powerplants, http://adoxa.altervista.org/freelancer/
- MultiCruise 0.2.0 by M0tah: separate cruise speed for each engine

Built on Freelancer: HD Edition by BC46 and the HD Edition Development Team and Contributors. The built package contains modified HD Edition files, which remain under the HD Edition license. That license and the full credits are in the `licenses` folder of the ZIP.

Inspired by [MD's Freelancer Rebalance](https://www.moddb.com/mods/mds-freelancer-rebalance) by Michael Dan, Tanjitsu and their team. This mod contains no files from it and uses its own values.

HD-Diversity is a free, non-commercial fan project. It is not made or endorsed by the HD Edition team, the authors above, Digital Anvil or Microsoft. If you are the author of something included here and want it changed or removed, please open an issue or leave a comment on the ModDB page. You need your own copy of Freelancer.
