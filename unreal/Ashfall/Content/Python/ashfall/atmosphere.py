"""Step `atmosphere` (atmosphere-and-audio area, port/NOTES-atmosphere.md). Re-runnable after `data`, `place`, `people`.

1. Copies port/data/atmosphere_*.json to Content/Ashfall/Data/Json (the `data` step copies them too).
2. Sound classes SC_Music, SC_Ambience, SC_Effects, SC_Voice, SC_Interface (Unity City.mixer groups; Voice = SFX in
   Unity) and assigns them to the ported SoundWaves by folder, so the Settings > Sound volumes reach every system's
   sounds (voices and barks included) without code in those systems. Interface cues (/Game/Ashfall/UI/Audio) are left
   alone: they apply master x effects themselves.
3. Imports the music playlist (MP3) and any atmosphere WAV not yet imported (contract audio path rule).
4. Sprite-cloud meshes (64/128/256/512 quads, written here as GLB), the two sprite masters (M_AshfallSpriteLit:
   translucent, volumetric non-directional lighting; M_AshfallSpriteAdd: additive unlit) and the sprite textures.

Assets live in /Game/Ashfall/Ported/Audio/_Atmosphere because that folder is always cooked (DefaultGame.ini). The level
is not touched: the C++ subsystems find the placed lights and sounds by their Unity path tags at run time.
"""
import json
import math
import shutil
import struct
from pathlib import Path

from . import paths, ue

FOLDER = paths.AUDIO + "/_Atmosphere"
GROUPS = ("Music", "Ambience", "Effects", "Voice", "Interface")
MESH_SIZES = (64, 128, 256, 512)
TEXTURES = ("Assets/AthenHill/Art/Atmosphere/Dustbowl/SoftPuff.png", "Assets/AthenHill/Art/Atmosphere/Dustbowl/GritStreak.png",
            "Assets/AthenHill/Art/NightFacade/Textures/NF_WallLampCookie.png")
LINEAR_TEXTURES = ("NF_WallLampCookie",)
DATA_FILES = ("atmosphere_audio.json", "atmosphere_footsteps.json", "atmosphere_weather.json", "atmosphere_effects.json")

# Asset path below /Game/Ashfall/Ported/Audio/ -> group. First match wins; everything else is Effects (Unity SFX/UI).
VOICE_PREFIXES = ("ElevenLabs/NpcVoices/", "ElevenLabs/NpcBarks/", "ElevenLabs/OrderVoices/", "ElevenLabs/WardenRescue/",
                  "ElevenLabs/Bench/Voice/", "ElevenLabs/Bench/Tutor/", "_Other/Resources/PipVoice/",
                  "_Other/Art/KaraveenVehicles20261128/Audio/MissionVoices/")
AMBIENCE_NAMES = ("Weather/", "ElevenLabs/desert_wind", "ElevenLabs/market_murmur", "ElevenLabs/lattice_hum",
                  "ElevenLabs/ring_hum")


def group_for(asset_path):
    rel = asset_path.split(paths.AUDIO + "/", 1)[-1]
    if rel.startswith("_Atmosphere/"):
        return None
    if rel.startswith("Music/"):
        return "Music"
    if rel.startswith(VOICE_PREFIXES):
        return "Voice"
    if rel.startswith(AMBIENCE_NAMES):
        return "Ambience"
    return "Effects"


# ---------------------------------------------------------------------------------------------------------- data

def copy_data(ctx):
    dest = paths.DATA_JSON_DEST
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for name in DATA_FILES:
        src = paths.DATA_DIR / name
        if not src.exists():
            ctx.error("missing %s (run port/tools/atmosphere/build_atmosphere.py)" % src)
            continue
        if not (dest / name).exists() or (dest / name).read_bytes() != src.read_bytes():
            shutil.copy2(src, dest / name)
        out.append(name)
    return out


# ---------------------------------------------------------------------------------------------------------- sound

def ensure_classes(ctx):
    import unreal
    classes = {}
    for g in GROUPS:
        path = "%s/SC_%s" % (FOLDER, g)
        sc = ue.load(path)
        if sc is None:
            sc = ue.create_asset(path, unreal.SoundClass, unreal.SoundClassFactory())
            ue.save(sc)
            ctx.info("created %s" % path)
        classes[g] = sc
    return classes


