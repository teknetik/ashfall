"""The first start (CityState.LatticeBoot), round 2: the boot overlay lattice-boot-overlay on the HUD document, full
screen. Lines from LatticeShell.BootLines (LatticeShell.cs:245-248, canon lore.md:99-106) and the module lines
(LatticeShell.Tick, :798); skip hint (:431); timings GameSession.cs:676-685 and CityHud bootHudStage (CityHud.cs:566).
Placed right of centre so that, in third person at the spawn, nothing covers the colonist. Over the scene with no plate:
every glyph keeps the dark halo, and a local scrim (a stretched texture) sits behind the log."""
import math
from common import C, esc, icon, kc, t, write

LINES = ["OPTICAL INTERFACE DETECTED", "NEURAL LINK: DEGRADED", "EXTERNAL PROCESSOR: SEARCHING", "LATTICE INTERFACE DETECTED", "LINKING...", "LATTICE ONLINE"]
# presentation only: a glyph and tones per line index (static, parallel to LatticeShell.BootLines)
LOOK = [("eye", "mint", "white"), ("warning", "amber", "amber-text"), ("signal-1", "amber", "amber-text"), ("check", "mint", "white"),
        ("link", "cyan", "cyan-bright"), ("check", "mint", "mint")]
MODULES = ["CARTOGRAPHY · MODULE NOT INSTALLED", "THREAT ANALYSIS · MODULE NOT INSTALLED"]
X0, Y0 = 1166, 446          # the ring's centre is (X0, Y0 + 96); the log starts at X0 + 76
SCRIM = (1430, 600, 440, 260)   # centre x, y and radii of lattice-boot-scrim (a stretched texture)


def ring(lit, total=6, cx=X0, cy=Y0 + 96):
    # ArcSegments stand-in: two concentric rings, six blocks (one per boot line) lit clockwise from the top; mint when all are lit
    r1, r2 = 54, 44
    s = '<svg width="1920" height="1080" style="position:absolute;left:0;top:0">'
    for r, w in ((r1, 1), (r2, 2)):
        s += '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="rgba(2,8,9,.55)" stroke-width="%d"/>' % (cx, cy, r, w + 3)
        s += '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="%d"/>' % (cx, cy, r, C["cyan"], w)
    rm, gap = (r1 + r2) / 2, 4.0
    for i in range(total):
        a0, a1 = -90 + i * 60 + gap, -90 + (i + 1) * 60 - gap
        p0 = (cx + rm * math.cos(math.radians(a0)), cy + rm * math.sin(math.radians(a0)))
        p1 = (cx + rm * math.cos(math.radians(a1)), cy + rm * math.sin(math.radians(a1)))
        on = i < lit
        col = C["mint"] if (on and lit == total) else (C["cyan"] if on else C["cyan-faint"])
        s += '<path d="M%.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" fill="none" stroke="rgba(2,8,9,.5)" stroke-width="10"/>' % (p0[0], p0[1], rm, rm, p1[0], p1[1])
        s += '<path d="M%.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" fill="none" stroke="%s" stroke-width="7"/>' % (p0[0], p0[1], rm, rm, p1[0], p1[1], col)
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        x0, y0, x1, y1 = cx + dx * 10, cy + dy * 10, cx + dx * 24, cy + dy * 24
        s += '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="rgba(2,8,9,.6)" stroke-width="4"/><line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1.5"/>' % (x0, y0, x1, y1, x0, y0, x1, y1, C["cyan-bright"])
    s += "</svg>"
    return s


def log(n, modules, larger=False, newest=True):
    rh = 42 if larger else 34
    s = '<div id="lattice-boot-log" style="position:absolute;left:%dpx;top:%dpx;width:660px">' % (X0 + 76, Y0 - (18 if larger else 0))
    for i in range(n):
        ic, itone, ttone = LOOK[i]
        last = newest and i == n - 1 and not modules
        s += ('<div class="row" style="height:%dpx;gap:12px">' % rh + icon(ic, 25 if larger else 20, itone, halo=True)
              + t(LINES[i], "label", ttone)
              + ('<div style="width:30px;height:4px;background:%s;margin-left:4px;border:1px solid rgba(2,8,9,.5)"></div>' % C["cyan-bright"] if last else "")
              + "</div>")
    if modules:
        s += '<div style="height:12px"></div>'
        for m in MODULES:
            s += ('<div class="row" style="height:%dpx;gap:12px">' % (32 if larger else 26) + icon("module", 23 if larger else 18, "white-dim", halo=True)
                  + t(m, "caption", "white-dim") + "</div>")
    s += ('<div class="row" id="lattice-boot-skip" style="margin-top:%dpx">' % (18 if larger else 16) + kc("Any key")
          + '<span class="t" style="margin-left:8px;font-family:var(--af-font-text);font-weight:400;font-size:var(--af-type-count-size);color:%s">Skip</span>' % C["white"] + "</div>")
    s += "</div>"
    return s


