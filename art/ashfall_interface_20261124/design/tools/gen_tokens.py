#!/usr/bin/env python3
"""Write every derived token file from tokens.json, and refresh the palette contrast figures.

tokens.json is the one source. This script:
  1. computes the Unity alphas for dark colours over the scene (blending.unity-alpha: the game blends UI in linear
     light, the HTML boards in sRGB; see tokens.json "blending") and the WCAG contrast of every palette colour
     against the reference backgrounds (palette.<name>.contrast: panel-on-sand is the game's linear composite,
     panel-on-sand-board the board's sRGB one), and stores both in tokens.json (the only parts it writes there);
  2. writes design/tokens.css for the HTML boards: @font-face rules for the font roles (paths relative to
     tokens.css) and custom properties on :root, prefixed --af-;
  3. writes the Unity side (the design kit, ARCHITECTURE section 5), under unity/AthenHill/Assets/AthenHill:
       Resources/Interface/Tokens.uss               the same custom properties for UI Toolkit (every name tokens.css
                                                    has, plus UI-Toolkit-only ones), one class per font face
                                                    (-unity-font-definition), and the Larger Text class;
       Scripts/Interface/Design/AshfallTokens.cs    the same values as C# constants and Color fields;
       Resources/Interface/Kit.uss                  only the block between its BEGIN/END generated markers: element
                                                    sizes taken from tokens, the key cap, the lettering classes (one
                                                    per type step), tone modifiers (and their hand-down to drawn
                                                    elements) and glow modifiers;
       Resources/Interface/icons.json, wordmark.json copies of design/vector/ (read by AshfallVectorLibrary);
     and copies any font face that is missing from UI/Fonts (fonts are never duplicated under Resources).

Files are only written when their content changes, so running it twice changes nothing.

Options
  --fonts <json>   map of role -> {weight: path} overriding the faces (for trying other fonts on the HTML boards);
                   implies --no-unity
  --css <path>     where to write the CSS (default design/tokens.css); paths in @font-face are made relative to it
  --no-unity       skip the Unity outputs and the tokens.json contrast update (old name: --no-uss)
  --check          write nothing; exit 1 if any output would change (for tests and reviews)

usage: python3 -I gen_tokens.py [--fonts f.json] [--css out.css] [--no-unity] [--check]
"""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent                                   # design/
ART = ROOT.parent                                    # art/ashfall_interface_20261124/
WORKTREE = ART.parent.parent
GAME = WORKTREE / "unity" / "AthenHill" / "Assets" / "AthenHill"
TOKENS = ROOT / "tokens.json"
UNITY_USS = GAME / "Resources" / "Interface" / "Tokens.uss"
UNITY_CS = GAME / "Scripts" / "Interface" / "Design" / "AshfallTokens.cs"
UNITY_KIT = GAME / "Resources" / "Interface" / "Kit.uss"     # hand-written; only its marked block is generated
UNITY_FONTS = GAME / "UI" / "Fonts"
UNITY_DATA = GAME / "Resources" / "Interface"
VECTOR_COPIES = ("icons.json", "wordmark.json")
LARGER_CLASSES = (".af-larger-text", ".lattice-large-text")

changed = []
check_only = False


def write(path, text):
    path = pathlib.Path(path)
    data = text.encode("utf-8") if isinstance(text, str) else text
    if path.exists() and path.read_bytes() == data:
        return
    changed.append(str(path))
    if check_only:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print("wrote", path)