def unity_audio_files():
    """Music playlist and every clip the atmosphere data names (Unity asset paths)."""
    names = set()
    for f in DATA_FILES:
        p = paths.DATA_DIR / f
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        for token in _strings(json.loads(text)):
            if token.startswith("Assets/") and token.lower().endswith((".wav", ".mp3", ".ogg")):
                names.add(token)
    return sorted(names)


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def import_audio(ctx, opts):
    counts = {"imported": 0, "present": 0, "failed": 0, "outside": 0}
    for unity in unity_audio_files():
        try:
            dest = paths.audio_asset_path(unity)
        except ValueError:
            counts["outside"] += 1
            continue
        src = paths.unity_asset_to_repo_file(unity)
        if not Path(src).exists():
            counts["failed"] += 1
            ctx.warn("audio source missing: %s" % src)
            continue
        if not opts.force and ue.exists(dest) and paths.is_newer_than(dest, src):
            counts["present"] += 1
            continue
        try:
            import unreal
            objs = ue.import_file(src, dest)
            wave = next((o for o in objs if isinstance(o, unreal.SoundWave)), None)
            if wave is None:
                raise RuntimeError("no SoundWave produced")
            ue.save(wave)
            counts["imported"] += 1
        except Exception as e:
            counts["failed"] += 1
            ctx.error("audio %s failed" % dest, e)
    ctx.info("audio import: %s" % counts)
    return counts


def assign_classes(ctx, classes):
    import unreal
    counts = {g: 0 for g in GROUPS}
    changed = 0
    for asset in ue.list_assets(paths.AUDIO, True):
        path = str(asset).split(".")[0]
        g = group_for(path)
        if g is None:
            continue
        obj = ue.load(path)
        if not isinstance(obj, unreal.SoundWave):
            continue
        counts[g] += 1
        if obj.get_editor_property("sound_class_object") != classes[g]:
            obj.set_editor_property("sound_class_object", classes[g])
            ue.save(obj)
            changed += 1
        if (counts[g] % 200) == 0:
            ue.gc()
    ctx.info("sound classes: %s (%d changed)" % (counts, changed))
    return {"counts": counts, "changed": changed}


def set_looping(ctx):
    """Loops the Unity sources loop (the weather beds are started by C++ and must loop)."""
    import unreal
    data = json.loads((paths.DATA_DIR / "atmosphere_audio.json").read_text(encoding="utf-8"))
    loops = {data["weatherAudio"]["windBedClip"], data["weatherAudio"]["frontClip"]}
    loops |= {s["clip"] for s in data["sources"] if s.get("clip") and s.get("loop")}
    n = 0
    for unity in sorted(c for c in loops if c):
        try:
            dest = paths.audio_asset_path(unity)
        except ValueError:
            continue
        w = ue.load(dest)
        if isinstance(w, unreal.SoundWave) and not w.get_editor_property("looping"):
            w.set_editor_property("looping", True)
            ue.save(w)
            n += 1
    return n


# ---------------------------------------------------------------------------------------------------------- sprites

