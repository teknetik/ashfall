"""Write every conversation board as HTML (html/), render each with boards/tools/shoot.sh (one at a time), and make
the 1280 x 720 checks. Contact sheets: make_sheets.py.

Every string on a board is copied from the game's data or code; the source of each is in SPEC.md (content tables).
Usage: python3 -I build_boards.py [board-id ...]      (no ids: all boards)
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

AREA = Path(__file__).resolve().parent.parent
HTML = AREA / "html"
PNG = AREA / "png"
CHECK = AREA / "check"
for d in (HTML, PNG, CHECK):
    d.mkdir(exist_ok=True)
SHOOT = AREA.parent / "tools" / "shoot.sh"
CSS = (AREA / "conversation.css").read_text(encoding="utf-8")
ICONS = json.loads((AREA.parent.parent / "design" / "vector" / "icons.json").read_text(encoding="utf-8"))
UIART = "../../../../../unity/AthenHill/Assets/AthenHill/UI/Art/"   # from html/ to the game's item pictures

TONES = {"cyan": "#8CE6EC", "cyan-bright": "#CFFBFF", "cyan-dim": "#3F7C83", "white": "#EEF2EC", "white-dim": "#C8DCDF",
         "grey": "#A2B1B3", "amber": "#F2AA45", "amber-text": "#F4CF8E", "mint": "#6CD9BF", "red": "#F2584C"}
HALO = "rgba(2,8,9,0.6)"


def esc(s):
    return html.escape(s, quote=True)


def icon(name, tone="cyan", halo=True, cls="icon"):
    """AshfallIcon stand-in: the icons.json paths as inline SVG (24-unit view box, kit line weight)."""
    spec = ICONS[name]
    col = TONES.get(tone, tone)
    parts = []
    for p in spec["paths"]:
        if p["mode"] == "stroke":
            if halo:
                parts.append(f'<path d="{p["d"]}" fill="none" stroke="{HALO}" stroke-width="{p["width"] + 2}" stroke-linecap="square" stroke-linejoin="miter"/>')
            parts.append(f'<path d="{p["d"]}" fill="none" stroke="{col}" stroke-width="{p["width"]}" stroke-linecap="square" stroke-linejoin="miter"/>')
        else:
            if halo:
                parts.append(f'<path d="{p["d"]}" fill="none" stroke="{HALO}" stroke-width="2"/>')
            parts.append(f'<path d="{p["d"]}" fill="{col}" fill-rule="evenodd"/>')
    vb = spec["viewBox"]
    return f'<svg class="{cls}" viewBox="0 0 {vb} {vb}">' + "".join(parts) + "</svg>"


def ocular_diamond(tone="cyan", inner=True, cls=""):
    """OcularDiamond stand-in (OcularMarks.cs:207): outline diamond, filled inner diamond unless inner is off."""
    col = TONES[tone]
    core = f'<path d="M6 3.8 L8.2 6 L6 8.2 L3.8 6 Z" fill="{col}"/>' if inner else ""
    c = f' class="{cls}"' if cls else ""
    return (f'<svg{c} viewBox="0 0 12 12">'
            f'<path d="M6 0.8 L11.2 6 L6 11.2 L0.8 6 Z" fill="none" stroke="{HALO}" stroke-width="3"/>'
            f'<path class="m" d="M6 0.8 L11.2 6 L6 11.2 L0.8 6 Z" fill="none" stroke="{col}" stroke-width="1.4"/>{core}</svg>')


def bracket(length=8, weight=1, cls=""):
    """Bracket stand-in (halo on): four corner strokes on the border box, each over a dark under-stroke 2 px wider at the
    kit's line-halo alpha. Reply focus: length 8, line 1, cyan. The close hint's focus: length 6, line 1.5, cyan-bright
    (class "hint"). The tone comes from CSS (--br-tone) so a state can change it."""
    o, L = weight / 2, length
    paths = {"b-tl": f"M{o},{L} L{o},{o} L{L},{o}", "b-tr": f"M0,{o} L{L - o},{o} L{L - o},{L}",
             "b-bl": f"M{o},0 L{o},{L - o} L{L},{L - o}", "b-br": f"M0,{L - o} L{L - o},{L - o} L{L - o},0"}
    svgs = "".join(f'<svg class="{k}" width="{L}" height="{L}" viewBox="0 0 {L} {L}">'
                   f'<path d="{d}" fill="none" stroke="{HALO}" stroke-width="{weight + 2}" stroke-linecap="square"/>'
                   f'<path class="ln" d="{d}" fill="none" stroke-width="{weight}" stroke-linecap="square"/></svg>'
                   for k, d in paths.items())
    return f'<div class="cv-bracket{" " + cls if cls else ""}">{svgs}</div>'


def keycap(t):
    return f'<span class="keycap halo">{esc(t)}</span>'


# The home the lease_home reply leases: WardHome.displayName (Scripts/Home/WardHome.cs:11, serialized
# "Container home" in Prefabs/WardBuildings/WallHomeP.prefab:1164; the scene does not override it), read through
# GameSession.Home (GameSession.cs:369). Round 3: the kit's `home` icon alone draws 12 x 8 px at 16 and did not read.
HOME_NAME = "Container home"


# reply tags by DialogueChoice.action (NpcDefinition.cs:5-8)
def tag(kind, words="", short=None):
    if not kind:
        return ""
    if kind == "lease_home":
        if short:   # the purse is short of WardHome.leasePrice: the shape changes as well as the colour
            return (f'<span class="cv-tag short">{icon("warning", "amber-text")}'
                    f'<span class="cv-tag-text halo">{esc(short.upper())}</span></span>')
        words = words or HOME_NAME
    ic = {"shop": "trade", "fabricator": "bench", "close": "close", "lease_home": "home"}[kind]
    tone = "white-dim" if kind == "close" else "cyan"
    return f'<span class="cv-tag">{icon(ic, tone)}<span class="cv-tag-text halo">{esc(words.upper())}</span></span>'


def reply(i, label, kind="", words="", state="", short=None):
    return (f'<div class="cv-reply {state}" id="choice{i}">{ocular_diamond("cyan-dim", False, "cv-mark")}<div class="cv-bar"></div>'
            f'{bracket()}<span class="cv-reply-label halo">{esc(label)}</span>{tag(kind, words, short)}</div>')


def voice_el(voice):
    if voice is None:
        return ""
    fin = voice == "finished"
    pct = 100 if fin else voice * 100
    return (f'<span class="cv-voice{" finished" if fin else ""}">{icon("speaker", "cyan")}<span class="cv-voice-track">'
            f'<span class="cv-voice-fill" style="width:{pct:.0f}%"></span></span></span>')


def hints(close_state=""):
    """RULES 1: the game's order (CityHud.cs:377 "Tab · Select  Enter · Confirm"), the way out (#close) last."""
    return ('<div class="cv-hints">'
            f'<span class="cv-hint first">{keycap("Tab")}<span class="cv-hint-word halo">Select</span></span>'
            f'<span class="cv-hint">{keycap("Enter")}<span class="cv-hint-word halo">Confirm</span></span>'
            f'<span class="cv-hint button {close_state}" id="close">{keycap("Esc")}<span class="cv-hint-word halo">Close</span>'
            f'{bracket(6, 1.5, "hint")}</span></div>')