def rgb(hexs):
    h = hexs.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(c):
    r, g, b = (lin(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def over(fg, bg, alpha):
    """sRGB-space compositing (how the HTML boards blend), rounded to 8-bit."""
    return tuple(round(alpha * f + (1 - alpha) * b) for f, b in zip(fg, bg))


def enc(v):
    """Linear 0..1 to an 8-bit sRGB channel value."""
    v = min(1.0, max(0.0, v))
    s = v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return round(s * 255)


def over_linear(fg, bg, alpha):
    """Linear-light compositing (how UI Toolkit blends in this linear-colour-space project), back in 8-bit sRGB."""
    return tuple(enc(alpha * lin(f) + (1 - alpha) * lin(b)) for f, b in zip(fg, bg))


def unity_alpha(fg_hex, alpha, bg_hex):
    """The alpha that, blended in linear light over bg, gives the luminance the board's sRGB blend gives at alpha."""
    fg, bg = rgb(fg_hex), rgb(bg_hex)
    target = lum(tuple(alpha * f + (1 - alpha) * b for f, b in zip(fg, bg)))
    yb, yf = lum(bg), lum(fg)
    if abs(yb - yf) < 1e-9:
        return alpha
    return round(min(1.0, max(alpha, (yb - target) / (yb - yf))), 3)


# The alphas the Unity outputs correct (name -> (colour token, where the board alpha lives)).
BLENDED = (("panel", "backing", ("opacity", "panel")), ("panel-deep", "backing", ("opacity", "panel-deep")),
           ("cell", "backing", ("opacity", "cell")), ("raised", "backing-raised", ("opacity", "raised")),
           ("line-halo", "halo", ("line", "halo-alpha")), ("text-halo", "halo", ("glow", "halo", "alpha")))


def board_alpha(t, where):
    v = t
    for k in where:
        v = v[k]
    return v


def unity_alphas(t):
    bg = t["reference-backgrounds"][t["blending"]["match-over"]]
    return {name: unity_alpha(t["palette"][colour]["hex"], board_alpha(t, where), bg) for name, colour, where in BLENDED}


def ua(t, name):
    return unity_alphas(t)[name]


def rgba(hexs, alpha):
    r, g, b = rgb(hexs)
    return "rgba(%d, %d, %d, %s)" % (r, g, b, fmt(alpha))


def fmt(v):
    if isinstance(v, float):
        s = ("%.3f" % v).rstrip("0").rstrip(".")
        return s or "0"
    return str(v)


def px(v):
    return "%spx" % fmt(v)


def half_up(v):
    return int(v + 0.5)


def pascal(name):
    return "".join(p[:1].upper() + p[1:] for p in str(name).replace("_", "-").split("-") if p)


def face_file(t, role, weight):
    for f in t["font"]["faces"]:
        if f["role"] == role and f["weight"] == weight:
            return pathlib.Path(f["file"]).name
    raise KeyError("no face for %s %d" % (role, weight))


def default_weight(t, role):
    """The weight most type steps of a role use (ties go to the lighter one)."""
    counts = {}
    for s in t["type"]["scale"].values():
        if s["role"] == role:
            counts[s["weight"]] = counts.get(s["weight"], 0) + 1
    if not counts:
        return min(f["weight"] for f in t["font"]["faces"] if f["role"] == role)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def uss_font(t, role, weight):
    rel = os.path.relpath(UNITY_FONTS / face_file(t, role, weight), UNITY_USS.parent)
    return 'url("%s")' % rel.replace(os.sep, "/")


def type_props(t, scale=1.0):
    """Per-step properties: (name, css, uss). scale != 1 gives the Larger Text sizes (rounded to whole px)."""
    out = []
    met = t["font"]["metrics"]
    for step, s in t["type"]["scale"].items():
        size = s["size"] if scale == 1.0 else half_up(s["size"] * scale)
        out.append(("type-%s-size" % step, px(size), px(size)))
        if scale == 1.0:
            out.append(("type-%s-weight" % step, str(s["weight"]), str(s["weight"])))
            out.append(("type-%s-font" % step, None, uss_font(t, s["role"], s["weight"])))
        track = round(s["tracking"] * size, 2)
        out.append(("type-%s-tracking" % step, px(track), px(track)))
        if scale == 1.0:
            # UI Toolkit in this Unity applies letter-spacing in TextCore em/100 units (measured by the start-menu
            # track on 24 Nov 2026, not yet seen in a build): tracking 0.03 em is written 3px. Scales with the size.
            out.append(("type-%s-letter-spacing" % step, None, px(round(s["tracking"] * 100, 2))))
        # vertical placement from font metrics (no line-height: USS has none)
        out.append(("type-%s-box" % step, px(round(met["box"] * size, 2)), px(round(met["box"] * size, 2))))
        out.append(("type-%s-baseline" % step, px(round(met["ascent"] * size, 2)), px(round(met["ascent"] * size, 2))))
        out.append(("type-%s-cap-top" % step, px(round(met["cap-top"] * size, 2)), px(round(met["cap-top"] * size, 2))))
    vs = t["type"]["scale"]["value"]["size"]
    if scale != 1.0:
        vs = half_up(vs * scale)
    us = round(vs * t["type"]["unit-ratio"])
    off = round(met["ascent"] * (vs - us), 2)
    out.append(("type-unit-size", px(us), px(us)))
    out.append(("type-unit-offset", px(off), px(off)))
    return out


def props(t):
    """(name, css value, uss value) for every custom property; None leaves a property out of that file."""
    out = []
    pal = t["palette"]
    for name, c in pal.items():
        out.append(("color-" + name, c["hex"], c["hex"]))
    for name, a in t["opacity"].items():
        if name == "note":
            continue
        out.append(("alpha-" + name, fmt(a), fmt(a)))
    op = t["opacity"]
    for key, colour, alpha in (("panel", "backing", "panel"), ("panel-deep", "backing", "panel-deep"),
                               ("cell", "backing", "cell"), ("raised", "backing-raised", "raised")):
        # the game blends in linear light: USS gets the alpha that looks like the board's (tokens.json blending)
        out.append(("bg-" + key, rgba(pal[colour]["hex"], op[alpha]), rgba(pal[colour]["hex"], ua(t, key))))
    for role, info in t["font"]["roles"].items():
        fam = "'%s', '%s', sans-serif" % (info["family"], t["font"]["fallback"])
        out.append(("font-" + role, fam, uss_font(t, role, default_weight(t, role))))
    for face in t["font"]["faces"]:
        out.append(("font-%s-%d" % (face["role"], face["weight"]), None, uss_font(t, face["role"], face["weight"])))
    met = t["font"]["metrics"]
    for k in ("ascent", "descent", "cap-height", "cap-top", "box"):
        out.append(("font-metric-" + k, fmt(float(met[k])), fmt(float(met[k]))))
    out += type_props(t)
    for name, v in t["line"].items():
        if name == "note":
            continue
        if name == "halo-alpha":
            out.append(("line-" + name, fmt(v), fmt(ua(t, "line-halo"))))
            continue
        out.append(("line-" + name, px(v), px(v)))
    for name, v in t["chamfer"].items():
        if name != "note":
            out.append(("chamfer-" + name, px(v), px(v)))
    for name, v in t["space"].items():
        if name != "note":
            out.append(("space-" + name, px(v), px(v)))
    for name, v in t["size"].items():
        if name == "note":
            continue
        if isinstance(v, dict):
            for k, vv in v.items():
                if k in ("segments", "weight") or k.endswith("-alpha"):
                    out.append(("size-%s-%s" % (name, k), str(vv), str(vv)))
                elif isinstance(vv, (int, float)):
                    out.append(("size-%s-%s" % (name, k), px(vv), px(vv)))
                elif isinstance(vv, str) and vv.startswith("#"):
                    a = v.get(k + "-alpha")
                    c = rgba(vv, a) if a is not None else vv
                    out.append(("size-%s-%s" % (name, k), c, c))
                elif isinstance(vv, str) and vv in pal:
                    out.append(("size-%s-%s" % (name, k), pal[vv]["hex"], pal[vv]["hex"]))
        else:
            out.append(("size-" + name, px(v), px(v)))
    # derived element sizes (Kit.uss uses these, so the elements follow tokens.json)
    mt = t["size"]["meter"]
    seg_w = mt["segments"] * mt["segment"] + (mt["segments"] - 1) * mt["segment-gap"]
    out.append(("size-meter-segmented-width", px(seg_w), px(seg_w)))
    box = mt["thickness"] + 8   # the end tick runs 3 px above and below the bar, plus its line width
    out.append(("size-meter-line-box", px(box), px(box)))
    ww, wh = wordmark_size()
    out.append(("size-wordmark-width", px(ww), px(ww)))
    out.append(("size-wordmark-height", px(wh), px(wh)))
    for name, g in t["glow"].items():
        if isinstance(g, dict):
            alpha_u = ua(t, "text-halo") if name == "halo" else g["alpha"]
            v = "0 0 %s %s" % (px(g["blur"]), rgba(g["color"], g["alpha"]))
            vu = "0 0 %s %s" % (px(g["blur"]), rgba(g["color"], alpha_u))
            out.append(("glow-" + name, v, vu))
            # one value per variable, for USS rules that write text-shadow: 0 0 var(..-blur) var(..-color)
            out.append(("glow-%s-blur" % name, px(g["blur"]), px(g["blur"])))
            out.append(("glow-%s-color" % name, rgba(g["color"], g["alpha"]), rgba(g["color"], alpha_u)))
    m = t["motion"]
    uss_curve = m["curves-uss"]
    for name, c in m["curves"].items():
        out.append(("ease-" + name, c, uss_curve[name]))
    for name, v in m.items():
        if name in ("note", "curves", "curves-uss"):
            continue
        dur = v.get("duration", v.get("period"))
        red = v["reduced"].get("duration", v["reduced"].get("period"))
        out.append(("motion-%s" % name, "%dms" % dur, "%dms" % dur))
        out.append(("motion-%s-reduced" % name, "%dms" % red, "%dms" % red))
        out.append(("motion-%s-ease" % name, m["curves"][v["curve"]], uss_curve[v["curve"]]))
    return out


def update_contrast(t):
    refs = t["reference-backgrounds"]
    sand, hi, night = rgb(refs["sand"]), rgb(refs["sand-highlight"]), rgb(refs["night"])
    alphas = unity_alphas(t)
    t["blending"]["unity-alpha"] = {name: {"board": board_alpha(t, where), "unity": alphas[name]}
                                    for name, _, where in BLENDED}
    backing = rgb(t["palette"]["backing"]["hex"])
    panel_game = over_linear(backing, sand, alphas["panel"])
    panel_board = over(backing, sand, t["opacity"]["panel"])
    halo = rgb(t["palette"]["halo"]["hex"])
    t["blending"]["composites-over-sand"] = {
        "note": "8-bit sRGB results over reference sand: the board (sRGB blend, board alpha), the game with the board "
                "alpha (linear blend: what an uncorrected value would look like) and the game with unity-alpha.",
        "panel": {"board": "#%02X%02X%02X" % panel_board,
                  "game-uncorrected": "#%02X%02X%02X" % over_linear(backing, sand, t["opacity"]["panel"]),
                  "game": "#%02X%02X%02X" % panel_game},
        "line-halo": {"board": "#%02X%02X%02X" % over(halo, sand, t["line"]["halo-alpha"]),
                      "game-uncorrected": "#%02X%02X%02X" % over_linear(halo, sand, t["line"]["halo-alpha"]),
                      "game": "#%02X%02X%02X" % over_linear(halo, sand, alphas["line-halo"])},
    }
    for name, c in t["palette"].items():
        col = rgb(c["hex"])
        c["contrast"] = {
            "sand": round(contrast(col, sand), 2),
            "sand-highlight": round(contrast(col, hi), 2),
            "night": round(contrast(col, night), 2),
            "panel-on-sand": round(contrast(col, panel_game), 2),
            "panel-on-sand-board": round(contrast(col, panel_board), 2),
        }


def css_text(t, entries, css_path):
    lines = ["/* Generated by tools/gen_tokens.py from tokens.json. Do not edit; edit tokens.json and re-run. */", ""]
    for face in t["font"]["faces"]:
        src = pathlib.Path(face["file"])
        if not src.is_absolute():
            src = ROOT / src
        rel = os.path.relpath(src, css_path.parent)
        family = t["font"]["roles"][face["role"]]["family"]
        lines.append("@font-face { font-family: '%s'; font-weight: %d; font-style: normal; src: url('%s') format('truetype'); }"
                     % (family, face["weight"], rel))
    lines += ["", ":root {"]
    for name, css, _ in entries:
        if css is not None:
            lines.append("  --af-%s: %s;" % (name, css))
    lines.append("}")
    lines += ["", "/* Larger Text (type.larger-text-scale) */", "%s {" % ", ".join(LARGER_CLASSES)]
    for name, css, _ in type_props(t, t["type"]["larger-text-scale"]):
        if css is not None:
            lines.append("  --af-%s: %s;" % (name, css))
    lines.append("}")
    return "\n".join(lines) + "\n"


def uss_text(t, entries):
    u = ["/* Generated by art/ashfall_interface_20261124/design/tools/gen_tokens.py from design/tokens.json.",
         "   Do not edit: edit tokens.json and re-run (python3 -I gen_tokens.py). Design kit guide: design/KIT.md.",
         "   Fonts are the files in UI/Fonts; url() paths are relative to this sheet. */", "",
         ":root, .af-tokens {"]
    for name, _, val in entries:
        if val is not None:
            u.append("    --af-%s: %s;" % (name, val))
    u.append("}")
    u += ["", "/* One class per font face (role and weight), for elements that need a face without a type step. */"]
    for face in t["font"]["faces"]:
        u.append(".af-face-%s-%d { -unity-font-definition: %s; }"
                 % (face["role"], face["weight"], uss_font(t, face["role"], face["weight"])))
    sel = []
    for c in LARGER_CLASSES:
        sel += [c, "%s :root" % c, "%s .af-tokens" % c]
    u += ["", "/* Larger Text: Settings > Interface text: Larger (type.larger-text-scale x %s, whole px). Put the class on"
          % fmt(float(t["type"]["larger-text-scale"])),
          "   the panel root; lattice-large-text is the class CityHud already sets for that setting. */",
          "%s {" % ", ".join(sel)]
    for name, _, val in type_props(t, t["type"]["larger-text-scale"]):
        if val is not None:
            u.append("    --af-%s: %s;" % (name, val))
    u.append("}")
    return "\n".join(u) + "\n"


KIT_BEGIN = "/* ---- BEGIN generated by design/tools/gen_tokens.py (sizes, key cap, lettering, tones, glows): do not edit by hand ---- */"
KIT_BEGIN_OLD = "/* ---- BEGIN generated by design/tools/gen_tokens.py (lettering, tones, glows): do not edit by hand ---- */"
KIT_END = "/* ---- END generated ---- */"
LETTER_COLOUR = {"caption": "white-dim", "label": "white-dim", "body": "white", "count": "white", "data": "white",
                 "title": "white", "value": "white", "heading": "white", "display": "white"}
NOT_TEXT = ("backing", "backing-raised", "halo")
# Elements that read --af-tone through customStyle. customStyle only holds custom properties declared by rules that
# match the element itself (var() values inherit, customStyle does not), so each tone class also declares --af-tone
# on these elements below it and on itself.
TONED = (".af-drawn", ".af-keycap")


def wordmark_size():
    vb = json.loads((ROOT / "vector" / "wordmark.json").read_text())["viewBox"]
    return int(vb["width"] + 0.5), int(vb["height"] + 0.5)


def kit_block(t):
    """The generated part of Kit.uss: element sizes from tokens, the key cap, the lettering classes (one per type
    step), then tone and glow modifiers, which come after the lettering so a modifier wins over the step's default
    colour and halo. The hand-written helpers (.af-wrap ...) follow the END marker so they win too."""
    halo = t["glow"]["halo"]
    halo_shadow = "0 0 %s %s" % (px(halo["blur"]), rgba(halo["color"], ua(t, "text-halo")))
    pal = t["palette"]
    L = [KIT_BEGIN,
         "/* Element sizes from tokens.json (the meters follow size.meter; the wordmark is 1:1 with its view box, cap",
         "   height 36 px: concept 1 sets it 374 x 41, concept 2 294 x 33). Override with your own class or inline style. */",
         ".af-segment-meter { width: var(--af-size-meter-segmented-width); height: var(--af-size-meter-segment-height); flex-shrink: 0; }",
         ".af-line-meter { width: var(--af-size-meter-length); height: var(--af-size-meter-line-box); flex-shrink: 0; }",
         ".af-wordmark { width: var(--af-size-wordmark-width); height: var(--af-size-wordmark-height); flex-shrink: 0; }",
         "",
         "/* Key caps: at least %s px high (grows with Larger Text), at least %s wide, %s px side padding, the label step"
         % (fmt(t["size"]["keycap"]["height"]), fmt(t["size"]["keycap"]["min-width"]), fmt(t["size"]["keycap"]["pad-x"])),
         "   centred, white-dim outline (drawn) and letter. */",
         ".af-keycap { min-height: var(--af-size-keycap-height); min-width: var(--af-size-keycap-min-width); "
         "padding: 0 var(--af-size-keycap-pad-x); margin: 0; flex-shrink: 0; font-size: var(--af-type-label-size); "
         "-unity-font-definition: var(--af-type-label-font); -unity-font-style: normal; -unity-text-align: middle-center; "
         "white-space: nowrap; color: var(--af-color-white-dim); --af-tone: %s; text-shadow: %s; }"
         % (pal["white-dim"]["hex"], halo_shadow),
         "",
         "/* Lettering: one class per type step (design/tokens.json type.scale). Sizes and faces come from Tokens.uss,",
         "   so Larger Text applies; every step has the dark halo (ARCHITECTURE 4.2) and does not wrap. */"]
    for step, s in t["type"]["scale"].items():
        L.append(".af-%s { font-size: var(--af-type-%s-size); -unity-font-definition: var(--af-type-%s-font); "
                 "-unity-font-style: normal; letter-spacing: var(--af-type-%s-letter-spacing); color: var(--af-color-%s); "
                 "text-shadow: %s; white-space: nowrap; margin: 0; padding: 0; }"
                 % (step, step, step, step, LETTER_COLOUR.get(step, "white"), halo_shadow))
    tones = [(n, c) for n, c in pal.items() if n not in NOT_TEXT]
    L += ["", "/* Tones: text colour, and --af-tone for the drawn elements (icons, frames, meters, key caps)."]
    L += ["   Below an ancestor with the class, then on the element itself (later, so its own class wins). Nested tone",
          "   classes on two ancestors: the one written later here wins, not the nearer one; set tone on the element. */"]
    for name, c in tones:
        L.append(".af-tone-%s { color: var(--af-color-%s); --af-tone: %s; }" % (name, name, c["hex"]))
    for name, c in tones:
        L.append("%s { --af-tone: %s; }" % (", ".join(".af-tone-%s %s" % (name, e) for e in TONED), c["hex"]))
    for name, c in tones:
        L.append("%s { --af-tone: %s; }" % (", ".join("%s.af-tone-%s" % (e, name) for e in TONED), c["hex"]))
    L += ["", "/* Glows: one text-shadow each. Panel text takes a coloured glow; text over the scene keeps the halo. */"]
    for name, g in t["glow"].items():
        if not isinstance(g, dict):
            continue
        cls = "af-halo" if name == "halo" else "af-glow-" + name.replace("text-", "")
        alpha = ua(t, "text-halo") if name == "halo" else g["alpha"]
        L.append(".%s { text-shadow: 0 0 %s %s; }" % (cls, px(g["blur"]), rgba(g["color"], alpha)))
    L.append(KIT_END)
    return "\n".join(L)


def kit_text(t, current):
    """Kit.uss with its generated block replaced (or None when the file or its markers are missing)."""
    if current is None or KIT_END not in current:
        return None
    begin = KIT_BEGIN if KIT_BEGIN in current else KIT_BEGIN_OLD if KIT_BEGIN_OLD in current else None
    if begin is None:
        return None
    head, rest = current.split(begin, 1)
    _, tail = rest.split(KIT_END, 1)
    return head + kit_block(t) + tail


def cs_float(v):
    s = repr(float(v))
    if s.endswith(".0"):
        s = s[:-2]
    return s + "f"


def cs_color(hexs, alpha=1.0):
    r, g, b = rgb(hexs)
    if alpha == 1.0:
        return "Hex(0x%02X%02X%02X)" % (r, g, b)
    return "Hex(0x%02X%02X%02X,%s)" % (r, g, b, cs_float(alpha))


def cs_curve(spec):
    if spec == "linear":
        return "new Vector4(0f,0f,1f,1f)"
    nums = spec[spec.index("(") + 1:spec.index(")")].split(",")
    return "new Vector4(%s)" % ",".join(cs_float(float(n)) for n in nums)


def cs_text(t):
    pal, op = t["palette"], t["opacity"]
    L = ["// <auto-generated>",
         "// Generated by art/ashfall_interface_20261124/design/tools/gen_tokens.py from design/tokens.json. Do not edit:",
         "// edit tokens.json and re-run the generator. Usage: art/ashfall_interface_20261124/design/KIT.md.",
         "// </auto-generated>",
         "using UnityEngine;",
         "",
         "namespace AthenHill",
         "{",
         " /// The Ashfall interface design tokens for drawing code, the same values Tokens.uss gives USS (lengths in px at",
         " /// 1920 x 1080 panel units, durations in seconds, colours as Color). Alpha holds the board opacities; for",
         " /// backings use Backing (corrected for the game's linear blending).",
         " public static class AshfallTokens",
         " {",
         "  public const int Version=%d;" % t["meta"]["version"],
         "  static Color Hex(uint rgb,float a=1f)=>new Color(((rgb>>16)&255)/255f,((rgb>>8)&255)/255f,(rgb&255)/255f,a);",
         "",
         "  /// Palette (tokens.json palette). Name lookups take the token name, for example \"cyan-bright\".",
         "  public static class Palette",
         "  {"]
    for name, c in pal.items():
        L.append("   public static readonly Color %s=%s;" % (pascal(name), cs_color(c["hex"])))
    L.append("   public static readonly string[] Names={%s};" % ",".join('"%s"' % n for n in pal))
    L.append("   public static bool TryGet(string name,out Color colour)")
    L.append("   {")
    L.append("    switch(name)")
    L.append("    {")
    for name in pal:
        L.append("     case \"%s\":colour=%s;return true;" % (name, pascal(name)))
    L.append("     default:colour=default;return false;")
    L.append("    }")
    L.append("   }")
    L.append("  }")
    L += ["", "  /// Opacities (tokens.json opacity).", "  public static class Alpha", "  {"]
    for name, a in op.items():
        if name != "note":
            L.append("   public const float %s=%s;" % (pascal(name), cs_float(a)))
    L.append("  }")
    L += ["", "  /// The backing colours with their opacity applied (bg-* in USS), at the alpha that looks like the board's",
          "  /// under the game's linear blending (tokens.json blending.unity-alpha). Tone specs \"bg-panel\" ... name them.",
          "  public static class Backing", "  {"]
    for key, colour, alpha in (("panel", "backing", "panel"), ("panel-deep", "backing", "panel-deep"),
                               ("cell", "backing", "cell"), ("raised", "backing-raised", "raised")):
        L.append("   public static readonly Color %s=%s;" % (pascal(key), cs_color(pal[colour]["hex"], ua(t, key))))
    L.append("   public static bool TryGet(string name,out Color colour)")
    L.append("   {")
    L.append("    switch(name)")
    L.append("    {")
    for key in ("panel", "panel-deep", "cell", "raised"):
        L.append("     case \"bg-%s\":colour=%s;return true;" % (key, pascal(key)))
    L.append("     default:colour=default;return false;")
    L.append("    }")
    L.append("   }")
    L.append("  }")
    met = t["font"]["metrics"]
    L += ["", "  /// Vertical font metrics in em (identical in every face).", "  public static class FontMetrics", "  {"]
    for k in ("ascent", "descent", "cap-height", "x-height", "cap-top", "box"):
        L.append("   public const float %s=%s;" % (pascal(k), cs_float(met[k])))
    L.append("  }")
    sc = t["type"]["scale"]
    L += ["", "  /// Type steps: size in px, weight, tracking in em. LargerTextScale multiplies sizes for Larger Text.",
          "  public static class Type", "  {"]
    L.append("   public const float MinSize=%s,UnitRatio=%s,LargerTextScale=%s;" % (
        cs_float(t["type"]["min-size"]), cs_float(t["type"]["unit-ratio"]), cs_float(t["type"]["larger-text-scale"])))
    for step, s in sc.items():
        L.append("   public const float %sSize=%s,%sTracking=%s; public const int %sWeight=%d;" % (
            pascal(step), cs_float(s["size"]), pascal(step), cs_float(s["tracking"]), pascal(step), s["weight"]))
    L.append("   public static readonly string[] Steps={%s};" % ",".join('"%s"' % s for s in sc))
    L.append("   /// Size in px of a step by name (caption, label, ...), or 0 for an unknown name.")
    L.append("   public static float Size(string step)")
    L.append("   {")
    L.append("    switch(step)")
    L.append("    {")
    for step in sc:
        L.append("     case \"%s\":return %sSize;" % (step, pascal(step)))
    L.append("     default:return 0f;")
    L.append("    }")
    L.append("   }")
    L.append("   /// Size of a step under Larger Text, rounded to whole px as Tokens.uss writes it.")
    L.append("   public static float LargerSize(string step)=>Mathf.Floor(Size(step)*LargerTextScale+.5f);")
    L.append("  }")
    L += ["", "  /// Line weights in px; HaloExtra is added to a line's width for its dark under-stroke (HaloAlpha: the game's",
          "  /// linear-blending equivalent of the board's HaloAlphaBoard, tokens.json blending). Plate: plate frames over",
          "  /// the scene and the compass baseline (2.3 px).",
          "  public static class Line", "  {"]
    for name, v in t["line"].items():
        if name == "note":
            continue
        if name == "halo-alpha":
            L.append("   public const float HaloAlpha=%s,HaloAlphaBoard=%s;" % (cs_float(ua(t, "line-halo")), cs_float(v)))
            continue
        L.append("   public const float %s=%s;" % (pascal(name), cs_float(v)))
    L.append("  }")
    L += ["", "  /// 45-degree corner cuts, by the length of the cut along each edge, in px.", "  public static class Chamfer",
          "  {"]
    for name, v in t["chamfer"].items():
        if name != "note":
            L.append("   public const float %s=%s;" % (pascal(name), cs_float(v)))
    L.append("  }")
    L += ["", "  /// Spacing scale in px (space-0 .. space-10).", "  public static class Space", "  {"]
    for name, v in t["space"].items():
        if name != "note":
            L.append("   public const float S%s=%s;" % (name, cs_float(v)))
    L.append("  }")
    L += ["", "  /// Component sizes in px.", "  public static class Size", "  {"]
    for name, v in t["size"].items():
        if name == "note":
            continue
        if isinstance(v, dict):
            for k, vv in v.items():
                field = pascal(name) + pascal(k)
                if k in ("segments",):
                    L.append("   public const int %s=%d;" % (field, vv))
                elif k == "weight":
                    L.append("   public const int %s=%d;" % (field, vv))
                elif k.endswith("-alpha"):
                    continue
                elif isinstance(vv, (int, float)):
                    L.append("   public const float %s=%s;" % (field, cs_float(vv)))
                elif isinstance(vv, str) and vv.startswith("#"):
                    L.append("   public static readonly Color %s=%s;" % (field, cs_color(vv, v.get(k + "-alpha", 1.0))))
                elif isinstance(vv, str) and vv in pal:
                    L.append("   public static readonly Color %s=Palette.%s;" % (field, pascal(vv)))
        else:
            L.append("   public const float %s=%s;" % (pascal(name), cs_float(v)))
    L.append("  }")
    L += ["", "  /// Text glows: blur in px and the colour with its alpha.", "  public static class Glow", "  {"]
    for name, g in t["glow"].items():
        if isinstance(g, dict):
            alpha = ua(t, "text-halo") if name == "halo" else g["alpha"]
            L.append("   public const float %sBlur=%s; public static readonly Color %sColor=%s;" % (
                pascal(name), cs_float(g["blur"]), pascal(name), cs_color(g["color"], alpha)))
    L.append("  }")
    m = t["motion"]
    L += ["", "  /// Easing curves as cubic-bezier control points (x1, y1, x2, y2).", "  public static class Curves", "  {"]
    for name, c in m["curves"].items():
        L.append("   public static readonly Vector4 %s=%s;" % (pascal(name), cs_curve(c)))
    L.append("  }")
    L += ["", "  /// Motion tokens: seconds, the Reduced Motion seconds, the curve and (pulses) the repeat count.",
          "  public static class Motion", "  {"]
    for name, v in m.items():
        if name in ("note", "curves", "curves-uss"):
            continue
        dur = v.get("duration", v.get("period")) / 1000.0
        red = v["reduced"].get("duration", v["reduced"].get("period")) / 1000.0
        L.append("   public static readonly MotionToken %s=new MotionToken(\"%s\",%s,%s,Curves.%s,%d);" % (
            pascal(name), name, cs_float(dur), cs_float(red), pascal(v["curve"]), v.get("repeat", 1)))
    L.append("  }")
    L += [" }", "}"]
    return "\n".join(L) + "\n"


def copy_fonts(t):
    """Fonts live once, in UI/Fonts. Copy a face that is missing; never overwrite one that differs (report it)."""
    problems = []
    for face in t["font"]["faces"]:
        src = ROOT / face["file"]
        dst = UNITY_FONTS / src.name
        if not dst.exists():
            write(dst, src.read_bytes())
        elif src.exists() and dst.read_bytes() != src.read_bytes():
            problems.append("%s differs from %s (not overwritten)" % (dst, src))
    for p in problems:
        print("warning:", p, file=sys.stderr)


def main():
    global check_only
    args = sys.argv[1:]
    t = json.loads(TOKENS.read_text())
    css_path = ROOT / "tokens.css"
    unity = True
    if "--fonts" in args:
        i = args.index("--fonts")
        override = json.loads(pathlib.Path(args[i + 1]).read_text())
        t["font"]["faces"] = [{"role": r, "weight": int(w), "file": str(pathlib.Path(p).resolve())}
                              for r, ws in override.items() for w, p in ws.items()]
        unity = False
    if "--css" in args:
        css_path = pathlib.Path(args[args.index("--css") + 1]).resolve()
    if "--no-uss" in args or "--no-unity" in args:
        unity = False
    check_only = "--check" in args

    if unity:
        update_contrast(t)
        write(TOKENS, json.dumps(t, indent=2, ensure_ascii=False) + "\n")

    entries = props(t)
    write(css_path, css_text(t, entries, css_path))

    if unity:
        write(UNITY_USS, uss_text(t, entries))
        write(UNITY_CS, cs_text(t))
        for name in VECTOR_COPIES:
            write(UNITY_DATA / name, (ROOT / "vector" / name).read_bytes())
        kit = kit_text(t, UNITY_KIT.read_text() if UNITY_KIT.exists() else None)
        if kit is None:
            print("warning: %s or its generated-block markers are missing; lettering classes not written" % UNITY_KIT,
                  file=sys.stderr)
        else:
            write(UNITY_KIT, kit)
        copy_fonts(t)

    if check_only:
        for c in changed:
            print("would change", c)
        sys.exit(1 if changed else 0)
    if not changed:
        print("up to date")


if __name__ == "__main__":
    main()
