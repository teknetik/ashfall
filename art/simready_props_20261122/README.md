# SimReady props for Ward (22 Nov 2026)

Carl: pull and merge `ward/simready-assets-20261122`, cherry-pick the good assets, weather them, place them in game.

**State**
- Merged locally as 4ff3c484 (not pushed). The branch holds metadata, licences and scripts: no model or texture files.
- `PICKS.md` (from `picks.py`): 23 assets chosen from the metadata alone, none of them seen yet.
- `weather_props.py`: tested on a local untextured prop (the rooftop dish, `test/`), not yet on a SimReady asset.
- Not started, needs the files: weathering the picks, logo check, placement, install, build, native test.

**Files needed**: `../simready_assets_20261122/assets/<id>/<id>_LOD0.glb` from Carl's Mac, or a re-fetch of the pinned
packages from Hugging Face (418.6 MB for the picks; needs his yes; generic User-Agent).

**Then**: `~/.local/state/ward-programme/steady-hands-20261120/blender.sh $PWD/weather_props.py`, review every
before/after, then one Editor pass together with the sandbag swap (`../sandbag_rework_20261122`).