def convo(name, sub, text, replies, notice=None, voice=None, show_hints=True, close_state=""):
    """The conversation block: plate, line, replies, notice, key hints (close is the third hint)."""
    rs = "".join(reply(i, *r) for i, r in enumerate(replies))
    n = ""
    if notice:
        kind, t = notice
        ic = icon("warning", "amber") if kind == "refused" else icon("info", "cyan")
        n = f'<div id="modal-notice" class="{kind}">{ic}<span class="t halo">{esc(t)}</span></div>'
    return ('<div id="modal"><div class="cv-falloff"></div>'
            f'<div class="modal-heading"><div class="modal-emblem">{ocular_diamond("cyan")}</div>'
            f'<span id="modal-title" class="halo">{esc(name.upper())}</span><span class="cv-sep halo">//</span>'
            f'<span id="modal-subtitle" class="halo">{esc(sub)}</span>{voice_el(voice)}</div>'
            f'<div id="dialogue-panel"><div id="dialogue-line"><div id="dialogue-text" class="halo">{esc(text)}</div></div>'
            f'<div id="dialogue-responses" class="cv-responses"><span class="response-heading">YOUR RESPONSE</span>{rs}</div></div>'
            f'{n}{hints(close_state) if show_hints else ""}</div>')


def bark(name, text, side=None):
    """The shared #bark-caption tree (RULES 5): bark-falloff, bark-plate, bark-head (bark-chevron, #bark-speaker,
    bark-chevron), #bark-text. Only the chevron on the speaker's side is drawn (the other is display none)."""
    left = icon("back", "amber-text", cls="icon bark-chevron") if side == "left" else ""
    right = icon("forward", "amber-text", cls="icon bark-chevron") if side == "right" else ""
    return ('<div id="bark-caption" class="bark-caption"><div class="bark-falloff"></div><div class="bark-plate"></div>'
            f'<div id="bark-head" class="bark-head-el">{left}<span id="bark-speaker" class="halo">{esc(name.upper())}</span>{right}</div>'
            f'<div id="bark-text" class="bark-text-el halo">{esc(text)}</div></div>')


def compass(heading_letter="W"):
    """Ocular HUD context: the compass tape (TickRuler 37.5 px per 15 degrees) with its letters."""
    order = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    c = order.index(heading_letter)
    ticks = []
    for k in range(-8, 9):
        x = 320 + k * 37.5
        h = 14 if k % 3 == 0 else 8
        ticks.append(f'<line x1="{x}" y1="{44 - h}" x2="{x}" y2="44" stroke="{HALO}" stroke-width="3.5"/>'
                     f'<line x1="{x}" y1="{44 - h}" x2="{x}" y2="44" stroke="#80A8A9" stroke-width="1.5"/>')
    letters = []
    for k in range(-2, 3):
        name = order[(c + k) % 8]
        x = 320 + k * 112.5
        letters.append(f'<span class="ctx-letter halo{" major" if len(name) == 1 else ""}" style="left:{x}px">{name}</span>')
    svg = (f'<svg width="640" height="60" style="position:absolute;left:0;top:0">'
           f'<line x1="20" y1="44" x2="620" y2="44" stroke="{HALO}" stroke-width="4.3"/>'
           f'<line x1="20" y1="44" x2="620" y2="44" stroke="#57858A" stroke-width="2.3"/>' + "".join(ticks) +
           f'<path d="M314 50 L320 56 L326 50 Z" fill="#CFFBFF"/></svg>')
    return f'<div class="ctx ctx-compass">{svg}{"".join(letters)}</div>'


def frame_lines():
    pts = "455,8 585,8 630,46 1290,46 1335,8 1465,8"
    return (f'<svg class="ctx" width="1920" height="60" style="position:absolute;left:0;top:0">'
            f'<polyline points="{pts}" fill="none" stroke="{HALO}" stroke-width="3.5"/>'
            f'<polyline points="{pts}" fill="none" stroke="#3F7C83" stroke-width="1.5"/></svg>')


