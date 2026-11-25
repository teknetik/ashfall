"""A Python port of SlateArchive.Search / Snippet / PlainText and SlateAssistant.AskOffline (archive half only), so the
apps boards show the archive's real answers for a stated save. Ported from
unity/AthenHill/Assets/AthenHill/Scripts/Slate/SlateArchive.cs:76-182 and SlateAssistant.cs:43-83.
Read-only: it reads Resources/Slate. Usage: python3 -I slate_port.py OUT.json"""
import html as htmlmod, json, math, re, sys

A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Resources/Slate/"
idx = json.load(open(A + "index.json"))
pages = idx["pages"]
for p in pages:
    p.setdefault("keywords", []); p["gate"] = p.get("gate") or ""; p["lockedHint"] = p.get("lockedHint") or ""; p["summary"] = p.get("summary") or ""

# The save the boards show (Keep the Charge active, Steady Hands done, Mira spoken to). Recipes known: the two
# knownByDefault ones in WardCrafting.asset (recipe_field_rifle, recipe_rifle_precision_barrel) plus the Steady Hands
# grip, and the Keep the Charge issue (capacitor cell, wound coil) and the micro-capacitor pickup (charge cell core).
KNOWN = {"recipe_field_rifle", "recipe_rifle_precision_barrel", "recipe_grip_stabilised_pistol",
         "recipe_cell_salvaged_capacitor", "recipe_wound_coil", "recipe_charge_cell_core"}
OPEN_GATES = {"npc:npc_mira"}

def gate_open(g):
    if not g: return True
    k, _, i = g.partition(":")
    if k == "recipe": return i in KNOWN
    return g in OPEN_GATES

def is_open(p): return gate_open(p["gate"])
def listed(p): return is_open(p) or p["gate"].startswith("recipe:") or p["gate"].startswith("place:")

STOP = set("the a an of to and or in on for is it do does how what where which who can i me my you your with make get need from at be are this that there find any".split())
def stem(w):
    if len(w) > 4 and w.endswith("ies"): return w[:-3] + "y"
    if len(w) > 4 and w.endswith("ing"): return w[:-3]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"): return w[:-1]
    return w
def tokens(text):
    out, cur = [], []
    for c in (text or "").lower():
        if c.isalnum(): cur.append(c)
        else:
            if cur: out.append(stem("".join(cur))); cur = []
    if cur: out.append(stem("".join(cur)))
    return [w for w in out if len(w) > 1 and w not in STOP]

BLOCK = set("p h1 h2 h3 h4 li ul ol table tr td th dt dd dl div pre figcaption hr br section header footer main body html".split())
def raw(p):
    return open(A + "pages/" + p["path"].replace("/", "__") + ".html", encoding="utf-8").read()
def plain(p):
    if not listed(p): return ""
    if not is_open(p): return p["title"] + ". No schematic on file. " + p["lockedHint"]
    t = raw(p)
    m = re.search(r"<body>(.*)</body>", t, re.S)
    t = m.group(1) if m else t
    t = re.sub(r"<(/?)([a-zA-Z0-9]+)[^>]*>", lambda m: " " if m.group(2).lower() in BLOCK else "", t)
    t = htmlmod.unescape(t)
    return re.sub(r"\s+", " ", t).strip()

def snippet(text, terms, length=160):
    if not text: return ""
    lower = text.lower(); at = -1
    for t in terms:
        at = lower.find(t)
        if at >= 0: break
    start = max(0, 0 if at < 0 else at - 50)
    s = text[start:start + min(length, len(text) - start)].strip()
    return ("…" if start > 0 else "") + s + ("…" if start + length < len(text) else "")

def search(query, mx=8):
    terms = list(dict.fromkeys(tokens(query)))
    if not terms: return []
    visible = [p for p in pages if listed(p)]
    docs = max(1, len(visible)); df = {}; bodies = {}
    for p in visible:
        words = tokens(plain(p)); bodies[p["path"]] = words
        tt = tokens(p["title"])
        for t in terms:
            if t in words or t in tt: df[t] = df.get(t, 0) + 1
    hits = []
    for p in visible:
        if p["kind"] == "index": continue
        title = tokens(p["title"]); keys = [w for k in p["keywords"] for w in tokens(k)]; body = bodies[p["path"]]
        op = is_open(p); score = 0.0; matched = 0
        for t in terms:
            idf = math.log(1 + docs / (1.0 + df.get(t, 0)))
            s = 0.0
            if t in title: s += 4
            if op and t in keys: s += 2.5
            if op:
                tf = body.count(t)
                if tf > 0: s += 1 + math.log(tf)
            if s > 0: matched += 1
            score += s * idf
        if score <= 0: continue
        score *= 0.5 + 0.5 * matched / len(terms)
        if not op: score *= 0.4
        if p["kind"] in ("recipe", "place", "guide"): score *= 1.15
        hits.append({"path": p["path"], "title": p["title"], "kind": p["kind"], "open": op, "score": round(score, 3),
                     "snippet": snippet(plain(p) if op else p["lockedHint"], terms)})
    hits.sort(key=lambda h: (-h["score"], h["title"]))
    return hits[:mx]

def ask_offline(q):
    hits = search(q, 5)
    if not hits:
        return {"html": "<p>The archive has nothing on that. Try the name of a part, a mod or a place, for example <i>bored barrel</i> or <i>sentinel optic</i>.</p>", "hits": []}
    best = hits[0]
    sch = next((p for p in pages if listed(p) and p["kind"] == "recipe" and p["title"] == best["title"]), None)
    bestp = next(p for p in pages if p["path"] == best["path"])
    if sch is not None and sch["path"] != best["path"]:
        bestp = sch
    if not is_open(bestp):
        body = "<p><b>%s</b>: no schematic on file. %s</p>" % (htmlmod.escape(bestp["title"]), htmlmod.escape(bestp["lockedHint"]))
    else:
        body = "<p>%s</p>" % htmlmod.escape(bestp["summary"] or best["snippet"])
    seen = []; links = []
    for h in hits:
        if h["title"] in seen: continue
        seen.append(h["title"]); links.append(h)
        if len(links) == 4: break
    return {"html": body, "see": [{"path": h["path"], "title": h["title"]} for h in links], "hits": hits}

if __name__ == "__main__":
    out = {
        "known": sorted(KNOWN),
        "ask_bored_barrel": ask_offline("What do I need for a bored barrel?"),
        "ask_capacitor_cell": ask_offline("Where do micro capacitors turn up?"),
        "ask_isolation": ask_offline("Why is Tir cut off?"),
        "search_capacitor": search("capacitor", 20),
        "search_barrel": search("barrel", 20),       # round 2: has a sealed schematic among its hits
        "search_linn": search("linn", 20),           # round 2: no hits (SlatePanel.cs:180)
        "records_open": [p["path"] for p in pages if p["kind"] == "record" and listed(p)],
        "counts": {"listed": sum(1 for p in pages if listed(p)), "open": sum(1 for p in pages if is_open(p)), "all": len(pages)},
    }
    json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: (v if k in ("counts", "records_open") else None) for k, v in out.items()}))
    for k in ("ask_bored_barrel", "ask_capacitor_cell", "ask_isolation"):
        print(k, out[k]["html"], [s["title"] for s in out[k].get("see", [])])
    for h in out["search_capacitor"]:
        print(h["score"], h["title"], h["open"], h["snippet"][:90])
