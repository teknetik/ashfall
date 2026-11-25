"""Writes every apps board, round 2 (html/*.html and the check copies in html/check/). Run:
python3 -I tools/build_boards.py (from anywhere). Each workspace board is one screen in one state on the Anchor's fixed
870 x 563 panel (boards/RULES.md section 6); the in-context boards project the workspace onto two game frames of the
SHOT-v2 pose at SHOT-v2 section 3.4's corners; the first-start boards are 1920 x 1080."""
import os, sys
sys.path.insert(0, "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/tools")
import common
from common import W, H, write, workspace, matrix3d
import app_map, app_journal, app_slate, app_boot


def ward_items(home=False):
    items = [(p[0], p[1], p[2]) for p in app_map.CITY]
    if home:
        items.insert(19, ("city:home", "Home", "Home"))
    return items


def berms_items(sites, waystation=False, relay=False):
    items = [("berms:west_gate", "West Gate", "Gate"), ("berms:warden_post", "Warden post", "BermsPlace"),
             ("berms:range", "Warden training range", "BermsPlace")]
    if waystation: items.append(("waystation:berms_mid", "Warden waystation", "Waystation"))
    if relay: items.append(("lattice:berms_mid", "Waystation Lattice Relay", "Waystation"))
    for n in sites:
        items.append(app_map.site(n)[:2] + ("Site",))
    return items


def ctx(ws, frame):
    return ('<div class="ctx" style="background-image:url(\'../assets/' + frame + '\')"></div>'
            + '<div style="position:absolute;left:0;top:0;transform:' + matrix3d() + ';transform-origin:0 0">' + ws + '</div>')


# The two game frames of the SHOT-v2 pose; their own HUD and footer numbers are carried into the workspace.
# key: (frame, night, telemetry, carry, approximate player position, heading)
FRAMES = {"day": ("ctx-1300.png", False, "LINK DEGRADED · WARD · 13:00", "61.0 / 30 kg", (5, 20), 0),
          "night": ("ctx-2030.png", True, "LINK DEGRADED · WARD · 20:30", "52.4 / 30 kg", (-10, 17), 270)}


