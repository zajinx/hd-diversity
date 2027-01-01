==============MultiCruise v0.2.0 beta==============

Purpose: To allow each engine to have its own cruise speed.

Configuration: Add cruise_speed to the appropriate [Engine] blocks.  If an engine does not have cruise_speed defined, the CRUISING_SPEED constant will be used.  The cruise_speed entry must be defined after nickname.

Installation: Copy both MultiCruise.dll to the EXE folder.  Then add MultiCruise.dll to the [Libraries] section in dacom.ini and dacomsvr.ini.

You must have the 1.1 patch installed for MultiCruise to work.

------Changelog------
v0.1.0: Initial Release
v0.2.0:
  Fixed cruise speed in SP
  Fixed formation weirdness
  Cruise speeds are now read from [Engine] blocks
  Fixed compatibility issue with MultiIntro