def _hash(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


def sprite_glb(n):
    """GLB of n unit quads (1 m, centred, +Z normal). UV0 = corner, UV1 = (slot index, seed)."""
    pos, nrm, uv0, uv1, idx = [], [], [], [], []
    for i in range(n):
        seed = _hash(i)
        for cx, cy in ((0, 0), (1, 0), (1, 1), (0, 1)):
            pos += [cx - .5, cy - .5, 0.0]
            nrm += [0.0, 0.0, 1.0]
            uv0 += [float(cx), float(cy)]
            uv1 += [float(i), seed]
        b = 4 * i
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    chunks = [struct.pack("<%df" % len(pos), *pos), struct.pack("<%df" % len(nrm), *nrm),
              struct.pack("<%df" % len(uv0), *uv0), struct.pack("<%df" % len(uv1), *uv1),
              struct.pack("<%dI" % len(idx), *idx)]
    views, offset, blob = [], 0, b""
    for c in chunks:
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(c)})
        blob += c
        offset += len(c)
    nv = 4 * n
    gltf = {
        "asset": {"version": "2.0", "generator": "ashfall atmosphere sprite cloud"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "SpriteCloud_%d" % n}],
        "materials": [{"name": "submesh_0"}],
        "meshes": [{"name": "SpriteCloud_%d" % n, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "TEXCOORD_1": 3},
                                                                "indices": 4, "material": 0}]}],
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": views,
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": nv, "type": "VEC3", "min": [-.5, -.5, 0], "max": [.5, .5, 0]},
            {"bufferView": 1, "componentType": 5126, "count": nv, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": nv, "type": "VEC2"},
            {"bufferView": 3, "componentType": 5126, "count": nv, "type": "VEC2"},
            {"bufferView": 4, "componentType": 5125, "count": len(idx), "type": "SCALAR"},
        ],
    }
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    blob += b"\0" * ((4 - len(blob) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    return (struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(js), 0x4E4F534A) + js
            + struct.pack("<II", len(blob), 0x004E4942) + blob)


def sphere_glb(segments=48, rings=24):
    """Unit-radius UV sphere (1 m) for the sky-layer dome; the material is two-sided."""
    pos, nrm, uv0, idx = [], [], [], []
    for r in range(rings + 1):
        th = math.pi * r / rings
        for sgm in range(segments + 1):
            ph = 2 * math.pi * sgm / segments
            x, y, z = math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)
            pos += [x, y, z]; nrm += [-x, -y, -z]; uv0 += [sgm / segments, r / rings]
    for r in range(rings):
        for sgm in range(segments):
            a = r * (segments + 1) + sgm; b = a + segments + 1
            idx += [a, a + 1, b, b, a + 1, b + 1]
    chunks = [struct.pack("<%df" % len(pos), *pos), struct.pack("<%df" % len(nrm), *nrm),
              struct.pack("<%df" % len(uv0), *uv0), struct.pack("<%dI" % len(idx), *idx)]
    views, offset, blob = [], 0, b""
    for c in chunks:
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(c)})
        blob += c
        offset += len(c)
    nv = len(pos) // 3
    gltf = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "SkyDome"}],
            "materials": [{"name": "submesh_0"}],
            "meshes": [{"name": "SkyDome", "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
            "buffers": [{"byteLength": len(blob)}], "bufferViews": views,
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": nv, "type": "VEC3", "min": [-1, -1, -1], "max": [1, 1, 1]},
                          {"bufferView": 1, "componentType": 5126, "count": nv, "type": "VEC3"},
                          {"bufferView": 2, "componentType": 5126, "count": nv, "type": "VEC2"},
                          {"bufferView": 3, "componentType": 5125, "count": len(idx), "type": "SCALAR"}]}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    blob += b"\0" * ((4 - len(blob) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    return (struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(js), 0x4E4F534A) + js
            + struct.pack("<II", len(blob), 0x004E4942) + blob)


def ensure_meshes(ctx, opts):
    from . import interchange
    import unreal
    out_dir = paths.STATE / "atmosphere" / "glb"
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for n in list(MESH_SIZES) + ["SkyDome"]:
        name = "SM_SpriteCloud_%d" % n if n != "SkyDome" else "SM_SkyDome"
        dest = "%s/%s" % (FOLDER, name)
        if ue.exists(dest) and not opts.force:
            continue
        f = out_dir / ("%s.glb" % name)
        f.write_bytes(sprite_glb(n) if n != "SkyDome" else sphere_glb())
        objs = interchange.import_file(f, FOLDER, name, lambda g: interchange.configure_static(g, False))
        mesh = next((o for o in objs if isinstance(o, unreal.StaticMesh)), None) or ue.load(dest)
        if mesh is None:
            raise RuntimeError("no static mesh for %s" % name)
        # Slot indices up to 512 need more than half precision only above 2048; seeds keep 1/2048 resolution.
        ue.save(mesh)
        for o in objs:
            if o is not mesh and isinstance(o, unreal.MaterialInterface):
                ctx.info("placeholder material %s left unused" % o.get_path_name())
        made.append(name)
    return made


def ensure_textures(ctx, opts):
    import unreal
    made = []
    for unity in TEXTURES:
        name = "T_" + Path(unity).stem
        dest = "%s/%s" % (FOLDER, name)
        src = paths.unity_asset_to_repo_file(unity)
        if ue.exists(dest) and not opts.force and paths.is_newer_than(dest, src):
            continue
        objs = ue.import_file(src, dest)
        tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), None)
        if tex is None:
            raise RuntimeError("texture %s not imported" % unity)
        tex.set_editor_property("srgb", Path(unity).stem not in LINEAR_TEXTURES)
        ue.save(tex)
        made.append(name)
    return made


