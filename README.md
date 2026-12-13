# CTE2 Quest Viewer

Web viewer for the Craft to Exile 2 quest book. It shows the FTB Quests chapters like the in-game screen.

To update it after a pack update, run `python tools/sync.py --instance "<path to the instance's minecraft folder>"`, then `python tools/build.py`, and push.

The viewer opens in Korean and has a 한/EN button in the top bar. To refresh the Korean text, run `python tools/sync_ko.py --instance "<path to the instance folder>"` after `sync.py` and before `build.py`. It reads the FTB Quest Localizer `ko_kr.json`, the Korean text typed straight into the instance's quest files, and Korean item/mob names from the mods and enabled resource packs.