def hotbar():
    """Ocular HUD context: the ten slots as teaser 12 shows them (Rifle, Pistol, Medkit x3, Nano Recharge Cell x3)."""
    slots = [("1", "rifle.png", "RIFLE", ""), ("2", "pistol.png", "PISTOL", ""), ("3", "medkit.png", "", "3"),
             ("4", "nano-cell.png", "", "3")] + [(str(n % 10), "", "", "") for n in range(5, 11)]
    out = []
    for n, img, lab, cnt in slots:
        inner = f'<span class="n halo">{n}</span>'
        if img:
            inner += f'<img src="{UIART}{img}">'
        if lab:
            inner += f'<span class="lab halo">{lab}</span>'
        if cnt:
            inner += f'<span class="cnt halo">{cnt}</span>'
        out.append(f'<div class="ctx-slot">{inner}</div>')
    line = (f'<svg width="1920" height="20" style="position:absolute;left:-612px;top:68px">'
            f'<polyline points="590,2 1330,2" fill="none" stroke="{HALO}" stroke-width="3.5"/>'
            f'<polyline points="590,2 1330,2" fill="none" stroke="#3F7C83" stroke-width="1.5"/>'
            f'<line x1="940" y1="2" x2="980" y2="2" stroke="#8CE6EC" stroke-width="3"/></svg>')
    return f'<div class="ctx ctx-hotbar">{"".join(out)}{line}</div>'


def mission():
    t = "Find the dead scavenger’s camp in the Outer Berms…"
    return f'<div class="ctx ctx-mission">{icon("objective", "amber")}<span class="t halo" style="margin-left:8px">{esc(t)}</span></div>'


def quiet_hud(letter="W"):
    return frame_lines() + compass(letter) + mission() + hotbar()


CURSOR = ('<svg class="cursor" style="left:{x}px;top:{y}px" viewBox="0 0 22 30">'
          '<path d="M2 2 L2 24 L8 18.5 L12 27.5 L15.5 26 L11.5 17 L19 17 Z" fill="#fff" stroke="#000" stroke-width="1.6" stroke-linejoin="round"/></svg>')

# Stand-in for code that measures text (TextElement.MeasureTextSize): the reply column takes the widest row (min 420,
# max 640; 760 with Larger Text or small-window). The bark caption (RULES 5): w = the widest line of #bark-text in the
# size the current look uses; bark-falloff left and right = (760 - w) / 2 - 200; bark-plate width = min(w + 64, 760),
# centred, and the plate's CutFrame (cut 8, line 1, amber-dim/0.7, fill bg-panel) drawn at that size.
MEASURE_JS = r"""<script>
document.fonts.ready.then(() => {
  for (const col of document.querySelectorAll('.cv-responses')) {
    const f = col.closest('.scope') || col.closest('#frame');
    const big = f.classList.contains('larger') || f.classList.contains('small-window');
    col.style.width = '4000px';
    let w = 0;
    for (const row of col.querySelectorAll('.cv-reply')) {
      const r = row.getBoundingClientRect(), last = row.lastElementChild.getBoundingClientRect();
      w = Math.max(w, last.right - r.left + 16);
    }
    col.style.width = Math.min(big ? 760 : 640, Math.max(420, Math.ceil(w))) + 'px';
  }
  for (const cap of document.querySelectorAll('.bark-caption')) {
    const t = cap.querySelector('.bark-text-el'), rg = document.createRange(); rg.selectNodeContents(t);
    let w = 0; for (const q of rg.getClientRects()) w = Math.max(w, q.width);
    w = Math.ceil(w);
    const side = Math.round((760 - w) / 2 - 200);
    const fo = cap.querySelector('.bark-falloff'); fo.style.left = side + 'px'; fo.style.right = side + 'px';
    const pl = cap.querySelector('.bark-plate');
    if (getComputedStyle(pl).display !== 'none') {
      const pw = Math.min(w + 64, 760), ph = Math.round(cap.getBoundingClientRect().height);
      pl.style.left = ((760 - pw) / 2) + 'px'; pl.style.width = pw + 'px';
      const d = `M8.5,0.5 L${pw - 8.5},0.5 L${pw - 0.5},8.5 L${pw - 0.5},${ph - 8.5} L${pw - 8.5},${ph - 0.5} L8.5,${ph - 0.5} L0.5,${ph - 8.5} L0.5,8.5 Z`;
      pl.innerHTML = `<svg width="${pw}" height="${ph}" viewBox="0 0 ${pw} ${ph}"><path d="${d}" fill="#061416" fill-opacity="0.84"/>` +
                     `<path d="${d}" fill="none" stroke="#9A6E3C" stroke-opacity="0.7" stroke-width="1"/></svg>`;
      cap.dataset.plate = pw + ' x ' + ph;
    }
    cap.dataset.line = w;
  }
});
</script>"""


def page(title, body, bg=None, classes="", note=None, extra_js=""):
    b = f'<div class="layer bg" style="background-image:url(\'../work/{bg}.png\')"></div>' if bg else ""
    nt = f'<div class="board-note">{esc(note)}</div>' if note else ""
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<title>{esc(title)}</title><link rel="stylesheet" href="../conversation.css"></head>'
            f'<body><div id="frame" class="{classes}">{b}{body}{nt}</div>{MEASURE_JS}{extra_js}</body></html>')


def lower(content):
    return f'<div class="layer" id="shade">{content}</div>'


# ------------------------------------------------------------------------------------------------ the dialogue data
LINN_AGAIN = "Still breathing? Good. Sit. Old women and old cities both like to be asked about themselves."
OSSA_LONG = ("The relay knoll is west along the trail, past the waystation; two gunner droids nest on it with a worker. "
             "Their lasers walk before they fire, so move off the line and shoot the optic. The receiver is on the gunner's "
             "rack. Brann builds the rest. Train Rifle in your pack, equip it in your loadout, and draw it from your hotbar out here.")
