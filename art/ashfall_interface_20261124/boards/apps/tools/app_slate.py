"""The Assistant application body (CityState.Slate, SlatePanel), round 2 on the 870 x 563 panel: the Field Slate's Ward
Archive and the Archivist, drawn as an Anchor application (no browser chrome): a caption path that becomes the address
field on focus, the history as key caps, links as cyan text, search hits as rows with the page's kind.
Pages are the real files in Resources/Slate/pages; answers and hits come from tools/slate_port.py (a port of
SlateArchive.Search and SlateAssistant.AskOffline) for the stated save."""
import html as htmlmod, json
from html.parser import HTMLParser
from common import C, cf, esc, icon, kc, t, scroll, hint, workspace, write

A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Resources/Slate/"
DATA = json.load(open("/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/data-slate.json"))
ASK_W = 316
# the index section each kind is listed under (Resources/Slate/pages/index.html h2; "Field records" SlatePanel.cs:168)
SECTION = {"recipe": "SCHEMATICS", "item": "PARTS AND SALVAGE", "place": "PLACES", "guide": "GUIDES", "record": "FIELD RECORDS"}
KIND_ICON = {"recipe": "craft", "item": "materials", "place": "map", "guide": "info", "record": "civilian"}


def hints():
    # SlatePanel.cs:120 "Enter · Open / search     Alt ← → · Back / forward     L / Esc · Close": Open / search B; Back /
    # forward D (the keys are drawn beside the history buttons in the bar)
    return [hint(["Enter"], "Open / search", "B"), hint(["Alt", ["←", "→"]], "Back / forward", "D", sep="+")]


class Node:
    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs or []), parent, []


class P(HTMLParser):
    VOID = {"br", "hr", "img", "meta"}

    def __init__(self):
        super().__init__(convert_charrefs=True); self.root = Node("root"); self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur); self.cur.children.append(n)
        if tag not in self.VOID: self.cur = n

    def handle_endtag(self, tag):
        c = self.cur
        while c is not None and c.tag != tag: c = c.parent
        if c is not None and c.parent is not None: self.cur = c.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(src):
    p = P(); p.feed(src)
    def find(n, tag):
        if isinstance(n, str): return None
        if n.tag == tag: return n
        for c in n.children:
            r = find(c, tag)
            if r: return r
        return None
    return find(p.root, "main") or find(p.root, "body") or p.root


def inline(n):
    """Runs inside a block: text, links (cyan, no underline), b (white 600), i, span.value (amber-text, data face), span.muted (grey)."""
    if isinstance(n, str):
        return esc(n)
    inner = "".join(inline(c) for c in n.children)
    cls = n.attrs.get("class", "")
    if n.tag == "a":
        return '<span class="slate-link" style="color:%s">%s</span>' % (C["cyan"], inner)
    if n.tag in ("b", "strong"):
        return '<span style="font-weight:600;color:%s">%s</span>' % (C["white"], inner)
    if n.tag in ("i", "em"):
        return "<i>%s</i>" % inner
    if n.tag == "span" and "value" in cls:
        return '<span style="color:%s;font-family:var(--af-font-num);font-weight:600">%s</span>' % (C["amber-text"], inner)
    if n.tag == "span" and "muted" in cls:
        return '<span style="color:%s">%s</span>' % (C["grey"], inner)
    if n.tag == "br":
        return "<br>"
    if n.tag == "code":
        return '<span style="font-family:var(--af-font-num)">%s</span>' % inner
    return inner


def text_of(n):
    return n if isinstance(n, str) else "".join(text_of(c) for c in n.children)


def link_row(label, focus=False):
    return ('<div class="row slate-link%s" style="align-items:flex-start;gap:8px;padding:1px 4px;%s">' % (" kf" if focus else "", "outline:2.5px solid %s;" % C["white"] if focus else "")
            + t("›", "bodym", "cyan") + t(label, "body", "cyan-bright" if focus else "cyan", "wrap grow", raw=True) + "</div>")


