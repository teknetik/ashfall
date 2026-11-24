#!/usr/bin/env python3
"""Builds the Field Slate's Ward Archive from the game data (crafting depth, PLAN.md section 6).

  python3 art/crafting_depth_20261123/wiki/build_wiki.py

Reads the catalog, crafting data, field orders, data/sources.json (where loot drops) and data/values.json (made-goods
prices, from data/apply_data.py) and writes, under unity/AthenHill/Assets/AthenHill/Resources/Slate/:
  index.json              the manifest SlateArchive reads (path, title, kind, gate, keywords, summary, resource)
  pages/<kind>__<slug>.html one page per schematic, part, place and guide, plus the index
Pages are plain HTML in the subset SlateHtml draws; they also open in a desktop browser. Never edit them by hand:
change the data or this script and run it again. Guides come from wiki/guides/*.html (hand-written, copied as they are).
Deterministic (sorted, no timestamps in pages), so re-running on unchanged data changes nothing.
"""
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "data"))
import wardata  # noqa: E402

OUT = os.path.join(wardata.ASSETS, "Resources", "Slate")
PAGES = os.path.join(OUT, "pages")
E = html.escape


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class Archive:
    def __init__(self):
        self.cat = wardata.catalog()
        self.craft = wardata.crafting()
        self.orders = {o["id"]: o for o in wardata.orders()["orders"]}
        self.items = wardata.items_by_id(self.cat)
        self.makes = wardata.output_recipe(self.craft["recipes"])
        self.src = json.load(open(os.path.join(HERE, "..", "data", "sources.json")))
        vpath = os.path.join(HERE, "..", "data", "values.json")
        self.values = {r["item"]: r for r in json.load(open(vpath))["rows"]} if os.path.exists(vpath) else {}
        self.buyers = json.load(open(vpath))["buyers"] if os.path.exists(vpath) else {}
        self.groups = [g["label"] for g in self.craft.get("groupLabels") or []]
        self.stat_labels = {s["stat"]: s for s in self.craft.get("statLabels") or []}
        self.mods = {m["itemId"]: m for m in self.craft["modifiers"]}
        self.pages = []
        # recipes that are worth a page: everything but the burn-zone breaking jobs and the vest service
        self.recipes = [r for r in self.craft["recipes"] if r["id"] != "recipe_field_vest_service"]
        self.found = self._found_at()
        self.item_pages = self._wanted_items()

    # ------------------------------------------------------------ lookups
    def item_path(self, iid):
        return "parts/" + slug(self.items[iid]["name"]) if iid in self.items else ""

    def recipe_path(self, r):
        name = self.items.get(r.get("outputItemId"), {}).get("name") or r["name"]
        if r["id"].startswith("recipe_process_"):
            name = "breaking " + r["name"]
        return "schematics/" + slug(name)

    def link_item(self, iid):
        it = self.items.get(iid)
        if not it:
            return E(iid)
        if iid not in self.item_pages:
            return E(it["name"])
        return '<a href="%s">%s</a>' % (self.item_path(iid), E(it["name"]))

    def input_item(self, inp):
        return wardata.resolve_input(inp, self.items)

    def input_label(self, inp):
        it = self.input_item(inp)
        if inp["id"] in self.items or it is None:
            return self.link_item(inp["id"])
        return "any %s (for example %s)" % (E(inp["id"].split(":")[-1].replace("_", " ")), self.link_item(it["id"]))

    def _found_at(self):
        found = {}
        for t in self.craft["lootTables"]:
            where = self.src["tables"].get(t["id"])
            if not where:
                continue
            for e in t.get("entries") or []:
                found.setdefault(e["itemId"], []).append((where["place"], where["source"], float(e.get("chance") or 0)))
        for pslug, p in self.src["places"].items():
            for iid in p["signature"]:
                lst = found.setdefault(iid, [])
                if not any(x[0] == pslug for x in lst):
                    lst.append((pslug, "salvage there", 0.0))
        return found

    def _wanted_items(self):
        """Every item that gets a page: recipe inputs and outputs, anything found at a recorded place, unlock items.
        Quest items, keys and magazines are left out (magazines are Field Supply's shelf)."""
        wanted = set()
        for r in self.recipes:
            for inp in r.get("inputs") or []:
                it = self.input_item(inp)
                if it:
                    wanted.add(it["id"])
            if r.get("outputItemId") in self.items:
                wanted.add(r["outputItemId"])
        wanted.update(self.found)
        skip = ("quest", "key", "magazine", "unique")
        return {i for i in wanted if i in self.items and not any(t in (self.items[i].get("tags") or []) for t in skip)}

    def place_link(self, pslug):
        p = self.src["places"][pslug]
        return '<a href="places/%s">%s</a>' % (pslug, E(p["name"]))

    def found_html(self, iid):
        rows = self.found.get(iid) or []
        by = {}
        for place, source, _ in rows:
            by.setdefault(place, []).append(source)
        parts = []
        for place in sorted(by, key=lambda p: list(self.src["places"]).index(p)):
            sig = iid in self.src["places"][place]["signature"]
            parts.append("%s (%s)%s" % (self.place_link(place), E(", ".join(sorted(set(by[place])))), " <b>known for it</b>" if sig else ""))
        counter = self.src.get("counters", {}).get(iid)
        if counter:
            parts.append(E(counter))
        if iid in self.makes:
            parts.append('made at the bench: <a href="%s">schematic</a>' % self.recipe_path(self.makes[iid]))
        return "; ".join(parts) if parts else "not recorded in the archive"

    def station(self, sid):
        s = self.src["stations"].get(sid) or {"name": sid, "where": ""}
        return "%s (%s)" % (s["name"], s["where"]) if s["where"] else s["name"]

    def unlock_text(self, r):
        bits = []
        for u in r.get("unlocks") or []:
            if u["type"] == "orderStart" and u["id"] in self.orders:
                bits.append("Ossa's order <i>%s</i>" % E(self.orders[u["id"]]["title"]))
            elif u["type"] == "acquireItem":
                bits.append("picking up %s" % self.link_item(u["id"]))
            elif u["type"] == "magazine":
                bits.append("the magazine %s from Field Supply" % self.link_item(u["id"]))
        for sch in r.get("requiredSchematics") or []:
            other = next((x for x in self.recipes if x["id"] == sch), None)
            if other:
                bits.append('knowing <a href="%s">%s</a>' % (self.recipe_path(other), E(other["name"])))
        return bits

    def effects(self, iid):
        m = self.mods.get(iid)
        if not m:
            return []
        out = []
        for e in m.get("effects") or []:
            lab = self.stat_labels.get(e["stat"], {}).get("label") or re.sub(r"([A-Z])", r" \1", e["stat"]).lower()
            v = e["value"]
            num = ("%+g%%" % v) if e.get("op") == "percent" else "%+g" % v
            bq = e.get("byQuality")
            if bq:
                num += " (Rough %g, Standard %g, Fine %g)" % tuple(bq)
            out.append("%s %s" % (E(lab.capitalize()), num))
        return out

    # ------------------------------------------------------------ pages
    def add(self, path, title, kind, body, gate="", hint="", keywords=(), summary=""):
        doc = ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>%s</title></head>\n<body>\n%s\n"
               "<hr><p class=\"foot\"><a href=\"index\">Archive index</a> · archive://ward/%s</p>\n</body></html>\n") % (E(title), body, path)
        res = path.replace("/", "__")
        self.pages.append({"path": path, "title": title, "kind": kind, "gate": gate, "lockedHint": hint,
                           "keywords": sorted(set(k for k in keywords if k)), "resource": "Slate/pages/" + res,
                           "summary": summary, "_html": doc, "_file": res + ".html"})

    def recipe_page(self, r):
        out_id = r.get("outputItemId")
        it = self.items.get(out_id, {})
        title = it.get("name") or r["name"]
        if r["id"].startswith("recipe_process_"):
            title = "Breaking down: " + r["name"]
        group = self.groups[r["group"]] if isinstance(r.get("group"), int) and r["group"] < len(self.groups) else ""
        rows = [("Made at", E(self.station(r["stationId"])))]
        if r.get("assembly"):
            rows.append(("How", "By hand at the bench, part by part. No timer and no shortcut."))
        else:
            rows.append(("How", "On the bench timer for now (%s s). A hands-on bench job is being drawn up." % r.get("craftSeconds")))
        if r.get("requiresWeaponId"):
            rows.append(("Works on", E(r["requiresWeaponId"].replace("weapon_", "").replace("_", " "))))
        eff = self.effects(out_id)
        if eff:
            rows.append(("Effect", "<br>".join(eff)))
        for req in r.get("requirements") or []:
            rows.append(("Needs", "%s %d" % (E(req["stat"].capitalize()), req["minimum"])))
        tools = [t for t in r.get("requiredTools") or []]
        if tools:
            rows.append(("Tools", E(", ".join(t.replace("tool:", "").replace("_", " ") for t in tools))))
        v = self.values.get(out_id)
        if v:
            buyer = {"weapon": "Brann", "component": "Brann", "armour": "Brann", "pack": "Tamsin"}[v["kind"]]
            rows.append(("Sells for", '<span class="value">%d cr</span> to %s (Standard work). The parts are worth about %d cr as salvage.' % (v["sellPrice"], buyer, v["salvage"])))
        body = ["<h1>%s</h1>" % E(title)]
        if it.get("description"):
            body.append('<p class="lede">%s</p>' % E(it["description"]))
        if group:
            body.append('<p class="muted">%s</p>' % E(group))
        body.append("<table>" + "".join("<tr><th>%s</th><td>%s</td></tr>" % (k, v_) for k, v_ in rows) + "</table>")
        body.append("<h2>Parts</h2><table><tr><th>Qty</th><th>Part</th><th>Found at</th></tr>")
        names = []
        for inp in r.get("inputs") or []:
            pi = self.input_item(inp)
            stage = ' <span class="muted">(needed later in the job)</span>' if inp.get("stage") else ""
            body.append("<tr><td>%d</td><td>%s%s</td><td>%s</td></tr>" % (inp["quantity"], self.input_label(inp), stage, self.found_html(pi["id"]) if pi else ""))
            names.append("%d %s" % (inp["quantity"], pi["name"] if pi else inp["id"]))
        body.append("</table>")
        if out_id and int(r.get("outputQuantity") or 1) > 1:
            body.append("<p>Makes %d.</p>" % r["outputQuantity"])
        unl = self.unlock_text(r)
        if unl:
            body.append("<h2>Getting the schematic</h2><p>From %s.</p>" % "; or ".join(unl))
        used = [x for x in self.recipes if any(self.input_item(i) and self.input_item(i)["id"] == out_id for i in x.get("inputs") or [])]
        if used:
            body.append("<h2>Used in</h2><ul>%s</ul>" % "".join('<li><a href="%s">%s</a></li>' % (self.recipe_path(x), E(x["name"])) for x in used))
        summary = "%s: made at %s from %s." % (title, self.station(r["stationId"]), ", ".join(names))
        if v:
            summary += " Sells for about %d cr to %s (Standard)." % (v["sellPrice"], {"pack": "Tamsin"}.get(v["kind"], "Brann"))
        places = sorted({p for inp in r.get("inputs") or [] for p, _, _ in self.found.get((self.input_item(inp) or {}).get("id"), [])})
        if places:
            summary += " Parts come from " + ", ".join(self.src["places"][p]["name"] for p in places) + "."
        kw = [title, r["name"], group, out_id] + [n.split(" ", 1)[1] for n in names] + [r["id"]]
        self.add(self.recipe_path(r), title, "recipe", "\n".join(body), gate="recipe:" + r["id"],
                 hint=r.get("lockedHint") or "", keywords=kw, summary=summary)

    def item_page(self, iid):
        it = self.items[iid]
        tags = it.get("tags") or []
        rows = []
        rar = ["Common", "Uncommon", "Rare"][int(it.get("rarity") or 0)] if int(it.get("rarity") or 0) < 3 else ""
        if rar:
            rows.append(("Rarity", rar))
        if it.get("weightKg"):
            rows.append(("Weight", "%g kg" % it["weightKg"]))
        if "made" in tags and iid in self.values:
            v = self.values[iid]
            rows.append(("Sells for", '<span class="value">%d cr</span> hand-made, Standard work' % v["sellPrice"]))
        elif it.get("sellPrice"):
            rows.append(("Sells for", "%d cr as salvage" % it["sellPrice"]))
        if it.get("partsPrice"):
            rows.append(("Counter price", "%d cr" % it["partsPrice"]))
        rows.append(("Found at", self.found_html(iid)))
        body = ["<h1>%s</h1>" % E(it["name"])]
        if it.get("description"):
            body.append('<p class="lede">%s</p>' % E(it["description"]))
        body.append("<table>" + "".join("<tr><th>%s</th><td>%s</td></tr>" % r for r in rows) + "</table>")
        used = [r for r in self.recipes if any((self.input_item(i) or {}).get("id") == iid for i in r.get("inputs") or [])]
        if used:
            body.append("<h2>Used in</h2><ul>%s</ul>" % "".join('<li><a href="%s">%s</a></li>' % (self.recipe_path(r), E(self.items.get(r.get("outputItemId"), {}).get("name") or r["name"])) for r in used))
        places = sorted({p for p, _, _ in self.found.get(iid, [])})
        if iid in self.makes:
            body.insert(2, '<p>Made at the bench: see <a href="%s">the schematic</a>.</p>' % self.recipe_path(self.makes[iid]))
        summary = "%s. %s" % (it["name"], ("Found at " + ", ".join(self.src["places"][p]["name"] for p in places) + ".") if places else "")
        if used:
            summary += " Used in " + ", ".join(self.items.get(r.get("outputItemId"), {}).get("name") or r["name"] for r in used) + "."
        if iid in self.makes:
            summary = "%s is made at the bench, not found; its schematic page lists the parts." % it["name"]
        self.add(self.item_path(iid), it["name"], "item", "\n".join(body), keywords=[it["name"], iid] + tags, summary=summary.strip())

    def place_page(self, pslug, p):
        body = ["<h1>%s</h1>" % E(p["name"]), '<p class="lede">%s</p>' % E(p["summary"])]
        body.append("<h2>Known for</h2><ul>%s</ul>" % "".join("<li>%s</li>" % self.link_item(i) for i in p["signature"] if i in self.items))
        sources = sorted({v["source"] for k, v in self.src["tables"].items() if v["place"] == pslug})
        if sources:
            body.append("<h2>What to search</h2><p>%s.</p>" % E(", ".join(sources).capitalize()))
        drops = sorted({iid for iid, lst in self.found.items() for pl, _, _ in lst if pl == pslug and iid in self.items}, key=lambda i: self.items[i]["name"])
        body.append("<h2>Everything recorded here</h2><ul>%s</ul>" % "".join("<li>%s</li>" % self.link_item(i) for i in drops))
        need = [r for r in self.recipes if any((self.input_item(i) or {}).get("id") in p["signature"] for i in r.get("inputs") or [])]
        if need:
            body.append("<h2>Schematics that need its parts</h2><ul>%s</ul>" % "".join('<li><a href="%s">%s</a></li>' % (self.recipe_path(r), E(self.items.get(r.get("outputItemId"), {}).get("name") or r["name"])) for r in need))
        summary = "%s: %s Known for %s." % (p["name"], p["summary"], ", ".join(self.items[i]["name"] for i in p["signature"] if i in self.items))
        self.add("places/" + pslug, p["name"], "place", "\n".join(body), keywords=[p["name"], pslug] + sources, summary=summary)

    def guides(self):
        for path in sorted(glob.glob(os.path.join(HERE, "guides", "*.html"))):
            text = open(path, encoding="utf-8").read()
            name = os.path.splitext(os.path.basename(path))[0]
            title = re.search(r"<h1>(.*?)</h1>", text, re.S).group(1).strip()
            summ = re.search(r'<p class="lede">(.*?)</p>', text, re.S)
            kw = re.search(r"<!-- keywords: (.*?) -->", text)
            self.add("guides/" + name, html.unescape(re.sub("<.*?>", "", title)), "guide", text.strip(),
                     keywords=(kw.group(1).split(",") if kw else []), summary=html.unescape(re.sub("<.*?>", "", summ.group(1))) if summ else "")

    def index_page(self):
        def lst(kind, key=lambda p: p["title"]):
            return "<ul>%s</ul>" % "".join('<li><a href="%s">%s</a></li>' % (p["path"], E(p["title"])) for p in sorted((x for x in self.pages if x["kind"] == kind), key=key))
        recipes = [x for x in self.pages if x["kind"] == "recipe"]
        by_group = {}
        for r in self.recipes:
            g = self.groups[r["group"]] if isinstance(r.get("group"), int) and r["group"] < len(self.groups) else "Other"
            if r["id"].startswith("recipe_process_"):
                g = "Breaking down burn-zone salvage"
            by_group.setdefault(g, []).append(self.recipe_path(r))
        body = ["<h1>Ward Archive</h1>",
                '<p class="lede">Warden field reference: the schematics you hold, the parts they need, where those parts turn up and what made work sells for. Sealed pages open when you get the schematic.</p>',
                "<h2>Guides</h2>" + lst("guide")]
        body.append("<h2>Schematics</h2>")
        for g in self.groups + ["Breaking down burn-zone salvage", "Other"]:
            paths = by_group.get(g)
            if not paths:
                continue
            ps = sorted((x for x in recipes if x["path"] in paths), key=lambda p: p["title"])
            body.append("<h3>%s</h3><ul>%s</ul>" % (E(g), "".join('<li><a href="%s">%s</a></li>' % (p["path"], E(p["title"])) for p in ps)))
        body.append("<h2>Places</h2>" + lst("place", key=lambda p: list(self.src["places"]).index(p["path"].split("/")[1])))
        body.append("<h2>Parts and salvage</h2>" + lst("item"))
        self.add("index", "Ward Archive", "index", "\n".join(body), keywords=["index", "home"], summary="The archive index.")

    def build(self):
        self.guides()
        records = [
            ("walker", "Walker contact", "scan:walker", "The field scan logged a machine moving on legs."),
            ("hover", "Hover contact", "scan:hover", "The field scan logged a machine travelling above the ground."),
            ("wheeled", "Wheeled contact", "scan:wheeled", "The field scan logged a wheeled machine."),
            ("north-dunes-wreck", "North dunes wreck survey", "scan:north_dunes_wreck", "The field scan fixes the position of the North dunes wreck to the Warden survey. The return came from the wreck itself."),
            ("basic-general", "Mira at Basic General", "npc:npc_mira", "Mira keeps the Basic General counter in Ward. Speak with her to trade."),
            ("waystation", "Waystation relay", "terminal:berms_mid", "The waystation relay can save a field position once a Warden Relay Key brings it online."),
            ("identity", "Identity conflict", "signal:identity_conflict", "The Lattice recorded a conflicting identity response in the Outer Berms. Its source is unresolved."),
        ]
        for slug, title, gate, note in records:
            self.add("records/" + slug, title, "record", "<h1>%s</h1><p>%s</p>" % (E(title), E(note)), gate=gate, summary=note)
        for r in self.recipes:
            self.recipe_page(r)
        for iid in sorted(self.item_pages):
            self.item_page(iid)
        for pslug, p in self.src["places"].items():
            self.place_page(pslug, p)
        self.index_page()
        return self

    def write(self):
        os.makedirs(PAGES, exist_ok=True)
        keep = set()
        for p in self.pages:
            path = os.path.join(PAGES, p["_file"])
            keep.add(p["_file"])
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != p["_html"]:
                open(path, "w", encoding="utf-8").write(p["_html"])
        for old in glob.glob(os.path.join(PAGES, "*.html")):
            if os.path.basename(old) not in keep:
                os.remove(old)
                if os.path.exists(old + ".meta"):
                    os.remove(old + ".meta")
        manifest = {"generated": "build_wiki.py", "home": "index",
                    "pages": [{k: v for k, v in p.items() if not k.startswith("_")} for p in sorted(self.pages, key=lambda x: x["path"])]}
        text = json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
        mpath = os.path.join(OUT, "index.json")
        if not os.path.exists(mpath) or open(mpath, encoding="utf-8").read() != text:
            open(mpath, "w", encoding="utf-8").write(text)
        counts = {}
        for p in self.pages:
            counts[p["kind"]] = counts.get(p["kind"], 0) + 1
        dup = [p["path"] for p in self.pages if [x["path"] for x in self.pages].count(p["path"]) > 1]
        if dup:
            raise SystemExit("duplicate page paths: %s" % sorted(set(dup)))
        print("wrote %d pages %s to %s" % (len(self.pages), counts, os.path.relpath(OUT, wardata.REPO)))


if __name__ == "__main__":
    Archive().build().write()
