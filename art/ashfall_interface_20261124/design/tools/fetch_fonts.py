#!/usr/bin/env python3
"""Fetch candidate typefaces from the official Google Fonts repository.

Only https://github.com/google/fonts is used, pinned to one commit so the set can be
rebuilt exactly. Files land in <design>/type-match/candidates/<family dir>/ together with
the family's OFL.txt and a manifest (candidates/manifest.json) holding every URL, size and
SHA-256.

usage: python3 fetch_fonts.py <candidates dir>
"""
import hashlib
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO_SHA = "3f24ccf123f3c50f72b96d3e15704fe629d2df5d"  # google/fonts main, 24 Nov 2026
RAW = "https://raw.githubusercontent.com/google/fonts/%s/ofl" % REPO_SHA
BLOB = "https://github.com/google/fonts/blob/%s/ofl" % REPO_SHA

# Directory names under ofl/. The first block is the list given in the task, the second
# block is what was added because the concept lettering is DIN-like.
FAMILIES = [
    # task list
    "rajdhani", "saira", "sairasemicondensed", "barlow", "barlowsemicondensed",
    "chakrapetch", "oxanium", "exo2", "titilliumweb", "electrolize", "jura",
    "sharetechmono", "jetbrainsmono", "ibmplexmono",
    # added: DIN-like and neighbouring technical sans
    "barlowcondensed", "sairacondensed", "sofiasans", "sofiasanssemicondensed",
    "sofiasanscondensed", "robotocondensed", "blinker", "overpass",
    "encodesanssemicondensed", "encodesanscondensed", "ropasans", "carroisgothic",
    "sharetech", "abel", "ibmplexsanscondensed", "mako", "gudea", "play", "scada",
    "strait", "b612", "archivonarrow", "ptsansnarrow", "anekLatin", "aneklatin",
    "pragatinarrow", "mavenpro", "bai jamjuree", "baijamjuree", "kanit",
    # added: monospaced, for the numeric contingency
    "robotomono", "overpassmono", "redhatmono", "b612mono", "dmmono", "chivomono",
    "azeretmono",
]
WEIGHTS = {300, 400, 500, 600, 700}
UA = {"User-Agent": "font-fetch/1.0"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def parse_metadata(text):
    fonts = []
    for block in re.findall(r"fonts\s*\{(.*?)\n\}", text, flags=re.S):
        entry = {}
        for key in ("name", "style", "filename", "post_script_name", "full_name"):
            m = re.search(r'\b%s:\s*"([^"]*)"' % key, block)
            if m:
                entry[key] = m.group(1)
        m = re.search(r"\bweight:\s*(\d+)", block)
        if m:
            entry["weight"] = int(m.group(1))
        fonts.append(entry)
    axes = []
    for block in re.findall(r"axes\s*\{(.*?)\n\}", text, flags=re.S):
        tag = re.search(r'tag:\s*"([^"]*)"', block)
        lo = re.search(r"min_value:\s*([-\d.]+)", block)
        hi = re.search(r"max_value:\s*([-\d.]+)", block)
        if tag:
            axes.append({"tag": tag.group(1),
                         "min": float(lo.group(1)) if lo else None,
                         "max": float(hi.group(1)) if hi else None})
    lic = re.search(r'^license:\s*"([^"]*)"', text, flags=re.M)
    name = re.search(r'^name:\s*"([^"]*)"', text, flags=re.M)
    return {"name": name.group(1) if name else None,
            "license": lic.group(1) if lic else None,
            "fonts": fonts, "axes": axes}


def main():
    out = pathlib.Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "manifest.json"
    manifest = {"repository": "https://github.com/google/fonts", "commit": REPO_SHA,
                "families": {}}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
    for family in FAMILIES:
        if " " in family or family != family.lower():
            continue  # typing slips in the list above; directory names are lower-case
        if family in manifest["families"]:
            print("have", family)
            continue
        base = "%s/%s" % (RAW, family)
        try:
            meta_raw = get(base + "/METADATA.pb").decode("utf-8")
        except urllib.error.HTTPError as exc:
            print("skip %s: METADATA.pb %s" % (family, exc.code))
            continue
        meta = parse_metadata(meta_raw)
        if meta["license"] != "OFL":
            print("skip %s: licence %s" % (family, meta["license"]))
            continue
        fdir = out / family
        fdir.mkdir(exist_ok=True)
        files = []
        variable = bool(meta["axes"])
        wanted = [f for f in meta["fonts"] if f.get("style") == "normal"
                  and (variable or f.get("weight") in WEIGHTS)]
        names = sorted({f["filename"] for f in wanted})
        for fname in names + ["OFL.txt"]:
            url = "%s/%s" % (base, urllib.parse.quote(fname))
            try:
                data = get(url)
            except urllib.error.HTTPError as exc:
                print("  miss %s/%s: %s" % (family, fname, exc.code))
                continue
            (fdir / fname).write_bytes(data)
            files.append({"file": fname, "url": url,
                          "page": "%s/%s/%s" % (BLOB, family, urllib.parse.quote(fname)),
                          "bytes": len(data),
                          "sha256": hashlib.sha256(data).hexdigest()})
            time.sleep(0.15)
        manifest["families"][family] = {
            "name": meta["name"], "license": meta["license"], "variable": variable,
            "axes": meta["axes"],
            "fonts": [f for f in meta["fonts"] if f.get("filename") in names],
            "files": files,
        }
        manifest_path.write_text(json.dumps(manifest, indent=1) + "\n")
        print("got %-26s %-28s %s %d files" % (family, meta["name"],
                                              "variable" if variable else "static", len(files)))
    print("manifest:", manifest_path)


if __name__ == "__main__":
    main()