SIM = r"""
// Unity ParticleSystem translated to a closed form (Effects/AshfallSpriteEmitter.h). Slot i spawns at i / Rate and every
// Period after; each spawn draws its randoms from (seed, cycle).
float rate = max(Rate, 1e-3);
float P = max(SlotCount / rate, LifeMax);
float idx = UV1.x, seed = UV1.y;
float tt = SimTime - idx / rate;
Alive = 0; T = 0; Pos = EmitterPos; Vel = float3(0, 0, 0); Size = 0; R = seed;
if (idx < SlotCount - 0.5 && tt >= 0)
{
    float cyc = floor(tt / P);
    float age = tt - cyc * P;
    float r1 = AshH(seed * 97.1 + cyc * 1.37), r2 = AshH(seed * 13.7 + cyc * 1.71 + 0.2), r3 = AshH(seed * 51.3 + cyc * 2.33 + 0.9);
    float r4 = AshH(seed * 7.9 + cyc * 3.11 + 4.4), r5 = AshH(seed * 29.3 + cyc * 0.77 + 2.2), r6 = AshH(seed * 3.3 + cyc * 4.91 + 1.1);
    float r7 = AshH(seed * 61.7 + cyc * 5.31 + 3.3), r8 = AshH(seed * 17.3 + cyc * 6.13 + 7.1), r9 = AshH(seed * 43.1 + cyc * 7.77 + 5.9);
    float life = lerp(LifeMin, LifeMax, r1);
    bool keep = age < life && r2 <= EmissionKeep;
    if (PuffPeriod > 0)
    {
        float spawn = SimTime - age;
        float k = floor(spawn / PuffPeriod);
        keep = keep && frac(spawn / PuffPeriod) < PuffDuty * lerp(0.7, 1.3, AshH(k * 3.7 + 0.5));
    }
    if (keep)
    {
        T = age / max(life, 1e-3);
        float ang = r3 * 6.2831853, rad = sqrt(r4);
        float2 disc = float2(cos(ang), sin(ang)) * rad;
        float3 p0 = float3(0, 0, 0), dir = Axis;
        if (ShapeType < 0.5) { p0 = (AxisU * disc.x + AxisV * disc.y) * ShapeRadius; dir = normalize(Axis + (AxisU * disc.x + AxisV * disc.y) * tan(radians(ShapeAngle))); }
        else if (ShapeType < 1.5) { p0 = AxisU * (r3 - 0.5) * ShapeBox.x + AxisV * (r4 - 0.5) * ShapeBox.y + Axis * (r5 - 0.5) * ShapeBox.z; }
        else if (ShapeType < 2.5) { p0 = (AxisU * disc.x + AxisV * disc.y) * ShapeRadius; dir = normalize(AxisU * cos(ang) + AxisV * sin(ang)); }
        float speed = lerp(SpeedMin, SpeedMax, r5);
        float3 vl = lerp(VelMin, VelMax, float3(r6, r7, r8)) * VelScale;
        Vel = dir * speed + vl;
        float w = age * NoiseFreq * 6.2831853;
        float3 wob = Noise * float3(sin(w + r3 * 6.28), sin(w * 0.87 + r4 * 6.28), sin(w * 0.73 + r6 * 6.28)) * saturate(age);
        Pos = EmitterPos + p0 + Vel * age + wob;
        float fade = 1;
        if (WrapSize > 0)
        {
            float2 d = Pos.xy - Viewer.xy;
            d -= WrapSize * floor(d / WrapSize + 0.5);
            Pos.xy = Viewer.xy + d;
            fade = saturate((WrapSize * 0.5 - max(abs(d.x), abs(d.y))) / (WrapSize * 0.12));
        }
        Size = lerp(SizeMin, SizeMax, r9) * lerp(SizeStart, SizeEnd, T);
        Alive = fade;
        R = AshH(seed * 11.1 + cyc * 8.31);
    }
}
"""

