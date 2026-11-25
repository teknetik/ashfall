"""Bake the procedural materials of anchor_device.blend into 2048 px glTF maps and switch the file to them.

Run (after build_device.py, on a freshly built file): blender.sh /abs/path/bake_textures.py [-- size samples metal_size [reuse]]
"reuse" skips the bake passes and only swaps in the maps already in textures/. It is for a rebuild that changed LOD1
alone: it refuses unless LOD0's geometry and UVs are the ones the maps were baked from (work/bake_hash.json).
Writes textures/<Material>_BaseColor.png (sRGB), _ORM.png (R occlusion, G roughness, B metallic, linear) and
_Normal.png (tangent space, OpenGL / glTF convention, +Y up). Then replaces the three opaque materials with
image-based Principled materials and removes the bake-only data (Pattern UV, "kind", "hidden" and "bev" attributes).
"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bl_common as C  # noqa: E402

ARGS = C.script_args()
SIZE = int(ARGS[0]) if ARGS else 2048
SAMPLES = int(ARGS[1]) if len(ARGS) > 1 else 24
# AnchorMetal at 4096 (about 13 px/mm on the faces seen in first person), AnchorWebbing at 2048 (about 6.7 px/mm)
BASE_SIZE = SIZE
SIZES = {"AnchorMetal": int(ARGS[2]) if len(ARGS) > 2 else 4096}
REUSE = "reuse" in ARGS
HASH_FILE = os.path.join(HERE, "work", "bake_hash.json")
BLEND = os.path.join(HERE, "anchor_device.blend")
TEX = os.path.join(HERE, "textures")

bpy.ops.wm.open_mainfile(filepath=BLEND)
import device_materials as DM  # noqa: E402

scene = bpy.context.scene
OPAQUE = ["AnchorMetal", "AnchorWebbing", "AnchorGlass"]


def setup():
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = C.THREADS
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = False
    b = scene.render.bake
    b.margin = 12
    b.margin_type = "EXTEND"
    b.use_selected_to_active = False
    b.target = "IMAGE_TEXTURES"
    b.use_clear = True
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.light_settings.distance = 0.004  # AO bake distance, m
    # every group visible so neighbours occlude each other in the AO bake
    for ob in scene.objects:
        ob.hide_render = False


def new_image(name, color_space):
    img = bpy.data.images.get(name)
    if img:
        bpy.data.images.remove(img)
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False, float_buffer=False)
    img.colorspace_settings.name = color_space
    return img


def select_only(ob):
    for o in scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def bake_pass(ob, mat, img, kind, source=None):
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    for n in nt.nodes:
        n.select = False
    tex.select = True
    nt.nodes.active = tex
    out = nt.nodes["Output"]
    bsdf = nt.nodes["BSDF"]
    emit = None
    if kind == "EMIT":
        emit = nt.nodes.new("ShaderNodeEmission")
        sock = nt.nodes[source].outputs[0]
        if source == "OUT_base":
            sock = [s for s in nt.nodes[source].outputs if s.type == "RGBA"][0]
        nt.links.new(sock, emit.inputs["Color"])
        emit.inputs["Strength"].default_value = 1.0
        nt.links.new(emit.outputs[0], out.inputs["Surface"])
    select_only(ob)
    if kind == "NORMAL":
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", normal_r="POS_X", normal_g="POS_Y",
                            normal_b="POS_Z", margin=12)
    elif kind == "AO":
        bpy.ops.object.bake(type="AO", margin=12)
    else:
        bpy.ops.object.bake(type="EMIT", margin=12)
    if emit:
        nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
        nt.nodes.remove(emit)
    nt.nodes.remove(tex)
    print("baked", ob.name, kind, source or "")


def pixels(img):
    a = np.empty(SIZE * SIZE * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(SIZE, SIZE, 4)


def save(img, path):
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    print("saved", path)


def gltf_output_group():
    g = bpy.data.node_groups.get("glTF Material Output")
    if g:
        return g
    g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    g.nodes.new("NodeGroupInput")
    return g


def final_material(name, base_path, orm_path, nrm_path):
    mat = bpy.data.materials[name]
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])

    def tex(path, cs, y):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        n.image.colorspace_settings.name = cs
        n.location = (-500, y)
        return n

    tb = tex(base_path, "sRGB", 300)
    nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
    to = tex(orm_path, "Non-Color", 0)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-200, 0)
    nt.links.new(to.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.node_tree = gltf_output_group()
    grp.location = (300, -400)
    nt.links.new(sep.outputs["Red"], grp.inputs["Occlusion"])
    tn = tex(nrm_path, "Non-Color", -300)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    nm.location = (-200, -300)
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def glass_final(mat):
    """AnchorGlass: dark glass by factors, smudged roughness map, the printed screen UI as an emission map."""
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.004, 0.006, 0.008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    to = nt.nodes.new("ShaderNodeTexImage")
    to.image = bpy.data.images.load(os.path.join(TEX, "AnchorGlass_ORM.png"), check_existing=True)
    to.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    te = nt.nodes.new("ShaderNodeTexImage")
    te.image = bpy.data.images.load(os.path.join(TEX, "AnchorScreen_Emissive.png"), check_existing=True)
    te.image.colorspace_settings.name = "sRGB"
    nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = GLASS_EMISSION


GLASS_EMISSION = 2.5  # review value for the printed screen UI


def main():
    global SIZE
    setup()
    os.makedirs(TEX, exist_ok=True)
    root = bpy.data.objects["AnchorDevice"]
    groups = {o.name: o for o in root.children if o.type == "MESH"}
    lod1 = [o for o in bpy.data.objects["AnchorDevice_LOD1Parts"].children if o.type == "MESH"]
    DM.assign_procedural(groups.values())
    DM.assign_procedural(lod1)
    glass_final(bpy.data.materials["AnchorGlass"])
    for o in lod1:
        o.hide_render = True
    lod0_hash = C.load_json(os.path.join(HERE, "work", "build_info.json")).get("lod0_hash")
    if REUSE:
        baked = C.load_json(HASH_FILE)["lod0_hash"] if os.path.exists(HASH_FILE) else None
        if not lod0_hash or baked != lod0_hash:
            raise SystemExit("reuse refused: LOD0 changed since the maps were baked (%s, baked %s)" % (lod0_hash, baked))
    for name in OPAQUE:
        if name == "AnchorGlass":
            continue
        if REUSE:
            print("reusing the maps of", name)
            final_material(name, *(os.path.join(TEX, name + s) for s in ("_BaseColor.png", "_ORM.png", "_Normal.png")))
            continue
        SIZE = SIZES.get(name, BASE_SIZE)
        ob = groups[name]
        me = ob.data
        me.uv_layers.active = me.uv_layers["UVMap"]
        mat = me.materials[0]
        imgs = {
            "base": new_image(name + "_bake_base", "sRGB"),
            "rough": new_image(name + "_bake_rough", "Non-Color"),
            "metal": new_image(name + "_bake_metal", "Non-Color"),
            "ao": new_image(name + "_bake_ao", "Non-Color"),
            "normal": new_image(name + "_bake_normal", "Non-Color"),
        }
        bake_pass(ob, mat, imgs["base"], "EMIT", "OUT_base")
        bake_pass(ob, mat, imgs["rough"], "EMIT", "OUT_rough")
        bake_pass(ob, mat, imgs["metal"], "EMIT", "OUT_metal")
        bake_pass(ob, mat, imgs["ao"], "AO")
        bake_pass(ob, mat, imgs["normal"], "NORMAL")
        base_p = os.path.join(TEX, name + "_BaseColor.png")
        orm_p = os.path.join(TEX, name + "_ORM.png")
        nrm_p = os.path.join(TEX, name + "_Normal.png")
        save(imgs["base"], base_p)
        save(imgs["normal"], nrm_p)
        ao = pixels(imgs["ao"])[..., 0]
        ao = 0.35 + 0.65 * ao  # keep the baked occlusion gentle: engines add their own SSAO
        orm = np.ones((SIZE, SIZE, 4), dtype=np.float32)
        orm[..., 0] = ao
        orm[..., 1] = pixels(imgs["rough"])[..., 0]
        orm[..., 2] = pixels(imgs["metal"])[..., 0]
        img = new_image(name + "_ORM", "Non-Color")
        img.pixels.foreach_set(orm.ravel())
        save(img, orm_p)
        for k, im in imgs.items():
            bpy.data.images.remove(im)
        bpy.data.images.remove(img)
        final_material(name, base_p, orm_p, nrm_p)
    # bake-only data out of the game file
    for ob in list(groups.values()) + lod1:
        me = ob.data
        if "Pattern" in me.uv_layers:
            me.uv_layers.remove(me.uv_layers["Pattern"])
        for at in ("kind", "hidden", "bev"):
            if at in me.attributes:
                me.attributes.remove(me.attributes[at])
        if "UVMap" in me.uv_layers:
            me.uv_layers.active = me.uv_layers["UVMap"]
            me.uv_layers["UVMap"].active_render = True
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    if not REUSE:
        with open(HASH_FILE, "w") as f:
            f.write('{"lod0_hash": "%s"}\n' % lod0_hash)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("RESULT ok")


main()