def boards():
    out = []
    MH = app_map.hints()
    # ================================================================== MAP
    A_sites = ["Northgate scrap", "Scavenger's camp", "The Cinderline", "Machine depot"]
    mapA = dict(name="map-1", cx=-118, cz=22,scale=1.3, player=(-118, 22), heading=287, sites=A_sites, nearest="site:the_cinderline",
                tracked_marker={"x": -160, "z": 35}, where="Outer Berms · 33 m from The Cinderline",
                tracked_title="THE SCAVENGER'S CAMP", tracked_text="SCAVENGER'S CAMP · 44 m",
                respawn_text="The Wardens bring you back to the West Gate post (green ring).",
                places_list=[("WARD", ward_items()), ("OUTER BERMS", berms_items(A_sites))], focus="viewport")
    out.append(write("map-1-berms-tracked", "Map: Outer Berms, mission tracked",
                     workspace("map", app_map.body(mapA), MH, notice=("info", "Scavenger's camp marked on your map · M"))))

    mapB = dict(name="map-2", cx=28.6,cz=-41.7, scale=6, player=(6, 10), heading=0, sites=A_sites, home=True, selected="city:home", nearest="city:basic_general",
                tracked_marker={"x": 21.9, "z": -9.1}, where="Ward · 6 m from Basic General",
                tracked_title="MED RUN", tracked_text="TAMSIN · 25 m",
                respawn_text="The Wardens bring you back to the West Gate post (green ring).",
                places_list=[("WARD", ward_items(True)), ("OUTER BERMS", berms_items(A_sites))], focus="city:home", side_at="focus")
    out.append(write("map-2-ward-place-focus", "Map: the Ward, Home chosen in PLACES",
                     workspace("map", app_map.body(mapB), MH, telemetry="LINK DEGRADED · WARD · 17:00")))

    C_sites = list(app_map.SITES.keys())
    C_clear = ["Fans camp", "Reaper den", "Southern cache", "Post relay", "Machine depot", "Relay knoll", "Caravan ambush", "Northgate scrap", "Scrapper camp"]
    sx = (app_map.VIEW_W - 24) / 680.0; sz = (407 - 24) / 500.0
    mapC = dict(name="map-3", cx=-260,cz=-10, scale=min(sx, sz), player=(-266, 47), heading=200, sites=C_sites, cleared=C_clear, waystation=True, relay=True,
                home=True, respawn=(-266, 52), where="Outer Berms · 5 m from Warden waystation", nearest="waystation:berms_mid",
                tracked_title="NO MISSION TRACKED", tracked_text="Pick one in your journal (J).",
                respawn_text="The Wardens bring you back to the warden waystation (green ring).",
                places_list=[("WARD", ward_items(True)), ("OUTER BERMS", berms_items(C_sites, True, True))])
    out.append(write("map-3-whole-untracked", "Map: whole sheet, nothing tracked",
                     workspace("map", app_map.body(mapC), [h for h in MH if "Tracked" not in h],
                               telemetry="LINK NOMINAL · OUTER BERMS · 06:30", ncu="NCU 7 / 8", credits="1,240", carry="24.8 / 46 kg")))

    D_sites = ["Northgate scrap", "Scavenger's camp", "The Cinderline", "Machine depot", "Relay knoll", "Caravan ambush", "Scrapper camp"]
    mapD = dict(name="map-4", cx=-150,cz=-10, scale=1.3, player=(-196, 30), heading=120, sites=D_sites, waystation=True, relay=True, nearest="site:scavenger_s_camp",
                respawn=(-266, 52), downed=(-122, -30), tracked_marker={"x": -80.8, "z": -39.3, "area": True},
                where="Outer Berms · 36 m from Scavenger's camp",
                tracked_title="THE DEPOT FOREMAN", tracked_text="DEPOT FOREMAN · somewhere around here · about 134 m",
                respawn_text="The Wardens bring you back to the warden waystation (green ring).\nThe red cross marks where you last went down.",
                places_list=[("OUTER BERMS", berms_items(D_sites, True, True))])
    out.append(write("map-4-larger-longest", "Map: Larger Text, longest strings",
                     workspace("map", app_map.body(mapD, larger=True), MH, larger=True,
                               telemetry="LINK NOMINAL · OUTER BERMS · 17:00", ncu="NCU 5 / 6", credits="415", carry="27.9 / 30 kg")))

    # in context: the Ward at the city scale on the frame's own spot (approximate), Scavenger's Camp tracked (as the
    # frame's HUD shows), off the sheet to the west
    for key, (frame, night, tele, carry, pos, heading) in FRAMES.items():
        near, dist = ("city:basic_general", "Ward · 5 m from Basic General") if key == "day" else ("city:salvage", "Ward · 12 m from Salvage")
        d = ((pos[0] + 160) ** 2 + (pos[1] - 35) ** 2) ** .5
        st = dict(name="ctx-map-" + key, cx=pos[0],cz=pos[1], scale=6, player=pos, heading=heading, sites=A_sites, home=True, nearest=near,
                  tracked_marker={"x": -160, "z": 35}, where=dist, tracked_title="THE SCAVENGER'S CAMP", tracked_text="SCAVENGER'S CAMP · %d m" % round(d),
                  respawn_text="The Wardens bring you back to the West Gate post (green ring).",
                  places_list=[("WARD", ward_items(True)), ("OUTER BERMS", berms_items(A_sites))], focus="viewport")
        ws = workspace("map", app_map.body(st), MH, bg=False, night=night, telemetry=tele, carry=carry, over=True)
        out.append(write("ctx-map-" + key, "Map in context, " + key, ctx(ws, frame), 1920, 1080))
        ws = workspace("assistant", app_slate.context_body(), app_slate.hints(), bg=False, night=night, telemetry=tele, carry=carry, over=True)
        out.append(write("ctx-assistant-" + key, "Assistant in context, " + key, ctx(ws, frame), 1920, 1080))

    # ================================================================== JOURNAL, ASSISTANT, FIRST START
    jf = {}
    for key, (frame, night, tele, carry, pos, heading) in FRAMES.items():
        d = ((pos[0] + 160) ** 2 + (pos[1] - 35) ** 2) ** .5
        jf[key] = (frame, night, tele, carry, round(d))
    out += app_journal.boards(jf)
    out += app_slate.boards()
    out += app_boot.boards()
    return out


if __name__ == "__main__":
    names = boards()
    with open(common.OUT + "/html/boards.txt", "w") as f:
        for n, w, h in common.BOARDS:
            f.write("%s %d %d\n" % (n, w, h))
    # round 3: where every map label went (position of the eight, or hidden; KNOCKOUT = on its plate)
    os.makedirs(common.OUT + "/png/check", exist_ok=True)
    with open(common.OUT + "/png/check/map-labels.txt", "w") as f:
        f.write("\n".join(app_map.REPORT) + "\n")
    print("\n".join(names))