PRE = r"""
#ifndef ASHFALL_SPRITE_COMMON
#define ASHFALL_SPRITE_COMMON 1
float AshH(float n) { return frac(sin(n * 12.9898 + 4.1414) * 43758.5453); }
#endif
"""

WPO = r"""
float3 Pos, Vel; float T, Alive, Size, R;
""" + SIM + r"""
float2 c = UV0 - 0.5; c.y = -c.y;
float rot = R * RotRange;
float2 cr = float2(c.x * cos(rot) - c.y * sin(rot), c.x * sin(rot) + c.y * cos(rot));
float3 toCam = normalize(CamPos - Pos + float3(0, 0, 1e-3));
float3 target;
float spd = length(Vel);
if (Stretch > 0.5 && spd > 1)
{
    float3 ax = Vel / spd;
    float3 right = normalize(cross(ax, toCam) + float3(1e-4, 0, 0));
    float len = Size * LengthScale + spd * VelStretch;
    target = Pos + right * c.x * Size * Alive + ax * c.y * len * Alive;
}
else
{
    float3 right = normalize(cross(float3(0, 0, 1), toCam) + float3(1e-4, 0, 0));
    float3 up = cross(toCam, right);
    target = Pos + (right * cr.x + up * cr.y) * Size * Alive;
}
Extra = float2(R, 0);
Life = float2(T, Alive);
return target - VertexPos;
"""

SHADE = r"""
float t = LifeIn.x, alive = LifeIn.y;
float a;
if (t <= AlphaT.x) a = AlphaA.x;
else if (t <= AlphaT.y) a = lerp(AlphaA.x, AlphaA.y, (t - AlphaT.x) / max(AlphaT.y - AlphaT.x, 1e-4));
else if (t <= AlphaT.z) a = lerp(AlphaA.y, AlphaA.z, (t - AlphaT.y) / max(AlphaT.z - AlphaT.y, 1e-4));
else if (t <= AlphaT.w) a = lerp(AlphaA.z, AlphaA.w, (t - AlphaT.z) / max(AlphaT.w - AlphaT.z, 1e-4));
else a = AlphaA.w;
float3 col = lerp(ColorStart.rgb, ColorEnd.rgb, saturate(t)) * StartColor.rgb * MaterialColor.rgb * Tint.rgb * Tex.rgb;
float alpha = saturate(a * StartColor.a * MaterialColor.a * Tint.a * Tex.a * alive);
return float4(col, alpha);
"""

SCALARS = (("SimTime", 0.0), ("SlotCount", 0.0), ("Rate", 1.0), ("LifeMin", 1.0), ("LifeMax", 1.0), ("SpeedMin", 0.0),
           ("SpeedMax", 0.0), ("SizeMin", 10.0), ("SizeMax", 10.0), ("SizeStart", 1.0), ("SizeEnd", 1.0),
           ("RotRange", 0.0), ("Noise", 0.0), ("NoiseFreq", 0.5), ("ShapeType", 0.0), ("ShapeRadius", 0.0),
           ("ShapeAngle", 0.0), ("EmissionKeep", 1.0), ("PuffPeriod", 0.0), ("PuffDuty", 1.0), ("VelScale", 1.0),
           ("WrapSize", 0.0), ("Stretch", 0.0), ("LengthScale", 0.0), ("VelStretch", 0.0))
VECTORS3 = (("EmitterPos", (0, 0, 0, 0)), ("Axis", (0, 0, 1, 0)), ("AxisU", (1, 0, 0, 0)), ("AxisV", (0, 1, 0, 0)),
            ("ShapeBox", (0, 0, 0, 0)), ("VelMin", (0, 0, 0, 0)), ("VelMax", (0, 0, 0, 0)), ("Viewer", (0, 0, 0, 0)))
VECTORS4 = (("StartColor", (1, 1, 1, 1)), ("ColorStart", (1, 1, 1, 1)), ("ColorEnd", (1, 1, 1, 1)),
            ("AlphaT", (0, .2, .8, 1)), ("AlphaA", (0, 1, 1, 0)), ("MaterialColor", (1, 1, 1, 1)), ("Tint", (1, 1, 1, 1)))