def block(n, larger=False):
    if isinstance(n, str):
        return "" if not n.strip() else t(esc(n.strip()), "body", raw=True, cls="wrap")
    tag, cls = n.tag, n.attrs.get("class", "")
    if tag == "h1":
        return t(esc(text_of(n).upper()), "heading", "white", "wrap glow-white", raw=True, style="margin-bottom:4px")
    if tag == "h2":
        return '<div class="sec-h" style="margin-top:10px">' + t(esc(text_of(n).upper()), "caption", "cyan", raw=True) + "</div>"
    if tag == "h3":
        return t(esc(text_of(n).upper()), "caption", "grey", raw=True, style="margin-top:6px")
    if tag == "p":
        if "lede" in cls:
            return t(inline(n), "body", "white", "wrap", raw=True, style="margin-bottom:6px")
        if "muted" in cls:
            return t(esc(text_of(n).upper()), "caption", "grey", "wrap", raw=True, style="margin-bottom:8px")
        if "foot" in cls:
            return t(inline(n), "caption", "grey", "wrap", raw=True, style="margin-top:6px")
        if "notice" in cls:
            return ('<div class="row" style="align-items:flex-start;gap:8px;margin:6px 0">' + '<div style="padding-top:2px">' + icon("lock", 18, "amber") + "</div>"
                    + t(inline(n), "body", "amber-text", "wrap grow", raw=True) + "</div>")
        kids = [c for c in n.children if not (isinstance(c, str) and not c.strip())]
        if len(kids) == 1 and not isinstance(kids[0], str) and kids[0].tag == "a":
            return link_row(esc(text_of(kids[0])))
        return t(inline(n), "body", "white", "wrap", raw=True, style="margin-bottom:6px")
    if tag == "table":
        rows = [c for c in n.children if not isinstance(c, str) and c.tag == "tr"]
        if not rows:
            tb = [c for c in n.children if not isinstance(c, str)]
            rows = [r for b in tb for r in b.children if not isinstance(r, str) and r.tag == "tr"]
        s = '<div class="slate-table col" style="margin-bottom:8px">'
        header = all(not isinstance(c, str) and c.tag == "th" for c in rows[0].children if not isinstance(c, str)) if rows else False
        for i, r in enumerate(rows):
            cells = [c for c in r.children if not isinstance(c, str)]
            s += '<div class="row" style="align-items:flex-start;gap:10px;padding:4px 0;border-bottom:1px solid #23444A">'
            for j, c in enumerate(cells):
                if c.tag == "th":
                    w = ("140px" if larger else "112px") if not header else ("40px" if j == 0 else ("150px" if j == 1 else "auto"))
                    s += t(esc(text_of(c).upper()), "caption", "grey", "wrap" + (" grow" if w == "auto" else ""), raw=True,
                           style=("width:%s;flex-shrink:0;" % w if w != "auto" else "") + "padding-top:3px")
                else:
                    w = "auto"
                    if header:
                        w = "40px" if j == 0 else ("150px" if j == 1 else "auto")
                    s += t(inline(c), "body" if not header or j != 0 else "data", "white", "wrap" + (" grow" if w == "auto" else ""), raw=True,
                           style="" if w == "auto" else "width:%s;flex-shrink:0" % w)
            s += "</div>"
        return s + "</div>"
    if tag in ("ul", "ol"):
        s = '<div class="col" style="margin-bottom:6px">'
        for li in [c for c in n.children if not isinstance(c, str)]:
            kids = [c for c in li.children if not (isinstance(c, str) and not c.strip())]
            if len(kids) == 1 and not isinstance(kids[0], str) and kids[0].tag == "a":
                s += link_row(esc(text_of(kids[0])))
            else:
                s += '<div class="row" style="align-items:flex-start;gap:8px;padding:1px 4px">' + t("•", "body", "grey") + t(inline(li), "body", "white", "wrap grow", raw=True) + "</div>"
        return s + "</div>"
    if tag == "hr":
        return '<div style="height:1px;background:#23444A;margin:8px 0 4px"></div>'
    return "".join(block(c, larger) for c in n.children)


def render_page(path=None, html_src=None, larger=False):
    src = html_src if html_src is not None else open(A + "pages/" + path.replace("/", "__") + ".html", encoding="utf-8").read()
    body = parse(src)
    return "".join(block(c, larger) for c in body.children)


def sealed(title, hint_text):
    # SlateArchive.Html for a closed page (SlateArchive.cs:86, Notice :106)
    return ("<html><body><h1>%s</h1><p class=\"notice\"><b>No schematic on file.</b> %s</p><p><a href=\"index\">Archive index</a></p></body></html>"
            % (htmlmod.escape(title), htmlmod.escape(hint_text)))


