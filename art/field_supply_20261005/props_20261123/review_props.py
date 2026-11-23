"""Review renders for the Field Supply props overhaul (23 Nov 2026), Blender 5.2 Cycles on the CPU (not the game's render).

Run:  ~/.local/state/ward-programme/blender.sh art/field_supply_20261005/props_20261123/review_props.py -- GLB OUTDIR [views=a,b]
Imports a FieldSupply_LOD0.glb (before: previous/, after: the Unity Models folder), shades it with the project's own
texture sets at the Unity tiling and the Unity material colours (sRGB -> linear), vertex tint and occlusion for the
Masonry Lit materials, edge grime from the worn-arris channel, the label atlas and cover atlas; lights the room with its
three pendants plus the daylight through the bay; hangs the Meshy packs on their hooks; puts a white (0.8) and a
mid-grey (0.18) card in every view and prints their rendered values so the exposure can be checked before colour is
judged. Blender's frame is the mirror image of the game's (the kit's U() is a reflection): outputs are flipped back
afterwards (review.sh) so lettering reads as in the game.
"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
A = ROOT / "unity/AthenHill/Assets/AthenHill/Art"
TEX = {"Paint": A / "VanguardHall/Textures/VH_Paint_BaseMap.jpg", "SheetSteel": A / "VanguardHall/Textures/VH_SheetSteel_BaseMap.jpg",
       "Linen": A / "VanguardHall/Textures/VH_Linen_BaseMap.jpg", "Ashlar": A / "VanguardHall/Textures/VH_Ashlar_BaseMap.jpg",
       "Timber": A / "TrainingRange/Textures/TR_TimberDark_BaseMap.jpg"}
# name: (texture, tile metres, sRGB colour, metallic, roughness, masonry-lit (vertex tint/AO, arris), emission)
M = {
    "VH_PaintedSteel": ("Paint", 2.0, (0.44, 0.47, 0.40), 0.0, 0.55, True, None),
    "VH_Steel": ("SheetSteel", 2.0, (0.72, 0.67, 0.63), 0.55, 0.42, True, None),
    "VH_Dark": (None, 1, (0.03, 0.03, 0.028), 0.0, 0.8, True, None),
    "VH_Rubber": (None, 1, (0.035, 0.035, 0.035), 0.0, 0.7, True, None),
    "VH_Brass": (None, 1, (0.86, 0.66, 0.36), 1.0, 0.38, True, None),
    "VH_Ashlar": ("Ashlar", 1.0, (0.78, 0.66, 0.52), 0.0, 0.8, True, None),
    "VH_AshlarRough": ("Ashlar", 1.0, (0.72, 0.6, 0.48), 0.0, 0.85, True, None),
    "VH_PodiumSlab": ("Ashlar", 1.0, (0.74, 0.62, 0.5), 0.0, 0.8, True, None),
    "VH_Mortar": (None, 1, (0.55, 0.48, 0.4), 0.0, 0.9, True, None),
    "FSP_PaintTeal": ("Paint", 1.4, (0.24, 0.42, 0.44), 0.0, 0.5, True, None),
    "FSP_PaintOchre": ("Paint", 1.4, (0.5, 0.34, 0.13), 0.0, 0.5, True, None),
    "FSP_MouldRed": ("Paint", 0.8, (0.55, 0.09, 0.06), 0.0, 0.45, True, None),
    "FSP_MouldOlive": ("Paint", 0.8, (0.27, 0.3, 0.18), 0.0, 0.55, True, None),
    "FSP_MouldGrey": ("Paint", 0.8, (0.13, 0.135, 0.14), 0.0, 0.5, True, None),
    "FSP_Gunmetal": ("SheetSteel", 0.5, (0.36, 0.37, 0.39), 0.8, 0.35, True, None),
    "FSP_Canvas": ("Linen", 0.6, (0.6, 0.52, 0.37), 0.0, 0.9, True, None),
    "FSP_Webbing": ("Linen", 0.3, (0.33, 0.33, 0.22), 0.0, 0.85, True, None),
    "FSP_CellCore": (None, 1, (0.03, 0.09, 0.1), 0.0, 0.15, False, ((0.1, 0.45, 0.55), 0.35)),
    "FS_NanoGlow": (None, 1, (0.25, 0.75, 0.85), 0.0, 0.1, False, ((0.2, 0.85, 1.0), 2.4)),
    "FS_Amber": (None, 1, (0.78, 0.48, 0.1), 0.0, 0.45, False, ((1.0, 0.55, 0.1), 0.35)),
    "FS_Felt": (None, 1, (0.05, 0.13, 0.14), 0.0, 0.95, False, None),
    "FS_MedWhite": (None, 1, (0.84, 0.83, 0.78), 0.0, 0.5, False, None),
    "FS_MedRed": (None, 1, (0.52, 0.07, 0.05), 0.0, 0.55, False, None),
    "FS_MedOlive": (None, 1, (0.23, 0.26, 0.15), 0.0, 0.6, False, None),
    "FS_Canvas": (None, 1, (0.5, 0.41, 0.28), 0.0, 0.85, False, None),
    "FS_Webbing": (None, 1, (0.38, 0.35, 0.24), 0.0, 0.8, False, None),
    "SS_Timber": ("Timber", 1.2, (0.62, 0.55, 0.48), 0.0, 0.7, False, None),
    "SS_Boards": ("Timber", 1.2, (0.7, 0.62, 0.54), 0.0, 0.7, False, None),
    "SS_Enamel": (None, 1, (0.8, 0.78, 0.72), 0.0, 0.4, False, None),
    "SS_BulbWarm": (None, 1, (1.0, 0.8, 0.6), 0.0, 0.3, False, ((1.0, 0.75, 0.45), 6.0)),
    "WS_PaintTeal": ("Paint", 1.4, (0.24, 0.42, 0.44), 0.0, 0.5, False, None),
    "WS_PaintOchre": ("Paint", 1.4, (0.5, 0.34, 0.13), 0.0, 0.5, False, None),
    "VH_Roof": (None, 1, (0.4, 0.37, 0.34), 0.0, 0.8, True, None),
}
TINT_OTHER = (0.4, 0.4, 0.4)


def lin(c):
    return tuple(x ** 2.2 for x in c)


def img(path, non_color=False):
    im = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        im.colorspace_settings.name = "Non-Color"
    return im


def make(name, uvs):
    base = name.split(".")[0]
    m = bpy.data.materials.new("rev_" + base)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    L = nt.links.new
    if base in ("FS_CaseGlass", "WS_ClearGlass"):
        bsdf.inputs["Base Color"].default_value = (0.6, 0.7, 0.72, 1)
        bsdf.inputs["Roughness"].default_value = 0.02
        bsdf.inputs["Alpha"].default_value = 0.06
        bsdf.inputs["Specular IOR Level"].default_value = 0.3
        return m
    if base == "FS_Screens":
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img(ROOT / "art/field_supply_20261005/covers/magazine_atlas.png")
        L(t.outputs["Color"], bsdf.inputs["Base Color"])
        L(t.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.2
        return m
    if base == "FSP_Labels":
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img(HERE / "labels/labels.png")
        L(t.outputs["Color"], bsdf.inputs["Base Color"])
        L(t.outputs["Alpha"], bsdf.inputs["Alpha"])
        bsdf.inputs["Roughness"].default_value = 0.6
        return m
    tex, tile, col, met, rough, masonry, emit = M.get(base, (None, 1, TINT_OTHER, 0.0, 0.7, False, None))
    c = nt.nodes.new("ShaderNodeRGB")
    c.outputs[0].default_value = (*lin(col), 1)
    out = c.outputs[0]
    if tex:
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = uvs[0]
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1)
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img(TEX[tex])
        L(uvn.outputs["UV"], mp.inputs["Vector"])
        L(mp.outputs["Vector"], t.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        L(out, mx.inputs[6])
        L(t.outputs["Color"], mx.inputs[7])
        # the project's base maps are near mid-grey detail maps around the material colour: renormalise
        gain = nt.nodes.new("ShaderNodeMix")
        gain.data_type = "RGBA"
        gain.blend_type = "MULTIPLY"
        gain.inputs["Factor"].default_value = 1.0
        L(mx.outputs[2], gain.inputs[6])
        gain.inputs[7].default_value = (1.6, 1.6, 1.6, 1)
        out = gain.outputs[2]
    if masonry:
        va = nt.nodes.new("ShaderNodeVertexColor")
        va.layer_name = ""
        m1 = nt.nodes.new("ShaderNodeMix")
        m1.data_type = "RGBA"
        m1.blend_type = "MULTIPLY"
        m1.inputs["Factor"].default_value = 1.0
        L(out, m1.inputs[6])
        L(va.outputs["Color"], m1.inputs[7])
        m2 = nt.nodes.new("ShaderNodeMix")
        m2.data_type = "RGBA"
        m2.blend_type = "MULTIPLY"
        m2.inputs["Factor"].default_value = 1.0
        L(m1.outputs[2], m2.inputs[6])
        m2.inputs[7].default_value = (2, 2, 2, 1)       # vertex tint 0.5 = neutral
        cc = nt.nodes.new("ShaderNodeCombineColor")
        for i in range(3):
            L(va.outputs["Alpha"], cc.inputs[i])
        m3 = nt.nodes.new("ShaderNodeMix")
        m3.data_type = "RGBA"
        m3.blend_type = "MULTIPLY"
        m3.inputs["Factor"].default_value = 1.0
        L(m2.outputs[2], m3.inputs[6])
        L(cc.outputs[0], m3.inputs[7])
        out = m3.outputs[2]
        if len(uvs) > 1:        # worn arris (UV1.y): packed grime, a little lighter where chipped
            wu = nt.nodes.new("ShaderNodeUVMap")
            wu.uv_map = uvs[1]
            sp = nt.nodes.new("ShaderNodeSeparateXYZ")
            L(wu.outputs["UV"], sp.inputs[0])
            m4 = nt.nodes.new("ShaderNodeMix")
            m4.data_type = "RGBA"
            m4.blend_type = "MULTIPLY"
            L(sp.outputs["Y"], m4.inputs["Factor"])
            L(out, m4.inputs[6])
            m4.inputs[7].default_value = (0.62, 0.6, 0.57, 1)
            out = m4.outputs[2]
    L(out, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = met
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*emit[0], 1)
        bsdf.inputs["Emission Strength"].default_value = emit[1]
    return m


def U(p):
    return Vector((-p[0], -p[2], p[1]))


def hang(path, hook, height):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    pivot = bpy.data.objects.new("pack", None)
    bpy.context.scene.collection.objects.link(pivot)
    for r in [o for o in new if o.parent is None]:
        r.parent = pivot
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    s = height / max(1e-4, hi.z - lo.z)
    pivot.scale = (s, s, s)
    hx, hy, hz = hook
    c = (lo + hi) / 2
    pivot.location = U((hx, hy + 0.06, hz)) - Vector((c.x * s, hi.y * s, hi.z * s))


def card(name, albedo, loc_u, normal_u):
    bpy.ops.mesh.primitive_plane_add(size=0.06)
    o = bpy.context.active_object
    o.name = name
    o.location = U(loc_u)
    o.rotation_euler = U(normal_u).to_track_quat("Z", "Y").to_euler()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (albedo, albedo, albedo, 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    o.data.materials.append(m)
    return o


VIEWS = {   # shop-local Unity metres: eye, target, lens (eye height 1.62 m above the 0.5 m floor)
    "bay_in": ((-0.6, 2.12, 2.6), (-0.6, 1.55, -5.0), 22),
    "counter": ((-1.2, 2.12, -1.3), (2.0, 1.6, -2.9), 22),
    "counter_close": ((0.05, 2.12, -2.45), (1.35, 1.5, -2.9), 26),
    "case_close": ((0.25, 2.0, -3.2), (1.25, 1.62, -3.55), 32),
    "cabinet": ((0.65, 2.12, -2.7), (3.2, 1.95, -2.7), 26),
    "cabinet_close": ((2.25, 2.0, -2.15), (3.1, 1.75, -2.5), 24),
    "shelf_close": ((-2.25, 2.12, -1.95), (-3.3, 1.7, -1.95), 24),
    "packwall_close": ((-0.2, 2.12, -5.3), (-1.3, 1.4, -6.45), 24),
    "stand_close": ((0.35, 2.12, -3.55), (-0.95, 1.55, -4.35), 26),
    "services_close": ((2.4, 2.05, -5.3), (2.75, 1.8, -6.45), 30),
    "kit_macro": ((2.5, 1.6, -2.55), (3.1, 1.42, -2.95), 32, "noglass"),
    "cabinet_stock": ((2.3, 1.95, -2.2), (3.1, 1.7, -2.5), 28, "noglass"),
}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    glb, out = Path(args[0]), Path(args[1])
    views = [a[6:] for a in args[2:] if a.startswith("views=")]
    names = views[0].split(",") if views else list(VIEWS)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    cache = {}
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH":
            continue
        uvs = [u.name for u in ob.data.uv_layers]
        for slot in ob.material_slots:
            n = slot.material.name if slot.material else "none"
            key = (n.split(".")[0], len(uvs))
            if key not in cache:
                cache[key] = make(n, uvs)
            slot.material = cache[key]
        if ob.name.startswith("FieldSupply_InteriorLabels"):
            for mm in ob.data.materials:
                mm.blend_method = "CLIP" if hasattr(mm, "blend_method") else None
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.72, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    sc.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(52), 0, math.radians(215))
    rec = json.loads((glb.parent / "field_supply.json").read_text())
    for lamp in rec["interior"]["lamps"]:
        x, y, z = lamp["pos"]
        Lo = bpy.data.objects.new(lamp["name"], bpy.data.lights.new(lamp["name"], "POINT"))
        Lo.data.energy = 120
        Lo.data.color = (1.0, 0.8, 0.6)
        Lo.data.shadow_soft_size = 0.06
        Lo.location = U((x, y - 0.08, z))
        sc.collection.objects.link(Lo)
    bounce = bpy.data.objects.new("bounce", bpy.data.lights.new("bounce", "AREA"))
    bounce.data.energy = 60
    bounce.data.size = 3.0
    bounce.data.color = (1.0, 0.85, 0.7)
    bounce.location = U((0.0, 3.6, -3.3))
    sc.collection.objects.link(bounce)
    props = ROOT / "meshy/field-supply-20261005/props"
    hooks = {h["name"]: h["pos"] for h in rec["interior"]["pack_hooks"]}
    for name, hook, h in (("pack_rucksack", "top_0", 0.62), ("pack_frame", "top_1", 0.78), ("pack_carrier", "top_2", 0.7),
                          ("pack_rig", "top_3", 0.62), ("pack_field", "low_0", 0.52), ("pack_frame", "stand_w0", 0.78),
                          ("pack_rig", "stand_e0", 0.62)):
        p = props / name / "model.glb"
        if p.exists() and hook in hooks:
            hang(p, hooks[hook], h)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    report = {}
    for v in names:
        eye, tgt, lens = VIEWS[v][:3]
        noglass = "noglass" in VIEWS[v][3:]
        for ob in bpy.context.scene.objects:
            if ob.name.startswith("FieldSupply_InteriorGlass"):
                ob.hide_render = noglass
        e, t = Vector(eye), Vector(tgt)
        # cards 30 cm in front of the target, facing the camera, side by side
        d = (e - t).normalized()
        side = d.cross(Vector((0, 1, 0))).normalized()
        cp = t + d * 0.35 + Vector((0, 0.18, 0))
        cw = card("white", 0.8, tuple(cp - side * 0.035), tuple(d))
        cg = card("grey", 0.18, tuple(cp + side * 0.035), tuple(d))
        cam.data.lens = lens
        cam.location = U(eye)
        cam.rotation_euler = (U(tgt) - U(eye)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(out / f"{v}.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath)
        px = list(im.pixels)
        W, H = im.size
        vals = {}
        for c in (cw, cg):
            q = world_to_camera_view(sc, cam, c.location)
            ix, iy = int(q.x * W), int(q.y * H)
            if 0 <= ix < W and 0 <= iy < H:
                i = (iy * W + ix) * 4
                vals[c.name.split(".")[0]] = round(sum(px[i:i + 3]) / 3, 3)
        report[v] = vals
        print("view", v, "cards (display 0-1):", vals, flush=True)
        bpy.data.images.remove(im)
        for c in (cw, cg):
            bpy.data.objects.remove(c, do_unlink=True)
    (out / "cards.json").write_text(json.dumps(report, indent=1))


main()