OSSA_RANGE = ("Draw with 2. Left mouse fires, and so does F; hold right mouse to steady your aim. Knock down all three plates. "
              "Watch for the loose drone on the service road afterward. If you get hurt, break contact. Vitality recovers and "
              "nano refills when you stop firing.")
BRANN_GREET = "Salvage. I buy what comes back over the Berms, strip it, and sell the parts that still work. What do you need?"
LINN_HOUSING = ("There's a red container on the south wall, behind the Nanofab yard. The family left with a Karaveen caravan and "
                "made the bunk before they went. That's how you know they won't be back. Forty credits, and I write your name on "
                "the roll. In Ward that's worth more than the key. It means somebody counts you.")
LINN_LETTER = ("Nadje sent you? That seal... Ysolde's. We walked the southern loop together when I still had knees for it. "
               "The caravans remember everyone who ever shared their water. Go on now; some letters are read alone.")
LINN_BERMS = ("The Outer Berms. Factories to the horizon, once. Now it's their bones, and whatever still walks about inside them. "
              "There are secrets under that scrap. Few go looking, and fewer come home. So don't go out in just a shirt. Talk to "
              "Torr at Repairs. He can show you how to make a vest from salvage.")
MIRA_GREET = ("Welcome to Basic General. Fresh seals on the flasks, checked packs in the medkits. I can buy that scrap coil "
              "if you need a few credits.")
PELL_GREET = ("Goods only, before you ask. Canisters up from the Tube, tallied, weighed, carted. Nobody rides a goods node and "
              "lives to complain about it. What came up today is on the slate.")
DARO_GREET = "I'm with the Karaveen. I haul the loads that have to go where the Tube doesn't."

HOUSING_REPLIES = [("I'll take the lease (40 credits).", "lease_home", "", "focused"), ("Not yet. I'll come back.", "close", "Close")]
HOUSING_SHORT = [("I'll take the lease (40 credits).", "lease_home", "", "focused", "Need 15 more"),
                 ("Not yet. I'll come back.", "close", "Close")]
REFUSED = ("refused", "The lease is 40 credits. You need 15 more.")
BRANN_REPLIES = [("Show me what you trade.", "shop", "Salvage"), ("Let me use the bench.", "fabricator", "Salvage workbench"), ("Who are you?",)]
OSSA_RANGE_REPLIES = [("Where was the locker?", "", "", "focused"), ("I'm ready.", "close", "Close")]

BOARDS = {}

BOARDS["c01-short-day"] = page("Conversation: short exchange, day", lower(convo(
    "Linn", "Elder of the hill", LINN_AGAIN,
    [("Tell me about Ward.", "", "", "focused"),
     ("Is there anywhere in Ward I could stay?",),
     ("Just passing, Linn.", "close", "Close")], voice=0.35)), "bg-linn-1300")

BOARDS["c02-long-day"] = page("Conversation: longest line, day", lower(convo(
    "Warden Ossa", "West Gate watch · Long arm", OSSA_LONG,
    [("Remind me of the controls.", "", "", "focused"), ("On my way.", "close", "Close")], voice=0.15)), "bg-ossa-1300")

BOARDS["c03-replies-dusk"] = page("Conversation: three replies, counter and bench, pointer, 20:30", lower(convo(
    "Brann", "Salvage dealer · Salvage", BRANN_GREET,
    [BRANN_REPLIES[0] + ("focused",), BRANN_REPLIES[1] + ("hover",), BRANN_REPLIES[2]], voice=0.55)) + CURSOR.format(x=1144, y=930),
    "bg-brann-2030", "night")
# Round 3: the pointer covered the bench tag's lettering (it sat at 1012, 934). It now rests in the hovered row's free
# right end, clear of the tag (measured with tools/measure_rows.py: normal row 750-1170, tag ends 1133; small-window row
# 721-1199, tag ends 1182), so the small-window variant moves it as well.
SMALL_SUBS = {"c03-replies-dusk": [("left:1144px;top:930px", "left:1186px;top:912px")]}

BOARDS["c04-lease-day"] = page("Conversation: the housing lease offer, day", lower(convo(
    "Linn", "Elder of the hill · The housing roll", LINN_HOUSING, HOUSING_REPLIES, voice=0.4)), "bg-linn-1300")

BOARDS["c05-lease-refused-day"] = page("Conversation: lease refused (25 cr), day", lower(convo(
    "Linn", "Elder of the hill · The housing roll", LINN_HOUSING, HOUSING_SHORT, notice=REFUSED, voice=0.62)), "bg-linn-1300")

BOARDS["c06-handin-day"] = page("Conversation: errand handed in, reward notice, day", lower(convo(
    "Linn", "Elder of the hill · Word from the Karaveen", LINN_LETTER,
    [("I'll leave you to it.", "close", "Close", "focused")],
    notice=("info", "Reward: 20 credits."), voice=0.2)), "bg-linn-1300",
    note="The errand's radio line arrives in this same frame (FieldOrders.cs:166):\n"
         "  LINN · RADIO  A Karaveen seal. I haven't seen one of these in years. ...\n"
         "New rule: #radio stays hidden while in Dialogue. The line waits (RadioQueue's clock\n"
         "only runs in Play) and shows at the top centre, for its full time, when this closes.")

BOARDS["c07-eyeline-standin"] = page("Conversation: eye-line shot standing in for the Centred first-person case, first-visit gift", lower(convo(
    "Mira", "Basic General", MIRA_GREET,
    [("Show me your stock.", "shop", "Basic General", "focused"),
     ("Just looking. Thanks, Mira.", "close", "Close")],
    notice=("info", "Mira gives you 2 × Field Bandage."), voice=0.3)), "bg-mira-eyeline",
    note="LowerThird eye-line shot (HudPresentation.cs:24-25) standing in for the Centred\n"
         "first-person case: the block is drawn the same in both layouts. No first-person\n"
         "capture without the old window exists on disk.")