def index_html():
    src = open(A + "pages/index.html", encoding="utf-8").read()
    records = "".join('<li><a href="%s">%s</a></li>' % (p, "Mira at Basic General") for p in DATA["records_open"])
    return src.replace("<h2>Guides</h2>", "<h2>Field records</h2><ul>" + records + "</ul><h2>Guides</h2>")


def search_page(query, hits, focus=None):
    """SlatePanel.SearchPage (:176-188) drawn as rows: the row is the link (one Button, slate-link), its kind from
    SlatePageInfo.kind as the index section's name, the snippet under the title; a sealed page (found by title only,
    SlateArchive.cs:133-169) shows the lock and its locked hint in amber."""
    s = t("SEARCH: " + query.upper(), "heading", "white", "glow-white wrap", style="margin-bottom:8px")
    if not hits:
        return s + ('<div class="row" style="gap:10px;align-items:flex-start;margin-top:8px">' + icon("search", 22, "grey")
                    + t("No pages match. Try a part, a mod or a place.", "body", "white-dim", "wrap grow") + "</div>")
    for i, h in enumerate(hits):
        foc = focus == i
        sealed_row = not h["open"]
        ic = icon("lock", 18, "amber") if sealed_row else icon(KIND_ICON.get(h["kind"], "info"), 18, "cyan")
        title_tone = "cyan-bright" if foc else ("white-dim" if sealed_row else "cyan")
        top = ('<div class="row" style="gap:10px">' + t(esc(h["title"]), "bodym", title_tone, "grow", raw=True)
               + t(SECTION.get(h["kind"], h["kind"].upper()), "caption", "grey") + "</div>")
        snip = t(esc(h["snippet"]), "small", "amber-text" if sealed_row else "white-dim", "wrap", raw=True)
        s += cf('<div class="row" style="align-items:flex-start;gap:10px">' + '<div style="padding-top:2px">' + ic + "</div>"
                + '<div class="col grow">' + top + snip + "</div></div>",
                cuts="0 8 0 8", lw=2.5 if foc else 1, tone="white" if foc else "cyan-faint", fill="cyan-faint" if foc else "cell",
                cls="slate-link" + (" kf" if foc else ""), style="padding:6px 10px 7px;margin-bottom:4px")
    return s


def path_caption(parts):
    """The address as a caption path while the field does not have focus (proposed): WARD ARCHIVE (the index's h1) ›
    the index section › the page title, upper-cased; the last part white."""
    out = []
    for i, p in enumerate(parts):
        last = i == len(parts) - 1
        out.append(t(p, "caption", "white" if last else "grey"))
        if not last:
            out.append(t("›", "caption", "cyan", style="margin:0 6px"))
    return '<div class="row grow" style="min-width:0">' + "".join(out) + "</div>"


def bar(parts, raw, back, fwd, focus=None, typing=False, larger=False):
    hgt = 38 if larger else 32

    def hist(glyph, eid, enabled, tip):
        lock = ('<div class="lockmark" style="right:-6px;top:-6px">' + icon("lock", 14, "white-dim") + "</div>") if not enabled else ""
        return ('<div id="%s" class="%s" title="%s" style="position:relative;width:%dpx;height:%dpx;margin-left:4px;display:flex;align-items:center;justify-content:center;'
                'border:1.5px solid %s;border-radius:2px">%s%s</div>' % (eid, "" if enabled else "dis", tip, hgt, hgt, C["white-dim"],
                                                                          t(glyph, "label", "white", style="font-size:var(--af-type-label-size)"), lock))
    keys = ('<div class="row" id="slate-history" style="flex-shrink:0">' + kc("Alt") + t("+", "small", "white-dim", style="margin:0 2px 0 4px")
            + hist("←", "slate-back", back, "Back · Alt ←") + hist("→", "slate-forward", fwd, "Forward · Alt →") + "</div>")
    home = cf(icon("home", 18, "cyan"), cuts="4 4 4 4", lw=1.5, tone="cyan-dim", fill="cell", eid="slate-home",
              style="width:%dpx;height:%dpx;display:flex;align-items:center;justify-content:center;margin:0 8px 0 12px;flex-shrink:0" % (hgt, hgt))
    caret = '<span style="display:inline-block;width:1.5px;height:20px;background:%s;vertical-align:middle;margin-left:1px"></span>' % C["white"]
    if focus == "address":
        inner = icon("search", 16, "cyan") + t(esc(raw) + (caret if typing else ""), "body", "white", "grow", raw=True, style="margin-left:8px")
    else:
        inner = icon("search", 16, "cyan") + '<div style="width:8px"></div>' + path_caption(parts)
    field = cf(inner, cuts="0 0 0 0", lw=2.5 if focus == "address" else 1.5, tone="white" if focus == "address" else "cyan-dim", fill="deep",
               eid="slate-address", cls="row grow", style="height:%dpx;padding:0 10px;min-width:0" % hgt)
    go = cf(t("Go", "body", "white") + kc("Enter"), cuts="0 8 0 8", lw=1.5, tone="cyan", fill="raised", cls="btn", eid="slate-go",
            style="height:%dpx;margin-left:8px" % hgt)
    return '<div id="slate-bar" class="row" style="height:%dpx;margin-bottom:10px;flex-shrink:0">' % hgt + keys + home + field + go + "</div>"


