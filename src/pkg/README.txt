HD-DIVERSITY 1.2.1
An unofficial add-on mod for Freelancer: HD Edition 0.8 (single player)
=======================================================================

A small mod made for fun and out of nostalgia for childhood years spent with
modded Freelancer. It makes ships feel different from each other again:

 - each of the 31 player ships comes with its own engine and powerplant
 - engines and powerplants can be bought, sold and swapped at the equipment
   dealer
 - every engine has its own combat speed, cruise speed and cruise charge time
 - upgrades from Mk I to Mk V, plus special models (Courier, Interceptor,
   Capacitor, Rapid Cycle)
 - energy modules in a slot of their own: Energy Cells for a bigger energy
   reserve, Auxiliary Reactors for faster recharge
 - armor upgrades Mk I to Mk IV: 15%, 30%, 45% or 60% more toughness
 - three scanners and two tractor beams to buy in place of the standard ones
 - NPCs fly with different engines, depending on ship, level and faction


MADE WITH AI
------------
This mod was made with AI (Anthropic's Claude). The scripts, the installer, the
item values and descriptions, and this text were written by AI, following the
ideas and decisions of a human, who also play-tested the mod. It contains no
AI-generated models, textures, sounds or voices.


REQUIREMENTS
------------
 - Freelancer (2003) with Freelancer: HD Edition 0.8 installed. Other HD
   Edition versions were not tested.
 - Windows with Windows PowerShell 5.1 (included in Windows 10 and 11). Tested
   on Windows 11.
 - Single player only. Do not join servers that do not run this mod.
 - Not compatible with other mods that change ships, loadouts or goods. The
   installer warns you if it finds changed files.


INSTALLING
----------
 1. Close the game.
 2. Extract the whole ZIP to any folder (do not run it from inside the ZIP).
 3. Double-click Install.bat.
 4. Check the game and save folders it shows, then type y to confirm.

The installer looks for the game by itself. If it cannot find it, it asks for
the path. You can also open a Command Prompt in the mod folder and type:

    .\Install.bat -GameDir "D:\Games\Freelancer HD Edition"

If Windows says that you need administrator rights or access is denied, right
click Install.bat and choose "Run as administrator".

What it does:
 - checks that the game files are the ones from HD Edition 0.8; if some differ,
   it lists them and asks before going on
 - saves the original files in  <game>\_HD-Diversity_backup
 - copies the mod files; in dacom.ini, dacomsrv.ini and freelancer.ini it only
   adds its own lines, so your options stay as they are
 - converts your existing saves and keeps copies of the old ones in the same
   backup folder


UPDATING FROM 1.2
-----------------
Close the game and copy HDDiversity.dll from files\EXE in this folder into the
EXE folder of the game, over the old one. Nothing else in the game has changed
since 1.2, and this way you keep everything you bought. Uninstall.bat of 1.2 or
of this version removes the mod later, as usual.


UPDATING FROM 1.0 OR 1.1
------------------------
 1. Run Uninstall.bat from the folder of the old version.
 2. Run Install.bat from this version.
 3. Delete the folder of the old version, so that its Uninstall.bat is not used
    by mistake later.

Items bought from the mod disappear from your saves when you uninstall.


UNINSTALLING
------------
Close the game and double-click Uninstall.bat from the folder of the version
you installed. The original files are put back and your saves are converted
back: ships get their standard engine, powerplant, scanner and tractor beam.
Items bought from this mod disappear without a refund, and so do spare standard
Scanners and Light Tractor Beams left in the cargo hold.

Do not use the Uninstall.bat of 1.0 or 1.1 on this version. It does not know
the scanners and tractor beams added in 1.2 and leaves them in your saves.

The installer and the uninstaller convert every save in the save folder they
show at the start, and keep copies of the saves from before in the backup
folder. If another Freelancer installation uses the same save folder, its saves
are converted too.

Do not delete the _HD-Diversity_backup folder while the mod is installed. The
uninstaller needs it. After uninstalling you can delete it if you no longer
want the save backups inside.


MANUAL INSTALL (only if Install.bat does not work)
--------------------------------------------------
 1. Make a copy of the DATA and EXE folders of the game.
 2. Copy DATA and EXE from the "files" folder over the ones in the game. Your
    own options in EXE\dacom.ini and EXE\freelancer.ini will be lost.
 3. Old saves are NOT converted this way. The ship in them keeps its old
    engine, which cannot be swapped. Buy a new ship or start a new game. Do not
    add an engine of this mod next to the old one: the ship then has two (see
    SHIPS WITH TWO ENGINES).
To uninstall, put your copy of DATA and EXE back. Saves made while the mod was
installed are not converted back and still hold the mod's items; use a save
from before, or start a new game.


SHIPS WITH TWO ENGINES
----------------------
Ships in this mod have one engine. A ship from a save that was not converted can
end up with two: the old built-in one and one of this mod. Up to version 1.2
such a ship flew twice as fast as it should, and switching the engines off (Z)
made it jump to a speed of about 1000.

Since 1.2.1 only one engine pushes the ship: the one of this mod. The old one
still decides the cruise speed in some of these ships. Every ship on sale comes
with a single engine, so a new ship does not have this problem.


HOW IT WORKS IN GAME
--------------------
 - Go to the equipment dealer. Engines, powerplants, energy modules, armor,
   scanners and tractor beams are listed with the rest of the equipment.
 - Every engine and powerplant has a type (Light Fighter, Heavy Fighter,
   Freighter) and a class. A ship only accepts its own type, up to its own
   class + 3 (10 at most). Example: the Patriot is a class 3 Light Fighter, so
   it accepts up to class 6.
 - To change an engine, unmount the old one, then mount the new one. The game
   does not let you launch without an engine or a powerplant.
 - Every player ship has one extra slot for an energy module. The module works
   together with the powerplant: its reserve and recharge are added on top. In
   the inventory the slot is called "Fighter Power-Class 1" (or Class 2) on all
   ships. Powerplants do not fit in it, and modules do not replace the
   powerplant: you still need one to launch.
 - Armor takes cargo space and only one can be mounted. It does not raise the
   hull number; it divides the damage you take (Mk II: by 1.30).

Engine and powerplant upgrades
(speed and energy: Light Fighter / Heavy Fighter / Freighter)

{UPGRADES}

* 25 less for Freighters

Special models (class 6; engines 120,000 credits, powerplants 110,000):
 - Courier      cruise 550, but slow in combat (85 / 80 / 74)
 - Interceptor  fast in combat (117 / 112 / 106), cruise only 310
 - Capacitor    large energy reserve, slow recharge
 - Rapid Cycle  small energy reserve, very fast recharge

Energy modules (one per ship, mounted ones take cargo space)

{MODULES}

{ARMOR}

Scanners and tractor beams
New in 1.2. The numbers are the ones written in the game files. TEST STATUS
says which of the rules under the tables were seen in play.

{SCANNERS}

{TRACTORS}

The Scanner and the Light Tractor Beam are the standard ones that every ship
comes with.
 - Only one scanner and one tractor beam can be mounted. Mounting another one
   unmounts the old one, which stays in your cargo hold.
 - A mounted scanner or tractor beam takes the cargo space shown in the Cargo
   column, like armor.
 - The game does not let you launch without a scanner. You can launch without a
   tractor beam, but then you cannot pick up loot.
 - A longer scanner range only helps in zones with interference, such as some
   nebulae, where scanner range is cut. Everywhere else the contact list is the
   same with every scanner. This comes from the game's code and was not checked
   in play. In Liberty the only large zones of this kind are the two Negra
   clouds in Texas; New York and California have a few small pockets.
 - When you buy a ship, scanners and tractor beams are not moved to the new
   ship by themselves. The last screen of the purchase lists them on the right,
   with the items that will be sold. Move the ones you want to keep to the new
   ship before you close that screen.

Where to buy: Mk I-II in Liberty, Mk I-III in Bretonia and Kusari, Mk II-IV in
Rheinland, Mk III-V in the Border Worlds, Edge Worlds and beyond. Special
models and energy modules are sold only on some bases. The standard engine of a
ship is sold where the ship is sold. Every equipment dealer sells the Scanner
and the Light Tractor Beam. The Deep Scanner and the Medium Tractor Beam are on
about two of three bases in Liberty, Bretonia, Kusari, Rheinland and the
Independent Worlds. The Adv. Deep Scanner is sold by every equipment dealer in
the Border Worlds, Edge Worlds and beyond, the Cargo Scanner on outlaw and
Bounty Hunter bases, and the Heavy Tractor Beam on Junker bases.


SHIPS AND THEIR STANDARD EQUIPMENT
----------------------------------
In HD Edition all of these ships have speed 80 and cruise 300.

{TABLE}

Speed = top speed without thruster. Charge = cruise charge time. Reserve and
recharge are the energy for weapons.


GOOD TO KNOW
------------
 - Ships in campaign missions keep their original engines, so missions should
   play as before. With a fast engine you can leave your wingmen behind: their
   cruise speed is 300.
 - Capital ships and transports are not changed.
 - Trading in a ship: the dealer pays 80% of the hull price. With this mod the
   engine, powerplant, scanner and tractor beam are separate items, so the hull
   price is lower and so is the trade-in. The old engine and powerplant come
   with you as cargo; like all equipment they sell for 30% of their price.
   Example, a Defender traded for a Patriot: 7,320 for the hull instead of
   8,320 without the mod, and 375 if you sell all four old parts.
 - Uninstalling puts dacom.ini, dacomsrv.ini and freelancer.ini (in the EXE
   folder) back exactly as they were when you installed the mod. If you changed
   them after that, for example added a line for another plugin to dacom.ini,
   the change is lost. Updating starts with an uninstall, so it happens then
   too. Make the change again afterwards.


TEST STATUS
-----------
Tested on Freelancer: HD Edition 0.8, single player, December 2026.

Worked (play-tested with version 1.1):
 - installing and uninstalling: game files come back identical, and saves
   converted back by the 1.1 uninstaller load in the game without the mod
 - buying, selling and mounting engines, powerplants and armor; wrong types are
   refused; launching without an engine or powerplant is refused
 - energy modules: reserve and recharge are added to the powerplant (checked on
   the Starflier and the Eagle), only one fits, and a module alone is not
   accepted as a powerplant
 - speeds match the tables; engine flame and sound are there
 - saving and loading after changing the engine
 - a new game, fights with NPCs, and the start of Mission 1 from a converted
   save

Worked (play-tested with version 1.2, with a Defender and a Patriot on Planet
California Minor):
 - buying and mounting the Deep Scanner and the Medium Tractor Beam; the old
   one unmounts by itself, stays in the cargo hold and can be sold
 - the descriptions and numbers show at the dealer (seen for the Scanner and
   the Deep Scanner)
 - a mounted scanner and tractor beam take cargo space (seen on the cargo bar,
   not counted)
 - launching without a scanner is refused
 - launching with an energy module mounted and no powerplant is refused (seen on
   another ship and base: a heavy fighter on Planet Kyushu, with an Auxiliary
   Reactor)
 - launching and flying without a tractor beam; the Medium Tractor Beam picking
   up loot from beyond the reach of the Light one (by eye, not measured)
 - buying a ship: a bought scanner and tractor beam were moved to the new ship
   on the last screen of the purchase
 - saving and loading with a bought scanner and tractor beam mounted
 - the game's log (FLSpew.txt) no longer fills with "ArchDB::Get(0) failed"
   lines at the equipment dealer. With the tab for engines and powerplants
   open, version 1.1 wrote about 30 a second. With 1.2 there were none in a
   session of 15 minutes
 - uninstalling 1.2: the game files come back identical, and a save written by
   the game with a bought scanner and tractor beam mounted loads and flies in
   the game without the mod
 - updating from 1.1 the way UPDATING describes, on a copy of the game: a
   converted save loads, the equipment dealer opens and the ship launches

Worked (flown in the game with version 1.2.1 by a script that pressed the keys
and read the speed from memory, with a Defender in empty space):
 - a ship with two engines, in both orders in the save: top speed 93 (173 with
   1.2), and with the engines switched off it drifts at the speed it had (with
   1.2 it went up to about 1000)
 - a ship with one engine flies as with 1.2: top speed, brake, engines off,
   thruster, cruise

Not tested:
 - adding an engine of this mod at the dealer to a ship that still has its old
   one. The saves with two engines were made with a script.
 - updating from 1.0, in play. The update was run on a copy of the game and
   checked with scripts only: uninstalling 1.0 gave back the original game
   files, and after installing 1.2 all 20 saves with a ship have exactly one
   scanner, tractor beam, engine and powerplant mounted. None of these saves
   was loaded in the game.
 - the Cargo Scanner, the Adv. Deep Scanner and the Heavy Tractor Beam in play:
   the test character could not buy them. Their numbers were read back from
   the running game's memory and match the tables.
 - what a longer scanner range and a longer cargo scan range do in space
 - the whole campaign from start to end
 - every single ship, engine and module
 - the effect of armor measured in combat; the value comes from the game code
 - multiplayer

Back up your saves if they matter to you.


CREDITS
-------
Included in this mod, unmodified:
 - EngClass 2.02 by Jason Hood (adoxa): mountable engines and powerplants
   http://adoxa.altervista.org/freelancer/
 - MultiCruise 0.2.0 by M0tah: separate cruise speed for each engine

Made for this mod:
 - HDDiversity.dll: a very small plugin that does three things. It stops the
   game from accepting an energy module in place of a powerplant when you
   launch.
   And it stops EngClass from asking the game about the item in an empty slot,
   which filled the game's log (FLSpew.txt) with "ArchDB::Get(0) failed" lines
   in version 1.1. And it lets only one engine push a ship that has two. All
   are done in memory while the game runs: no file is changed, and EngClass.dll
   itself is the original one. The source code is in source\HDDiversity.c.

What was made for this mod is under the MIT License, in
licenses\HD-Diversity-LICENSE.txt. The source of the whole mod is at
https://github.com/zajinx/hd-diversity

Built on:
 - Freelancer: HD Edition by BC46 and the HD Edition Development Team and
   Contributors   https://www.moddb.com/mods/freelancer-hd-edition
   These files are modified versions of HD Edition files and remain under the
   HD Edition license: goods.ini, loadouts.ini, loadouts_regen.ini,
   shiparch.ini, dacom.ini, dacomsrv.ini, freelancer.ini, newplayer.fl.
   Among the authors named in the HD Edition credits for game data and fixes:
   BC46, Bidza, Buck Danny, Caenen, DragonFire, FireFlyEx, IrateRedKite,
   Jason Hood, Skotty, Thaddeus, XxSARGExX. The full list of who made what is
   in licenses\HD-Edition-CREDITS.md, the license in
   licenses\HD-Edition-LICENSE.txt.

Inspired by:
 - MD's Freelancer Rebalance by Michael Dan, Tanjitsu and their team, the mod
   that showed how much fun different engines and powerplants can be. This mod
   contains no files from it and uses its own values.
   https://www.moddb.com/mods/mds-freelancer-rebalance

HD-Diversity is a free, non-commercial fan project. It is not made or endorsed
by the HD Edition team, the authors above, Digital Anvil or Microsoft. If you
are the author of something included here and want it changed or removed, please
leave a comment on the mod page. You need your own copy of Freelancer.
