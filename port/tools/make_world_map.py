"""Writes port/data/world_map.json for the Anchor's Map app (2 Dec 2026, anchor area).

City and Berms places: Unity Scripts/Map/WorldMapData.cs (CityPlaces, BermsPlaces), always shown. Sites: the Berms
places Unity's WorldMap discovers within 55 m (salvage-cache sites, the machine depot, waystation, burn zones), placed at
the QA landmarks of the same places in port/export/scene.json (Unity space, metres). Survey layers: Art/WorldMap/
WorldMapSurvey.json. Run: python3 -I port/tools/make_world_map.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCENE = REPO / "port/export/scene.json"
SURVEY = REPO / "unity/AthenHill/Assets/AthenHill/Art/WorldMap/WorldMapSurvey.json"
OUT = REPO / "port/data/world_map.json"

CITY = [("city:hill", "Hill Tree", "Landmark", .8, -.2), ("city:lattice_jack", "Lattice Jack", "Landmark", 0, 35.5),
        ("city:vanguard_hall", "Vanguard Hall", "Landmark", -10, -30), ("city:basic_general", "Basic General", "Shop", 8, 16),
        ("city:salvage", "Salvage", "Shop", -19.8, 18), ("city:robot_repair", "Second Shift Robot Repair", "Shop", -53.2, -3.9),
        ("city:tool_exchange", "Tool Exchange", "Shop", -19.8, 9), ("city:air_water", "Air + Water", "Shop", -19.8, -9),
        ("city:relay_works", "Relay Works", "Shop", -19.8, -18), ("city:thread_hide", "Thread + Hide", "Shop", 19.8, 18),
        ("city:repairs", "Repairs", "Shop", 19.8, 9), ("city:field_supply", "Field Supply", "Shop", 19.8, -9),
        ("city:finery", "Finery", "Shop", 19.8, -18), ("city:water_point", "Water ration point", "Service", 4, -33),
        ("city:goods_dock", "Node 07 goods dock", "Service", 10, 34), ("city:nanofab", "Nanofab 2", "Service", 36, -28),
        ("city:processing", "Processing 11", "Service", 36, 33), ("city:aquifer", "Aquifer 3", "Service", -35, -30.5),
        ("city:hydroponics", "Hydroponics", "Service", -34, 32.5), ("city:barred_gates", "East Gate", "Gate", 51, 6),
        ("berms:west_gate", "West Gate", "Gate", -58, 1), ("berms:warden_post", "Warden post", "BermsPlace", -69, -3),
        ("berms:range", "Warden training range", "BermsPlace", -80, 16)]
# (id, Unity display name, kind, landmark)
SITES = [("site:machine_depot", "Machine depot", "Site", "depot_yard"), ("site:relay_knoll", "Relay knoll", "Site", "berms_relay_knoll"),
         ("site:mesa_roost", "Mesa roost", "Site", "berms_mesa_roost"), ("site:south_ridge", "South ridge roost", "Site", "berms_south_ridge"),
         ("site:scrapyard", "Wash scrapyard", "Site", "berms_scrapyard"), ("site:north_dunes", "North dunes wreck", "Site", "berms_north_dunes"),
         ("site:tube_pylon", "Fallen Tube pylon", "Site", "berms_tube_pylon"), ("site:scrapper_camp", "Scrapper camp", "Site", "berms_scrapper_camp"),
         ("site:west_outpost", "West fans outpost", "Site", "berms_west_outpost"), ("site:derrick", "Derrick", "Site", "berms_derrick"),
         ("site:caravan", "Caravan wreck", "Site", "berms_caravan"), ("site:scrap_heap", "Northgate scrap", "Site", "berms_scrap_heap"),
         ("site:post_relay", "Post relay", "Site", "nextlevel_post_relay"), ("site:reaper_den", "Reaper den", "Site", "nextlevel_reaper_den"),
         ("site:southern_cache", "Southern cache", "Site", "nextlevel_southern_cache"), ("site:fans_camp", "Fans camp", "Site", "nextlevel_ironclad_camp"),
         ("waystation:berms", "Warden waystation", "Waystation", "berms_waystation"),
         ("site:cinderline", "The Cinderline", "Site", "bz_cinderline_post"), ("site:bloomworks", "The Bloomworks", "Site", "bz_bloomworks_post")]


def main():
    scene = json.loads(SCENE.read_text())
    marks = {l["id"]: l["position"] for l in scene["landmarks"]}
    places = [{"id": i, "name": n, "kind": k, "x": x, "z": z, "radius": 0} for i, n, k, x, z in CITY]
    missing = []
    for i, n, k, mark in SITES:
        p = marks.get(mark)
        if p is None:
            missing.append(mark)
            continue
        places.append({"id": i, "name": n, "kind": k, "x": round(p[0], 2), "z": round(p[2], 2), "radius": 55, "landmark": mark})
    home = marks.get("home_door")
    survey = json.loads(SURVEY.read_text())
    out = {"schema": "ashfall-port/data/WorldMap/1", "source": "Scripts/Map/WorldMapData.cs + scene landmarks", "siteRadius": 55,
           "home": {"x": round(home[0], 2), "z": round(home[2], 2)} if home else None,
           "respawn": {"gate": {"x": -69, "z": -3}, "waystationFlag": "waystation:berms"},
           "layers": [{"id": l["id"], "file": Path(l["texture"]).name, "xMin": l["xMin"], "zMin": l["zMin"], "width": l["width_m"], "height": l["height_m"]} for l in survey["layers"]],
           "places": places}
    OUT.write_text(json.dumps(out, indent=1))
    print("wrote", OUT, len(places), "places; missing landmarks:", missing)


if __name__ == "__main__":
    main()