SIM_SCALARS = [n for n, _ in SCALARS if n not in ("Stretch", "LengthScale", "VelStretch", "RotRange")]


def build_sprite_master(material, additive, ctx):
    from . import build_materials as B
    from .look_masters import custom, world_pos
    import unreal
    lib = ue.mel()
    lib.delete_all_material_expressions(material)
    material.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    material.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_ADDITIVE" if additive else "BLEND_TRANSLUCENT"))
    material.set_editor_property("two_sided", True)
    if additive:
        material.set_editor_property("shading_model", ue.enum_value("MaterialShadingModel", "MSM_UNLIT"))
    else:
        ue.try_set(material, "translucency_lighting_mode",
                   ue.enum_value("TranslucencyLightingMode", "TLM_VOLUMETRIC_NON_DIRECTIONAL"), ctx)
    ue.try_set(material, "num_customized_u_vs", 3, ctx)
    g = B.Graph(material)
    sc = {n: g.scalar(n, d) for n, d in SCALARS}
    v3 = {n: g.vector(n, d) for n, d in VECTORS3}
    v4 = {n: g.vector(n, d) for n, d in VECTORS4}
    uv0 = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    uv1 = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=1)
    sim_inputs = ([("UV0", uv0, ""), ("UV1", uv1, ""), ("VertexPos", world_pos(g), ""),
                   ("CamPos", g.expr("MaterialExpressionCameraPositionWS"), "")]
                  + [(n, sc[n], "") for n, _ in SCALARS] + [(n, v3[n], "RGB") for n, _ in VECTORS3])
    wpo = custom(g, WPO, sim_inputs, output_type="CMOT_FLOAT3",
                 outputs=(("Life", "CMOT_FLOAT2"), ("Extra", "CMOT_FLOAT2")), desc="Ashfall sprite cloud", preamble=PRE)
    g.out(wpo, "MP_WORLD_POSITION_OFFSET")
    g.out(wpo, "MP_CUSTOMIZED_U_VS1", outs=("Life",))
    g.out(wpo, "MP_CUSTOMIZED_U_VS2", outs=("Extra",))
    # Pixel: the life fraction and alive flag come through customized UV 1.
    life = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=1)
    tex = g.expr("MaterialExpressionTextureSampleParameter2D", parameter_name=unreal.Name("SpriteTex"),
                 texture=ue.load("/Engine/EngineResources/WhiteSquareTexture"),
                 sampler_type=ue.enum_value("MaterialSamplerType", "SAMPLERTYPE_COLOR"))
    g.link(uv0, tex, ins=("UVs", "Coordinates"))
    shade = custom(g, SHADE, [("LifeIn", life, ""), ("Tex", tex, "RGBA")] + [(n, v4[n], "RGBA") for n, _ in VECTORS4],
                   output_type="CMOT_FLOAT4", desc="Ashfall sprite colour", preamble=PRE)
    rgb = g.mask(shade, "RGB")
    alpha = g.mask(shade, "A")
    fade = g.expr("MaterialExpressionDepthFade")
    g.link(g.scalar("SoftFade", 120.0), fade, ins=("FadeDistance", "Fade Distance"))
    soft = g.mul(alpha, fade)
    if additive:
        g.out(g.mul(rgb, soft), "MP_EMISSIVE_COLOR")
    else:
        g.out(rgb, "MP_BASE_COLOR")
        g.out(soft, "MP_OPACITY")
    B.finish(material, (), ctx)


def ensure_masters(ctx, opts):
    import unreal
    made = []
    for name, additive in (("M_AshfallSpriteLit", False), ("M_AshfallSpriteAdd", True)):
        path = "%s/%s" % (FOLDER, name)
        m = ue.load(path)
        if m is None:
            m = ue.create_asset(path, unreal.Material, unreal.MaterialFactoryNew())
        build_sprite_master(m, additive, ctx)
        made.append(name)
    return made