BOARDS["c08-capacity-four"] = page("Layout check: four replies (MaxChoices)", lower(convo(
    "Pell", "Node 07 tally clerk · Node 07 dock", PELL_GREET,
    [("Any word from the south road?", "", "", "focused"), ("What of the shipment?",),
     ("Can you check this freight mark?",), ("What comes up the Tube?",)], voice=0.5)), "bg-hill-night", "night",
    note="LAYOUT CHECK - four replies (GameSession.MaxChoices).\nPell's greeting as authored; not a reachable story state.\nBackdrop has no speaker in it.")

BOARDS["c09-larger-day"] = page("Conversation: Larger Text, longest line, day", lower(convo(
    "Warden Ossa", "West Gate watch · Long arm", OSSA_LONG,
    [("Remind me of the controls.", "", "", "focused"), ("On my way.", "close", "Close")], voice=0.15)),
    "bg-ossa-1300", "larger af-larger-text")

BOARDS["c10-longest-reply"] = page("Conversation: longest reply, unvoiced, camera off", lower(convo(
    "Daro", "Karaveen caravan porter · Karaveen porter", DARO_GREET,
    [("What would pump seals do for the caravan?", "", "", "focused"), ("Take care.", "close", "Close")])),
    "bg-hill-day", note="Conversation camera off (Settings): Centred layout over the follow view.\nDaro is not in this backdrop.")

BOARDS["c11-longest-larger"] = page("Conversation: longest reply, Larger Text", lower(convo(
    "Daro", "Karaveen caravan porter · Karaveen porter", DARO_GREET,
    [("What would pump seals do for the caravan?", "", "", "focused"), ("Take care.", "close", "Close")])),
    "bg-hill-day", "larger af-larger-text", note="Conversation camera off, Larger Text.\nDaro is not in this backdrop.")

BOARDS["c12-close-focus-dusk"] = page("Conversation: keyboard focus on close (Tab past the last reply), 20:30", lower(convo(
    "Brann", "Salvage dealer · Salvage", BRANN_GREET, BRANN_REPLIES, voice=0.8, close_state="focused")),
    "bg-brann-2030", "night",
    note="Tab after choice2 lands on #close, moved into the hint row while in Dialogue.\n"
         "Focus (RULES 2.2): Bracket length 6, line 1.5 cyan-bright; fill bg-raised; KeyCap outline white.")

BOARDS["c13-longest-plate-day"] = page("Conversation: the widest name plate (Warden Ossa, Safe range practice), day", lower(convo(
    "Warden Ossa", "West Gate watch · Safe range practice", OSSA_RANGE, OSSA_RANGE_REPLIES, voice=0.45)), "bg-ossa-1300")

BOARDS["c14-longest-plate-larger"] = page("Conversation: the widest name plate, Larger Text, day", lower(convo(
    "Warden Ossa", "West Gate watch · Safe range practice", OSSA_RANGE, OSSA_RANGE_REPLIES, voice=0.45)),
    "bg-ossa-1300", "larger af-larger-text")

BOARDS["c15-real-framing-day"] = page("Conversation at the real 1:1 framing, 13:00 (legibility check)", lower(convo(
    "Linn", "Elder of the hill · The housing roll", LINN_HOUSING, HOUSING_SHORT, notice=REFUSED, voice=0.62)),
    "bg-linn-1300-1to1",
    note="1:1 conversation-camera frame (not scaled). Below y 808 the old panel hid the\n"
         "frame: filled from the same frame with sunlit paving (right) and the colonist's\n"
         "back mirrored (centre). Brighter than the real frame there: a worse case.")

LINN_LEASED = ("There. Written. The door knows you now, and so does the city. If some night you don't come home, someone will "
               "notice. Out here, that's most of what a home is.")
LEASE_TAKEN = "Lease taken for 40 credits. The rust-red container home on the south wall, behind the Nanofab yard, is yours."
VEX_GREET = ("Keep the passage clear and watch for the carts. Free Column rules are simple: everyone gets through, and everyone "
             "helps keep the gate standing.")

BOARDS["c16-longest-notice-larger"] = page("Conversation: the longest notice found (lease taken), Larger Text, day", lower(convo(
    "Linn", "Elder of the hill · The housing roll", LINN_LEASED, [("Thank you, Linn.", "close", "Close", "focused")],
    notice=("info", LEASE_TAKEN), voice=0.1)), "bg-linn-1300", "larger af-larger-text",
    note="The longest notice found that shows during a conversation (GameSession.cs:383), at Larger Text.\n"
         "The notice line wraps when a sentence is wider than the block (RULES 4); this one fits.")

BOARDS["c17-first-person-centred"] = page("Conversation in first person (Centred) at the real 1:1 framing", lower(convo(
    "Vex", "Free Column guard", VEX_GREET,
    [("Has this gate always been here?", "", "", "focused"), ("Understood. Safe watch.", "close", "Close")], voice=0.3)),
    "bg-vex-fp-1to1",
    note="First person: Centred layout (HudPresentation.cs:31-32). Native frame of 22 Nov at 1:1.\n"
         "The old window, edge panels and hotbar are filled by smoothing their surroundings\n"
         "(tools/prep_firstperson.py); the HUD gives way in Centred too (question 1).")

BOARDS["b01-bark-day"] = page("Bark caption in play, day", quiet_hud("W") +
    bark("Linn", "This tree was old when I was young."), "bg-hill-day")

BOARDS["b02-bark-night-offscreen"] = page("Bark caption, speaker off screen to the left, night", quiet_hud("N") +
    bark("Mira", "Linn says you've taken the container on the south wall. Welcome home.", side="left"),
    "bg-hill-night", "night")