def ask_column(question, answer_html, status, h, focus=None, placeholder=False, larger=False):
    caret = '<span style="display:inline-block;width:1.5px;height:20px;background:%s;vertical-align:middle;margin-left:1px"></span>' % C["white"]
    s = '<div class="sec-h">' + icon("assistant", 16, "cyan") + t("ASK THE ARCHIVIST", "caption", "cyan") + "</div>"
    if focus == "question":
        q = t(esc(question) + caret, "body", "white", "grow", raw=True)
    else:
        q = t(esc(question), "body", "grey" if placeholder else "white", "clip grow input-text", raw=True, style="font-style:%s" % ("italic" if placeholder else "normal"))
    s += cf(q, cuts="0 0 0 0", lw=2.5 if focus == "question" else 1.5, tone="white" if focus == "question" else "cyan-dim", fill="deep",
            eid="slate-question", cls="row", style="height:%dpx;padding:0 10px;margin:4px 0 8px;flex-shrink:0" % (38 if larger else 32))
    s += ('<div class="row" style="gap:10px;margin-bottom:8px;flex-shrink:0">' + cf(t("Ask", "body", "white") + kc("Enter"), cuts="0 8 0 8", lw=1.5, tone="cyan",
                                                                                 fill="raised", cls="btn", eid="slate-ask-button")
          + t(status, "caption", "grey", eid="slate-status") + "</div>")
    s += ('<div class="col" style="flex:1 1 0;min-height:0;border-left:2px solid %s;background:%s">' % (C["cyan-dim"], "rgba(6,20,22,0.55)")
          + scroll('<div class="col" style="padding:8px 0 8px 12px">' + answer_html + "</div>", eid="slate-answer", style="height:100%") + "</div>")
    return '<div id="slate-ask" class="col" style="width:%dpx;flex-shrink:0;margin-left:14px;height:%dpx">' % (ASK_W, h) + s + "</div>"


def answer(a):
    body = parse("<html><body>" + a["html"] + "</body></html>")
    out = ""
    for c in body.children:
        if isinstance(c, str): continue
        out += t(inline(c), "body", "white", "wrap", raw=True, style="margin-bottom:6px")
    if a.get("see"):
        out += '<div class="sec-h" style="margin-top:6px">' + t("SEE", "caption", "cyan") + "</div>"
        out += "".join(link_row(esc(x["title"])) for x in a["see"])
    return out


DEFAULT_ANSWER = t("Ask in plain words. The Archivist answers from the pages you hold.", "body", "grey", "wrap")


def slate_body(parts, raw, page_html, ask_args, back=True, fwd=False, focus=None, typing=False, larger=False, page_at=0):
    """ask_args: (question, answer html, status[, placeholder])."""
    bh = 389 if larger else 407
    h = bh - (48 if larger else 42)
    pg = cf(scroll('<div class="col">' + page_html + "</div>", eid="slate-page", at=page_at, style="height:100%"),
            cuts="10 0 0 0", lw=1, tone="cyan-faint", fill="cell", style="flex:1 1 0;min-width:0;height:%dpx;padding:10px 4px 8px 14px" % h)
    q, ans, status = ask_args[0], ask_args[1], ask_args[2]
    ph = len(ask_args) > 3 and ask_args[3]
    return (bar(parts, raw, back, fwd, focus, typing, larger) + '<div class="row" style="align-items:stretch;height:%dpx">' % h
            + pg + ask_column(q, ans, status, h, focus="question" if focus == "question" else None, placeholder=ph, larger=larger) + "</div>")