SKY_PRE = r"""
#ifndef ASHFALL_SKY_COMMON
#define ASHFALL_SKY_COMMON 1
float3 AshSkyHash33(float3 p3)
{
    p3 = frac(p3 * float3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yxz + 33.33);
    return frac((p3.xxy + p3.yxx) * p3.zyx);
}
float AshSkyHash(float2 p) { float3 p3 = frac(float3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return frac((p3.x + p3.y) * p3.z); }
float AshSkyNoise(float2 p)
{
    float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(AshSkyHash(i), AshSkyHash(i + float2(1, 0)), f.x), lerp(AshSkyHash(i + float2(0, 1)), AshSkyHash(i + 1), f.x), f.y);
}
#endif
"""

# Unity WardSkyV2: hashed stars on a 150-cell 3D grid (one candidate per cell, Gaussian footprint of at least ~0.8 px,
# energy-normalised, warm/cool tint, twinkle) faded with the night, and a thin streaked cirrus layer by day. The galaxy
# band (it needs Unity's noise texture) and the textured moon disc (the moon light's atmosphere disc stands in) are not
# ported. CamVec is Unreal's CameraVector (surface -> camera), so the view direction is -CamVec; y-up as in Unity.
SKY = r"""
float3 du = -CamVec;
float3 d = normalize(float3(-du.x, du.z, du.y));
float pixelAngle = max(length(ddx(d)) + length(ddy(d)), 1e-5) * 0.5;
float3 outc = 0;
// ---- stars
float night = saturate(NightAmount);
float nightVis = night * night * saturate(d.y * 6.0);
if (nightVis > 0.001)
{
    const float STAR_GRID = 150.0;
    float3 cell = floor(d * STAR_GRID);
    float3 jitter = AshSkyHash33(cell);
    float3 rnd = AshSkyHash33(cell + 71.13);
    float3 starDir = normalize(cell + 0.25 + 0.5 * jitter);
    float inCell = all(floor(starDir * STAR_GRID) == cell) ? 1.0 : 0.0;
    float exists = step(rnd.x, StarDensity * 0.09) * inCell;
    float sigma = max(0.00045, pixelAngle * 0.55);
    float sd = length(d - starDir);
    float mag = rnd.y * rnd.y; mag *= mag;
    float twinkle = 1.0 + StarTwinkle * lerp(0.35, 1.0, 1.0 - d.y) * sin(SkyTime * 3.0 * (0.6 + rnd.z) + rnd.z * 43.0);
    float starI = StarBrightness * (0.04 + 1.6 * mag) * twinkle * exists * exp(-sd * sd / (2.0 * sigma * sigma)) * (0.00045 * 0.00045) / (sigma * sigma);
    outc += lerp(float3(0.72, 0.82, 1.0), float3(1.0, 0.86, 0.66), frac(rnd.z * 7.31)) * starI * nightVis;
}
// ---- cirrus: high, thin, streaked along a veered wind. Fix 2 Dec 20:50: the first version saturated its coverage
// (patch term x2.6) into solid sheets of emission ~1 a few degrees above the horizon (the white shape over the Berms
// in the combat frames). Now sparse wisps, at most ~0.08 x CirrusColor, thinning out toward the horizon as Unity's do
// under its haze, and never below 5 degrees.
float day = 1.0 - night;
if (day > 0.001 && d.y > 0.08)
{
    float tHigh = 1.0 / max(d.y + 0.15, 0.15);
    float2 wind = normalize(float2(0.95, 0.31));
    float2 cpos = d.xz * tHigh * CirrusScale * 1.6 - wind * SkyTime * 0.004 * CirrusSpeed;
    float2 along = float2(dot(cpos, wind), dot(cpos, float2(-wind.y, wind.x)));
    float n = AshSkyNoise(along * float2(0.35, 3.2)) * 0.55 + AshSkyNoise(along * float2(0.9, 7.5) + 3.1) * 0.3 + AshSkyNoise(cpos * 0.6 + 7.7) * 0.15;
    float patches = smoothstep(0.35, 0.75, AshSkyNoise(cpos * 0.18 + 1.3));
    float cover = saturate((n - (1.0 - CirrusCoverage * 0.6)) * 3.0) * patches;
    float cirrusA = cover * smoothstep(0.08, 0.35, d.y) * 0.052 * CirrusOpacity;
    outc += CirrusColor.rgb * cirrusA * day;
}
return outc;
"""