BOARDS["b03-bark-larger-day"] = page("Bark caption, Larger Text, day", quiet_hud("W") +
    bark("Linn", "How's the container? Keep the window shut against the dust."), "bg-hill-day", "larger af-larger-text")


# ---------------------------------------------------------------------------- detail boards (strips of real frames)
def strip(top, height, bg, y0, label, inner, night=False, guide=None):
    g = f'<div class="guide" style="left:{guide}px;top:0;height:{height}px"></div>' if guide else ""
    url = bg if "/" in bg else f"../work/{bg}.png"   # a path with a slash is used as given (the benches' backdrops)
    return (f'<div class="strip{" night" if night else ""}" style="top:{top}px;height:{height}px">'
            f'<div class="layer bg" style="background-image:url(\'{url}\');background-position:0 {-y0}px"></div>'
            f'<div class="layer" style="top:{-y0}px;height:1080px;bottom:auto">{inner}</div>{g}'
            f'<div class="strip-label">{esc(label)}</div></div>')


def speaker_id():
    s = []
    s.append(strip(0, 250, "bg-hill-day", 735,
                   "1  IN PLAY, NOT YET MET: the bark and the prompt both name her, as the game does today (no change)",
                   bark("Linn", "Sit a while. The shade's free.") +
                   f'<div class="ctx-prompt">{keycap("E")}<span class="t halo" style="margin-left:8px">Talk to Linn</span></div>'))
    s.append(strip(260, 280, "bg-linn-1300", 775, "2  THE FIRST CONVERSATION OPENS: the plate names her (discovered on E)",
                   lower(convo("Linn", "Elder of the hill",
                               "Sit, before the sun finishes you. New people always stare at the walls. Look at the tree instead. "
                               "Everything Ward has ever bled for is down under those roots.",
                               [("What's under the tree?", "", "", "focused")], voice=0.1, show_hints=False))))
    s.append(strip(550, 250, "bg-hill-day", 735, "3  IN PLAY, MET: the bark caption carries her name",
                   bark("Linn", "You can hear the whole market from up here.")))
    s.append(strip(810, 270, "bg-hill-night", 735, "4  SPEAKER OFF SCREEN: a chevron on the side the voice comes from (night)",
                   bark("Linn", "Listen. You can hear the aquifer pumps at night.", side="right"), night=True))
    return page("Speaker identification: before and after meeting", "".join(s), None, "")


BOARDS["d01-speaker-id"] = speaker_id()

# The shared bark caption (RULES 5): one element, two looks. Benches cite this board and SPEC 2.2.
BRANN_BENCH = "Lower one's seized. Oil it, tap it, then turn. Don't force it."     # AssemblyAudioTable.asset:863
TORR_BENCH = "I saw that. So will the bullet. Again."                               # ArmourBenchAudioTable.asset:903
B04_JS = r"""<script>
document.fonts.ready.then(() => { requestAnimationFrame(() => {   // after MEASURE_JS has sized the falloff and plates
  const f = document.getElementById('frame');
  const put = (r, t, lx, ly, box = true) => {
    const b = document.createElement('div'); b.className = 'red';
    Object.assign(b.style, {left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px', borderWidth: '1px', zIndex: 36});
    if (box) f.appendChild(b);
    const l = document.createElement('div'); l.className = 'red-t';
    l.textContent = t + '\n[' + Math.round(r.left) + ', ' + Math.round(r.top) + '  ' + Math.round(r.width) + ' x ' + Math.round(r.height) + ']';
    Object.assign(l.style, {left: lx + 'px', top: ly + 'px', zIndex: 37}); f.appendChild(l);
  };
  const s = document.querySelectorAll('.strip');
  const q = (i, sel) => s[i].querySelector(sel).getBoundingClientRect();
  put(q(0, '.bark-falloff'), 'bark-falloff  the line + 200 each side, top -52, bottom -46\n(760 - w) / 2 - 200 from each edge', 16, 236);
  put(q(0, '.bark-chevron'), 'bark-chevron  forward 16, amber-text,\nmargin 0 6; only on the speaker\'s side', 1400, 170, false);
  put(q(0, '#bark-text'), '#bark-text  width 760, title 20, white, halo', 1400, 226, false);
  const strip = (i, h) => { const r = s[i].getBoundingClientRect(); return {left: 580, top: r.top + 68, width: 760, height: h}; };
  put(strip(1, 84), 'covered rect "Brann\'s captions" (580, 68, 760, 84)', 1352, 360 + 132);
  put(q(1, '.bark-plate'), 'bark-plate  CutFrame cut 8, line 1, amber-dim/0.7,\nbg-panel; min(w + 64, 760) wide, centred on 960', 1352, 360 + 60, false);
  put(strip(2, 92), 'covered rect, Larger Text (580, 68, 760, 92)', 1352, 720 + 140);
  put(q(2, '.bark-plate'), 'bark-plate at Larger Text: padding top 6,\nspeaker 18, line body 23', 1352, 720 + 60, false);
});});
</script>"""
TREE_NOTE = ("#bark-caption   one element, two looks (RULES 5)\n"
             "  bark-falloff   plain image, first child, absolute\n"
             "  bark-plate     CutFrame, absolute; display none\n"
             "                 outside .assembly-open\n"
             "  bark-head      bark-chevron  #bark-speaker  bark-chevron\n"
             "  #bark-text")