def boards():
    out = []
    q1 = "What do I need for a bored barrel?"
    TELE = "LINK DEGRADED · WARD · 17:00"
    # A: a schematic the colonist holds (Keep the Charge issued it), and the Archivist's answer to the placeholder question
    A_page = render_page("schematics/salvaged-capacitor-cell")
    A_ask = (q1, answer(DATA["ask_bored_barrel"]), "Offline archive")
    body = slate_body(["WARD ARCHIVE", "SCHEMATICS", "SALVAGED CAPACITOR CELL"], "archive://ward/schematics/salvaged-capacitor-cell", A_page, A_ask)
    out.append(write("assistant-1-schematic-answer", "Assistant: schematic page and an answer", workspace("assistant", body, hints(), telemetry=TELE)))

    # B: first open (the archive index, Field records injected), the colonist typing a search in the address field
    B_page = render_page(html_src=index_html())
    B_ask = (q1, DEFAULT_ANSWER, "", )
    body = slate_body(["WARD ARCHIVE"], "barrel", B_page, (q1, DEFAULT_ANSWER, "", True), back=False, fwd=False, focus="address", typing=True)
    out.append(write("assistant-2-index-typing", "Assistant: index, typing in the address field", workspace("assistant", body, hints(), telemetry=TELE)))

    # C: the search page for that query (the archive's own ranking, 20 at most); keyboard focus on the sealed schematic
    hits = DATA["search_barrel"]
    sealed_i = next(i for i, h in enumerate(hits) if not h["open"])
    C_page = search_page("barrel", hits, focus=sealed_i)
    body = slate_body(["WARD ARCHIVE", "SEARCH: BARREL"], "barrel", C_page, (q1, DEFAULT_ANSWER, "", True), back=True, fwd=False, page_at="focus")
    out.append(write("assistant-3-search", "Assistant: search results with kinds and a sealed page", workspace("assistant", body, hints(), telemetry=TELE)))

    # D: a sealed schematic (its hint only), and a question the archive cannot answer, typed again in the field
    D_page = render_page(html_src=sealed("Gyro-Braced Grip", "Ossa thinks the depot foreman's control core still holds Mark II schematics."))
    no_hit = {"html": "<p>The archive has nothing on that. Try the name of a part, a mod or a place, for example <i>bored barrel</i> or <i>sentinel optic</i>.</p>"}
    body = slate_body(["WARD ARCHIVE", "SCHEMATICS", "GYRO-BRACED GRIP"], "archive://ward/schematics/gyro-braced-grip", D_page,
                      ("Who is Linn?", answer(no_hit), "Offline archive"), back=True, fwd=True, focus="question")
    out.append(write("assistant-4-sealed-nothing", "Assistant: sealed page, no answer", workspace("assistant", body, hints(), telemetry=TELE)))

    # E: Larger Text: a part page with the longest Found-at cell, and the answer to a where-question
    E_page = render_page("parts/micro-capacitor", larger=True)
    body = slate_body(["WARD ARCHIVE", "PARTS AND SALVAGE", "MICRO CAPACITOR"], "archive://ward/parts/micro-capacitor", E_page,
                      ("Where do micro capacitors turn up?", answer(DATA["ask_capacitor_cell"]), "Offline archive"), back=True, fwd=False, larger=True)
    out.append(write("assistant-5-larger-longest", "Assistant: Larger Text, longest strings", workspace("assistant", body, hints(), larger=True, telemetry=TELE)))

    # F: a search with no hits (SlatePanel.cs:180)
    F_page = search_page("linn", [])
    body = slate_body(["WARD ARCHIVE", "SEARCH: LINN"], "linn", F_page, (q1, DEFAULT_ANSWER, "", True), back=True, fwd=False)
    out.append(write("assistant-6-search-nothing", "Assistant: a search with no hits", workspace("assistant", body, hints(), telemetry=TELE)))
    return out


def context_body():
    A_page = render_page("schematics/salvaged-capacitor-cell")
    return slate_body(["WARD ARCHIVE", "SCHEMATICS", "SALVAGED CAPACITOR CELL"], "archive://ward/schematics/salvaged-capacitor-cell", A_page,
                      ("What do I need for a bored barrel?", answer(DATA["ask_bored_barrel"]), "Offline archive"))