def build_sky_layers(material, ctx):
    from . import build_materials as B
    from .look_masters import custom
    lib = ue.mel()
    lib.delete_all_material_expressions(material)
    material.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    material.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_ADDITIVE"))
    material.set_editor_property("shading_model", ue.enum_value("MaterialShadingModel", "MSM_UNLIT"))
    material.set_editor_property("two_sided", True)
    g = B.Graph(material)
    mpc = ue.load(paths.MPC)
    night = g.collection(mpc, "NightAmount") if mpc is not None else g.scalar("NightAmountFallback", 0.0)
    ins = [("CamVec", g.expr("MaterialExpressionCameraVectorWS"), ""), ("NightAmount", night, ""),
           ("SkyTime", g.scalar("SkyTime", 0.0), ""), ("StarDensity", g.scalar("StarDensity", 0.5), ""),
           ("StarBrightness", g.scalar("StarBrightness", 1.0), ""), ("StarTwinkle", g.scalar("StarTwinkle", 0.35), ""),
           ("CirrusCoverage", g.scalar("CirrusCoverage", 0.5), ""), ("CirrusScale", g.scalar("CirrusScale", 1.0), ""),
           ("CirrusOpacity", g.scalar("CirrusOpacity", 3.0), ""), ("CirrusSpeed", g.scalar("CirrusSpeed", 1.6), ""),
           ("CirrusColor", g.vector("CirrusColor", (1.2, 1.17, 1.1, 1.0)), "RGB")]
    c = custom(g, SKY, ins, output_type="CMOT_FLOAT3", desc="Ashfall stars and cirrus", preamble=SKY_PRE)
    g.out(g.mul(c, g.scalar("SkyLayerGain", 1.0)), "MP_EMISSIVE_COLOR")
    B.finish(material, (), ctx)


def ensure_sky(ctx, opts):
    import unreal
    path = "%s/M_AshfallSkyLayers" % FOLDER
    m = ue.load(path)
    if m is None:
        m = ue.create_asset(path, unreal.Material, unreal.MaterialFactoryNew())
    build_sky_layers(m, ctx)
    return path


def build_lamp_cookie(material, ctx):
    """Unity's night-facade wall-lamp cookie (NF_WallLampCookie, RGB x alpha) as a light function: for spot lights
    Unreal's light-function UVs span the cone, as a Unity spot cookie does."""
    from . import build_materials as B
    import unreal
    lib = ue.mel()
    lib.delete_all_material_expressions(material)
    material.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_LIGHT_FUNCTION"))
    g = B.Graph(material)
    tc = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    tex = g.expr("MaterialExpressionTextureSampleParameter2D", parameter_name=unreal.Name("Cookie"),
                 texture=ue.load("%s/T_NF_WallLampCookie" % FOLDER),
                 sampler_type=ue.enum_value("MaterialSamplerType", "SAMPLERTYPE_LINEAR_COLOR"))
    g.link(tc, tex, ins=("UVs", "Coordinates"))
    rgb = g.mask(tex, "RGB", ("RGBA",))
    a = g.mask(tex, "A", ("RGBA",))
    g.out(g.mul(g.mul(rgb, a), g.scalar("CookieGain", 1.0)), "MP_EMISSIVE_COLOR")
    B.finish(material, (), ctx)


def ensure_cookie(ctx, opts):
    import unreal
    path = "%s/M_AshfallLampCookie" % FOLDER
    m = ue.load(path)
    if m is None:
        m = ue.create_asset(path, unreal.Material, unreal.MaterialFactoryNew())
    build_lamp_cookie(m, ctx)
    return path


def run(ctx, opts, scene=None):
    copied = copy_data(ctx)
    classes = ensure_classes(ctx)
    audio = import_audio(ctx, opts)
    loops = set_looping(ctx)
    assigned = assign_classes(ctx, classes)
    meshes = ensure_meshes(ctx, opts)
    textures = ensure_textures(ctx, opts)
    masters = ensure_masters(ctx, opts)
    sky = ensure_sky(ctx, opts)
    cookie = ensure_cookie(ctx, opts)
    ue.gc()
    report = {"data": copied, "audio": audio, "loopsSet": loops, "classes": assigned, "meshes": meshes,
              "textures": textures, "masters": masters, "sky": sky, "cookie": cookie}
    ctx.write_json("atmosphere-report.json", report)
    return report