def bark_shared():
    s = []
    s.append(strip(0, 360, "bg-hill-day", 640,
                   "1  IN PLAY (Ocular.uss, owner Ocular HUD): falloff sized to the line, chevron, no plate; 13:00",
                   bark("Linn", "This tree was old when I was young.", side="right")))
    s.append(strip(360, 360, "../../benches/backdrops/bench_vise.png", 0,
                   "2  AT THE BENCH (.assembly-open, AssemblyHud.uss, owner benches): plate; falloff and chevrons hidden",
                   f'<div class="assembly-open">{bark("Brann", BRANN_BENCH)}</div>'))
    s.append(strip(720, 360, "../../benches/backdrops/vest_forge.png", 0,
                   "3  AT THE ARMOUR BENCH, LARGER TEXT: the same plate; padding top 6, speaker 18, line body 23",
                   f'<div class="scope larger assembly-open">{bark("Torr", TORR_BENCH)}</div>'))
    note = f'<div class="board-note" style="left:1352px;top:16px;z-index:60">{esc(TREE_NOTE)}</div>'
    return page("Bark caption: one element, two looks (in play and at the bench)", "".join(s) + note, extra_js=B04_JS)


BOARDS["b04-bark-shared"] = bark_shared()


def reply_states():
    short = ("I'll take the lease (40 credits).", "lease_home", "", "focused refused", "Need 15 more")
    rows = [
        ("IDLE (no focus, no pointer)", BRANN_REPLIES),
        ("KEYBOARD FOCUS on choice0 (Tab)", [BRANN_REPLIES[0] + ("focused",), BRANN_REPLIES[1], BRANN_REPLIES[2]]),
        ("POINTER HOVER on choice2, focus stays on choice0", [BRANN_REPLIES[0] + ("focused",), BRANN_REPLIES[1], BRANN_REPLIES[2] + ("", "", "hover")]),
        ("PRESSED (Enter or click, 60 ms): label cyan at 0.8, bar 4 cyan", [BRANN_REPLIES[0] + ("focused pressed",), BRANN_REPLIES[1], BRANN_REPLIES[2]]),
        ("REFUSED (the lease with 25 cr, 60 ms): brackets and bar amber", [short, HOUSING_SHORT[1]]),
    ]
    out = []
    y, sh = 0, 162
    for lab, rs in rows:
        for half, (bg, y0, night) in enumerate((("bg-linn-1300", 760, False), ("bg-brann-2030", 700, True))):
            body = "".join(reply(k, *r) for k, r in enumerate(rs))
            inner = (f'<div style="position:absolute;left:{200 + half * 960}px;top:{y0 + 40}px">'
                     f'<div class="cv-falloff" style="left:-200px;right:-200px;top:-46px;bottom:-40px"></div>'
                     f'<div class="cv-responses" style="margin:0">{body}</div></div>')
            out.append(f'<div class="strip{" night" if night else ""}" style="top:{y}px;height:{sh}px;left:{half * 960}px;width:960px">'
                       f'<div class="layer bg" style="background-image:url(\'../work/{bg}.png\');background-position:{-half * 960}px {-y0}px"></div>'
                       f'<div class="layer" style="top:{-y0}px;left:{-half * 960}px;height:1080px;width:1920px;bottom:auto">{inner}</div>'
                       f'<div class="strip-label">{esc(lab if half == 0 else "same, 20:30")}</div></div>')
        y += sh + 2
    tags = [("I'll take the lease (40 credits).", "lease_home"), ("I'll take the lease (40 credits).", "lease_home", "", "", "Need 15 more"),
            ("Show me your stock.", "shop", "Basic General"), ("Just looking. Thanks, Mira.", "close", "Close")]
    body = "".join(reply(k, *r) for k, r in enumerate(tags))
    hint_rows = "".join(f'<div style="position:absolute;left:1260px;top:{52 + k * 50}px;width:560px;display:flex;justify-content:center">'
                        f'{hints(st)}</div><div class="red-t" style="left:1060px;top:{60 + k * 50}px">{esc(lab)}</div>'
                        for k, (st, lab) in enumerate((("", "idle"), ("hover", "pointer hover"), ("focused", "keyboard focus"),
                                                       ("focused pressed", "pressed (60 ms)"))))
    out.append(f'<div class="strip" style="top:{y}px;height:{1080 - y}px">'
               f'<div class="layer bg" style="background-image:url(\'../work/bg-ossa-1300.png\');background-position:0 -700px"></div>'
               f'<div style="position:absolute;left:150px;top:66px">'
               f'<div class="cv-falloff" style="left:-150px;right:-200px;top:-46px;bottom:-40px"></div>'
               f'<div class="cv-responses" style="margin:0">{body}</div></div>'
               f'<div style="position:absolute;left:1260px;top:52px;width:560px;height:192px">'
               f'<div class="cv-falloff" style="left:-160px;right:-160px;top:-40px;bottom:-30px"></div></div>{hint_rows}'
               + CURSOR.format(x=1692, y=134) +
               f'<div class="strip-label">TAGS BY DialogueChoice.action: lease_home (home + WardHome.displayName;\n'
               f'short: warning + shortfall, amber), shop (counter title), close</div>'
               f'<div class="strip-label" style="left:1060px">THE close HINT (RULES 1.1, 2.2)</div></div>')
    return page("Reply rows and the close hint: states and tags", "".join(out))


BOARDS["d02-reply-states"] = reply_states()


def css_values():
    """The falloff numbers the redline prints, read from conversation.css so the two cannot disagree."""
    block = re.search(r"\.cv-falloff \{([^}]*)\}", CSS).group(1)
    night = re.search(r"#frame\.night \.cv-falloff[^{]*\{([^}]*)\}", CSS).group(1)
    px = {k: int(v) for k, v in re.findall(r"(left|right|top|bottom): -(\d+)px", block)}
    a = re.findall(r"rgba\(2, 8, 9, ([\d.]+)\) (\d+)%", block)
    an = re.findall(r"rgba\(2, 8, 9, ([\d.]+)\) (\d+)%", night)
    stops = lambda s: ", ".join(f"{v}@{p}%" for v, p in s)
    return (f"falloff: #modal + {px['left']} left/right, {px['top']} above, {px['bottom']} below\n"
            f"alpha (board, sRGB) by day {stops(a)}; at 20:30 {stops(an)}")