def vignette(strength):
    # stand-in for a stretched texture (lattice-boot-vignette): dark at the edges, open in the middle
    return ('<div style="position:absolute;inset:0;background:radial-gradient(ellipse 64%% 60%% at 50%% 50%%, rgba(2,8,9,0) 34%%, rgba(2,8,9,%.2f) 74%%, rgba(2,8,9,%.2f) 100%%)"></div>'
            % (strength * .7, strength))


def scrim(alpha=0.80):
    # stand-in for a stretched texture (lattice-boot-scrim): an elliptical falloff of the halo colour behind the log and
    # the ring, alpha 0.78 at the centre, 0.72 at half the radius, 0.45 at 80 %, 0 at the edge; no visible rectangle
    cx, cy, rx, ry = SCRIM
    return ('<div id="lattice-boot-scrim" style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;'
            'background:radial-gradient(ellipse 50%% 50%% at 50%% 50%%, rgba(2,8,9,%.2f) 0%%, rgba(2,8,9,%.2f) 50%%, rgba(2,8,9,%.2f) 80%%, rgba(2,8,9,0) 100%%)"></div>'
            % (cx - rx, cy - ry, 2 * rx, 2 * ry, alpha, alpha * .95, alpha * .62))


def annot(x, y, w, h, text, above=False):
    ly = y - 26 if above else y + h + 4
    return ('<div style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;border:1.5px dashed rgba(207,251,255,.55)"></div>' % (x, y, w, h)
            + '<div class="annot" style="left:%dpx;top:%dpx">%s</div>' % (x, ly, esc(text)))


def board(n, modules, stage, vign, larger=False, reduced=False, notes=True, frame="frame-boot-1700.png", text=True):
    inner = '<div style="position:absolute;inset:0;background:url(\'../assets/%s\') 0 0/1920px 1080px"></div>' % frame
    inner += vignette(vign) + scrim()
    inner += '<div id="lattice-boot-overlay" class="%s" style="position:absolute;inset:0;%s">' % ("af-larger-text" if larger else "", "" if text else "visibility:hidden")
    inner += ring(n) + log(n, modules, larger, newest=not reduced)
    inner += "</div>"
    if notes:
        regions = [(1, 20, 20, 330, 120, "board note · HUD stage 1 at 1.35 s: identity", False), (2, 600, 8, 720, 56, "stage 2 at 1.83 s: compass", False),
                   (3, 20, 150, 400, 250, "stage 3 at 2.31 s: mission block", False), (4, 600, 975, 720, 80, "stage 4 at 2.79 s: hotbar", True)]
        for st, x, y, w, h, txt, above in regions:
            if stage >= st:
                inner += annot(x, y, w, h, txt, above)
    return inner


def boards():
    out = []
    out.append(write("boot-1-early", "First start, 1.2 s", board(3, False, 0, .78), 1920, 1080))
    out.append(write("boot-2-complete", "First start, complete", board(6, True, 4, .45), 1920, 1080))
    out.append(write("boot-3-reduced-larger", "First start, Reduced Motion and Larger Text", board(6, True, 4, .45, larger=True, reduced=True), 1920, 1080))
    # checks (png/check): the complete log over a bright 13:00 frame, and both frames with the lettering hidden (for the
    # contrast measurement against the brightest pixel under each line)
    out.append(write("check-boot-2-over-1300", "First start over 13:00 (check)", board(6, True, 4, .45, notes=False, frame="frame-day-1300.png"), 1920, 1080))
    out.append(write("check-boot-2-bg-1700", "First start backdrop only (check)", board(6, True, 4, .45, notes=False, text=False), 1920, 1080))
    out.append(write("check-boot-2-bg-1300", "First start backdrop only over 13:00 (check)", board(6, True, 4, .45, notes=False, frame="frame-day-1300.png", text=False), 1920, 1080))
    out.append(write("check-boot-3-bg-1700", "First start Larger Text backdrop only (check)", board(6, True, 4, .45, larger=True, reduced=True, notes=False, text=False), 1920, 1080))
    return out
