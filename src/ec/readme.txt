				    EngClass
				 by Jason Hood
				     v2.02


===========
DESCRIPTION
===========

A patch to create typed and classed Engines and Powerplants, that are properly
mountable.  Only for version 1.1 (of common.dll).


============
INSTALLATION
============

Place engclass.dll in your EXE directory and add it to the [Libraries] section
of EXE\dacom.ini.


=============
CONFIGURATION
=============

Add a suitable hp_type line to your [Engine] and [Power] equipment.  The new
types follow the same naming convention as shields (hp_fighter_power_special_1,
hp_elite_engine_special_10).  Add an attachment_archetype entry (same value as
DA_archetype or shop_archetype) to the [Good].	To avoid FLSpew.txt warnings,
add an appropriate material_library line to [Engine].

Modify all your ship packages (and save games) to use a hardpoint for the engine
and power addon (replacing "internal").  Any existing hardpoint can be used,
including damage points.  Add appropriate hp_type lines to the [Ship].	A
simpler method is available for engines and powerplants, which allows one line
to specify all classes: "hp_type = TYPE MAX, ..." is equivalent to
"hp_type = hp_TYPE_special_N, ...", with N starting at MAX and decreasing to 1.
For example:

    hp_type = elite_engine 3, HpEngine01

is the same as:

    hp_type = hp_elite_engine_special_3, HpEngine01
    hp_type = hp_elite_engine_special_2, HpEngine01
    hp_type = hp_elite_engine_special_1, HpEngine01


=====
NOTES
=====

An FLSpew.txt warning regarding connecting internal type to hardpoint has been
removed.  It still appears in the server console, though; patch common.dll at
049775, changing 0D to 4E to remove it.

Includes the patch allowing engines to be transferred and sold.  Engines and
powerplants are not automatically transferred.


================================
Jason Hood, 15 June, 2011.
http://freelancer.adoxa.cjb.net/