REDLINE_JS = r"""<script>
document.fonts.ready.then(() => {   // runs after MEASURE_JS's callback (registered first)
  const f = document.getElementById('frame');
  const put = (el, t, lx, ly) => {
    const r = el.getBoundingClientRect();
    const b = document.createElement('div'); b.className = 'red';
    Object.assign(b.style, {left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px', borderWidth: '1px'});
    f.appendChild(b);
    const l = document.createElement('div'); l.className = 'red-t';
    l.textContent = t + '\n[' + Math.round(r.left) + ', ' + Math.round(r.top) + '  ' + Math.round(r.width) + ' x ' + Math.round(r.height) + ']';
    Object.assign(l.style, {left: lx + 'px', top: (ly === null ? r.top : ly) + 'px'});
    f.appendChild(l);
  };
  put(document.getElementById('modal'), '#modal  bottom 40, width 1200,\ncentred', 16, 690);
  put(document.querySelector('.modal-heading'), '.modal-heading  value 22 caps\n// body 18; voice hangs off the end', 1572, 700);
  put(document.getElementById('dialogue-text'), '#dialogue-text  width 1100,\nheading 24, text 500, box 1.2', 16, 770);
  put(document.querySelector('.cv-responses'), '#dialogue-responses  measured\nwidest row (420..640), rows 38 + 2', 16, 880);
  put(document.getElementById('modal-notice'), '#modal-notice  body 18, wraps', 1572, 940);
  put(document.querySelector('.cv-hints'), '.cv-hints  row 32; KeyCap 22, glyph\ncaps 600 14; word text 400 16 white;\n24 from word to next cap', 1572, 990);
  put(document.getElementById('close'), '#close  the last hint (way out);\npadding 0 8; focus: Bracket 6 / 1.5', 16, 990);
  put(document.querySelector('.cv-falloff'), '__FALLOFF__', 80, 622);
});
</script>"""


def redline():
    body = lower(convo("Linn", "Elder of the hill · The housing roll", LINN_HOUSING, HOUSING_SHORT, notice=REFUSED, voice=0.4))
    return page("Redline: lower third at 1920 x 1080", body, "bg-linn-1300",
                extra_js=REDLINE_JS.replace("__FALLOFF__", css_values().replace("\n", "\\n")))


BOARDS["d03-redline"] = redline()


def plate_states():
    s = []
    s.append(strip(0, 270, "bg-linn-1300", 735, "1  VOICED, TAKE PLAYING: speaker icon + LineMeter hang off the plate's right end (absolute)",
                   lower(convo("Linn", "Elder of the hill · The housing roll", LINN_HOUSING, HOUSING_REPLIES, voice=0.4, show_hints=False)), guide=960))
    s.append(strip(270, 270, "bg-linn-1300", 735, "2  TAKE FINISHED (28.2 s later): the indicator fades out; the plate does not move (dashed line: x 960)",
                   lower(convo("Linn", "Elder of the hill · The housing roll", LINN_HOUSING, HOUSING_REPLIES, voice="finished", show_hints=False)), guide=960))
    s.append(strip(540, 270, "bg-linn-1300", 735, "3  UNVOICED NODE (Linn, The Outer Berms: voice empty): no indicator at all",
                   lower(convo("Linn", "Elder of the hill · The Outer Berms", LINN_BERMS,
                               [("I'll remember that.", "close", "Close", "focused"), ("Let me ask you something else.",)], show_hints=False)), guide=960))
    s.append(strip(810, 270, "bg-brann-2030", 735, "4  20:30: plate, line and replies over the night falloff",
                   lower(convo("Brann", "Salvage dealer · Salvage", BRANN_GREET, [BRANN_REPLIES[0] + ("focused",), BRANN_REPLIES[1], BRANN_REPLIES[2]],
                               voice=0.55, show_hints=False)), night=True, guide=960))
    return page("Name plate states: voiced, take finished, unvoiced", "".join(s))


BOARDS["d04-plate-states"] = plate_states()

# boards whose main state also gets a 1280 x 720 check
MAIN_STATES = ["c01-short-day", "c03-replies-dusk", "c05-lease-refused-day", "c07-eyeline-standin", "c12-close-focus-dusk",
               "c17-first-person-centred", "b01-bark-day", "b02-bark-night-offscreen"]   # c05 added in round 3 (refusal)


def render(bid):
    src = HTML / f"{bid}.html"
    src.write_text(BOARDS[bid], encoding="utf-8")
    out = PNG / f"{bid}.png"
    subprocess.run(["bash", str(SHOOT), str(src), str(out), "1920", "1080"], check=True)
    if bid in MAIN_STATES:
        # the game at 1280 x 720: the same panel scaled by 2/3, with CityHud's small-window class on the root
        src_s = HTML / f"{bid}-small.html"
        small_page = BOARDS[bid].replace('<div id="frame" class="', '<div id="frame" class="small-window ')
        for a, b in SMALL_SUBS.get(bid, []):
            assert a in small_page, (bid, a)
            small_page = small_page.replace(a, b)
        src_s.write_text(small_page, encoding="utf-8")
        full = CHECK / f"{bid}-small-1080.png"
        subprocess.run(["bash", str(SHOOT), str(src_s), str(full), "1920", "1080"], check=True)
        small = CHECK / f"{bid}-720.png"
        subprocess.run(["magick", str(full), "-filter", "Lanczos", "-resize", "1280x720", "-depth", "8", str(small)], check=True)
        full.unlink()


if __name__ == "__main__":
    ids = sys.argv[1:] or list(BOARDS)
    for bid in ids:
        render(bid)
