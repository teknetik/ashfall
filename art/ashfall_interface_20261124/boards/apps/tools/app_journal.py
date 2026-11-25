"""The Journal application body (CityState.Journal, JournalPanel), round 2 on the 870 x 563 panel. Strings from
QuestJournal.cs, WardFieldOrders.asset, FreightInvestigation.cs, FreightFieldNotes.cs, CityCatalog.asset (notes)."""
from common import C, cf, esc, icon, kc, t, scroll, hint, workspace, write

LIST_W = 296


def hints(track=True, notes=False):
    # CityHud.cs:421 "↑↓ · Mission     T · Track     J / Esc · Close". Proposed (presentation): the line follows the
    # page: on Ward notes "Wheel · Scroll     J / Esc · Close" (T and ↑↓ do nothing there, JournalPanel.cs:51, :67);
    # with the selected mission complete or pinned, T does nothing (QuestJournal.cs:79; JournalPanel.cs:180, :184), so
    # "T · Track" is not offered (RULES 3).
    if notes:
        return [hint([], "Scroll", "E", mouse="mouse-wheel")]
    out = [hint([["↑", "↓"]], "Mission", "E")]
    if track:
        out.append(hint(["T"], "Track", "D"))
    return out


def tabs(notes, focus=None, larger=False):
    def tab(label, eid, on, foc):
        return cf(t(label, "caption", "white" if on or foc else "white-dim", "glow-white" if on else ""),
                  cuts="6 6 0 0", lw=2.5 if foc else 1.5, tone="white" if foc else ("cyan" if on else "cyan-faint"),
                  fill="cyan-faint" if on else "none", eid=eid, cls="row",
                  style="height:100%%;padding:0 16px;margin-right:4px")
    h = 36 if larger else 30
    return ('<div id="journal-tabs" class="row" style="height:%dpx;border-bottom:1px solid #23444A;margin-bottom:10px;align-items:stretch">' % h
            + tab("MISSIONS", "journal-tab-missions", not notes, focus == "tab-missions") + tab("WARD NOTES", "journal-tab-notes", notes, focus == "tab-notes") + "</div>")


def row(m, selected, focus, tracked, larger):
    done = m.get("complete")
    if done:
        mark = icon("check", 18, "mint")
    elif tracked:
        mark = icon("objective", 18, "amber")
    else:
        mark = icon("waypoint", 18, "cyan")
    edge = "border-left:3px solid %s;" % C["amber"] if tracked else ""
    inner = ('<div class="row" style="height:100%;gap:10px">' + mark + '<div class="col grow">'
             + t(m["title"], "bodym", "white" if (selected or focus or not done) else "white-dim")
             + t(m["giver"].upper(), "caption", "amber-text" if tracked else ("grey" if done else "white-dim")) + "</div></div>")
    return cf(inner, cuts="0 8 0 8", lw=2.5 if focus else (1.5 if selected else 1), tone="white" if focus else ("cyan" if selected else "cyan-faint"),
              fill="cyan-faint" if selected else "cell", eid="journal-mission-" + m["id"], cls="kf" if focus else "",
              style="height:%dpx;padding:0 10px;margin-bottom:4px;%s" % (60 if larger else 48, edge))


def mission_list(active, completed, selected, tracked, focus, larger, h, at=0):
    s = '<div class="sec-h">' + t("ACTIVE", "caption") + "</div>"
    for m in active:
        s += row(m, m["id"] == selected, m["id"] == focus, m["id"] == tracked, larger)
    if completed:
        s += '<div class="sec-h" style="margin-top:6px">' + t("COMPLETED", "caption") + "</div>"
        for m in completed:
            s += row(m, m["id"] == selected, m["id"] == focus, False, larger)
    return scroll('<div class="col">' + s + "</div>", eid="journal-list", at=at, style="width:%dpx;height:%dpx;flex-shrink:0" % (LIST_W, h))


def step_row(text, state):
    if state == "done":
        ic, tone = icon("checkbox-done", 18, "mint"), "white-dim"
    elif state == "current":
        ic, tone = icon("objective", 18, "amber"), "white"
    else:
        ic, tone = icon("checkbox-empty", 18, "grey"), "white-dim"
    bar = "border-left:2px solid %s;" % C["amber"] if state == "current" else "border-left:2px solid transparent;"
    return ('<div class="journal-step row" style="align-items:flex-start;gap:8px;padding:3px 0 3px 8px;%s%s">' % (bar, "background:rgba(242,170,69,.08);" if state == "current" else "")
            + '<div style="padding-top:2px">' + ic + "</div>" + t(text, "body", tone, "wrap grow") + "</div>")


def chip(status):
    return {"TRACKED": '<span class="chip amber" id="journal-status">%sTRACKED</span>' % icon("objective", 14, "amber"),
            "ACTIVE": '<span class="chip" id="journal-status">%sACTIVE</span>' % icon("waypoint", 14, "cyan"),
            "COMPLETE": '<span class="chip grey" id="journal-status">%sCOMPLETE</span>' % icon("check", 14, "mint")}[status]


def detail(d, larger, h):
    s = '<div class="row" style="justify-content:space-between;align-items:flex-start;gap:12px">' + t(d["title"].upper(), "heading", "white", "glow-white wrap grow", eid="journal-title") + chip(d["status"]) + "</div>"
    s += t(d["meta"].upper(), "caption", "white-dim", "wrap", eid="journal-meta", style="margin:2px 0 6px")
    s += '<div class="sec-h">' + t("BRIEFING", "caption") + "</div>"
    s += t(d["summary"], "body", "white", "wrap", eid="journal-summary", style="margin-bottom:4px")
    s += '<div class="sec-h">' + t("OBJECTIVES", "caption") + "</div>"
    s += '<div id="journal-steps" class="col" style="margin-bottom:4px">' + "".join(step_row(x, st) for x, st in d["steps"]) + "</div>"
    if d.get("now"):
        s += '<div class="sec-h">' + icon("waypoint", 16, "amber") + t("NOW", "caption") + "</div>"
        s += t(d["now"], "body", "white", "wrap", eid="journal-now", raw=True, style="margin-bottom:4px")
    if d.get("reward"):
        s += '<div class="sec-h">' + t("REWARD", "caption") + "</div>"
        s += '<div class="row" style="gap:8px;margin-bottom:6px;align-items:flex-start">' + '<div style="padding-top:2px">' + icon("credits", 16, "amber") + "</div>" + t(d["reward"], "body", "amber-text", "wrap grow", eid="journal-reward") + "</div>"
    if d.get("track"):
        label, enabled, foc = d["track"]
        # RULES 3: unavailable = the whole control at 0.45, the state's own icon (pin), no KeyCap; the game holds no
        # reason string beyond the label "Tracking this mission" (JournalPanel.cs:183), so no reason line is written
        inner = ('<div class="row" style="gap:8px">' + icon("objective" if enabled else "pin", 16, "amber" if enabled else "white-dim")
                 + t(label, "body", "white") + "</div>" + (kc("T") if enabled else ""))
        s += cf(inner, cuts="0 10 0 10", lw=2.5 if foc else 1.5, tone="white" if foc else "cyan", fill="cyan-faint" if foc else "raised",
                cls="btn" + ("" if enabled else " dis"), eid="journal-track",
                style="width:%s;margin-bottom:4px" % ("100%" if larger else "320px"))
    return scroll('<div class="col" style="padding-left:16px">' + s + "</div>", eid="journal-detail", at=d.get("at", 0),
                  style="flex:1 1 0;min-width:0;height:%dpx;border-left:1px solid #23444A" % h)


def missions_body(st, larger=False):
    bh = 389 if larger else 407
    h = bh - (46 if larger else 40)
    return (tabs(False, st.get("tabfocus"), larger) + '<div id="journal-missions" class="row" style="align-items:stretch;height:%dpx;gap:10px">' % h
            + mission_list(st["active"], st["completed"], st["selected"], st["tracked"], st.get("focus"), larger, h, st.get("list_at", "focus" if st.get("focus") else 0))
            + detail(st["detail"], larger, h) + "</div>")


SKETCH = ('<svg viewBox="0 0 100 100" preserveAspectRatio="none" width="100%" height="100%" style="position:absolute;inset:0">'
          '<polyline points="3,49 9,40 14,42 18,54 23,40 31,35 39,44 55,42 68,48 78,52 96,47" fill="none" stroke="#AB9C7A" stroke-width="1.5" vector-effect="non-scaling-stroke"/>'
          '<polyline points="43,59 40,29 46,31" fill="none" stroke="#E0BD78" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'
          '<polyline points="42,41 45,38" fill="none" stroke="#E0BD78" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'
          '<polyline points="42,45 45,42" fill="none" stroke="#E0BD78" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'
          '<polyline points="17,56 20,59" fill="none" stroke="#E0BD78" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'
          '<polyline points="78,59 80,53 88,53 91,59 78,59" fill="none" stroke="#E0BD78" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'
          '<polyline points="81,52 83,45 86,46 88,52" fill="none" stroke="#E0BD78" stroke-width="2.5" vector-effect="non-scaling-stroke"/></svg>')


def notes_body(st, larger=False):
    bh = 389 if larger else 407
    h = bh - (46 if larger else 40)
    s = tabs(True, "tab-notes", larger)
    left = '<div class="col" style="width:370px;flex-shrink:0">'
    cap = lambda txt, l, tp: t(txt, "caption", "amber-text", style="position:absolute;left:%d%%;top:%d%%" % (l, tp))
    left += cf('<div id="freight-sketch" style="position:relative;width:100%;height:100%">' + SKETCH
               + cap("FREIGHT · THIRD NIGHT", 3, 3) + cap("WASH NOTCH", 4, 66) + cap("LEANING SPAR", 38, 66) + cap("CAIRN", 77, 66) + "</div>",
               cuts="10 0 10 0", lw=1, tone="amber-dim", fill="rgba(30,24,14,0.55)", style="height:160px;padding:0;margin-bottom:10px")
    left += cf('<div class="row" style="gap:8px">' + icon("scan", 18, "cyan") + t("Lattice · Where have I seen this stamp?", "body", "white") + "</div>",
               cuts="0 10 0 10", lw=1.5, tone="cyan", fill="raised", cls="btn", eid="journal-freight-stamp", style="margin-bottom:8px")
    left += ('<div class="row" style="align-items:flex-start;gap:8px;border-left:2px solid %s;padding-left:10px">' % C["cyan-dim"]
             + icon("link", 16, "cyan") + t(st["stamp_answer"], "body", "cyan-bright", "wrap grow", eid="journal-freight-answer") + "</div>")
    left += "</div>"
    right = '<div id="journal-notes-text" class="col grow">'
    for src, finding in st["entries"]:
        right += ('<div style="margin-bottom:10px">' + '<div class="row" style="gap:6px">' + icon("journal", 16, "amber") + t(src.upper(), "caption", "amber-text") + "</div>"
                  + t(finding, "body", "white", "wrap") + "</div>")
    right += '<div class="sec-h" style="margin-top:2px">' + t("WARD NOTES", "caption") + "</div>"
    right += t(st["ward_notes"], "body", "white-dim", "wrap")
    right += "</div>"
    s += scroll('<div class="row" style="align-items:flex-start;gap:16px">' + left + right + "</div>", eid="journal-notes", style="height:%dpx" % h)
    return s


CAMP_BRIEF = "Find the dead scavenger's camp in the Outer Berms, north-west of the gate, and search it."
CHARGE_BRIEF = "Two micro capacitors (the scavenger's kit had a pair; scrap drones carry more) and two measures of scrap alloy: fabricate and fit the Salvaged Capacitor Cell."
ARRIVAL_BRIEF = ("Linn asked you to meet her on the hill. Find your feet in Ward: climb to the Hill Tree, meet the colonists who keep the city running, "
                 "trade at Basic General and open a link from the Lattice Jack.")
FREIGHT_BRIEF = "A scavenger marked a freight route that still has a worker and an unclaimed consignment."
AMBER = '<span style="color:#F4CF8E">%s</span>'
M = lambda i, title, giver, complete=False: {"id": i, "title": title, "giver": giver, "complete": complete}

# The save of journal-1: Arrival open, the primer and Steady Hands done, field order 2 issued, Med Run open, Home started.
SAVE_A = dict(active=[M("arrival", "Arrival in Ward", "Linn"), M("order:order_scavenger_camp", "The Scavenger's Camp", "Warden Ossa"),
                      M("errand:order_med_run", "Med Run", "Tamsin"), M("home", "A Roof in Ward", "Linn")],
              completed=[M("primer", "Warden's Primer", "Warden Ossa", True), M("order:order_steady_hands", "Steady Hands", "Warden Ossa", True)])
DETAIL_CAMP = dict(title="The Scavenger's Camp", meta="Warden Ossa · Outer Berms · field order 2 of 13", status="TRACKED",
                   summary=CAMP_BRIEF, steps=[("Recover the Scavenger's Notebook", "current")],
                   now=esc(CAMP_BRIEF) + "<br>" + AMBER % "SCAVENGER'S CAMP · 44 m · on your compass",
                   reward="10 credits", track=("Keep tracking this mission", True, False))


def boards(ctx_frames):
    out = []
    A = dict(SAVE_A, selected="order:order_scavenger_camp", tracked="order:order_scavenger_camp", focus=None, detail=DETAIL_CAMP)
    body = missions_body(A)
    out.append(write("journal-1-missions", "Journal: missions, tracked order", workspace("journal", body, hints())))

    # B: the player pinned Keep the Charge (Track is refused: "Tracking this mission", disabled); keyboard focus on its
    # row; the detail scrolled to its end with the wheel (focus stays on the row)
    gather = ('Collect for the Salvaged Capacitor Cell:<br><span style="color:#A2B1B3">• Any capacitor 2/2</span><br>• Scrap Alloy 0/2'
              + "<br>" + AMBER % "MACHINE DEPOT · 105 m · on your compass")
    Bsave = dict(active=[M("arrival", "Arrival in Ward", "Linn"), M("order:order_keep_charge", "Keep the Charge", "Warden Ossa"),
                         M("errand:order_med_run", "Med Run", "Tamsin"), M("home", "A Roof in Ward", "Linn"),
                         M("freight", "A Receiver Unlisted", "Scavenger's notebook")],
                 completed=[M("primer", "Warden's Primer", "Warden Ossa", True), M("order:order_steady_hands", "Steady Hands", "Warden Ossa", True),
                            M("order:order_scavenger_camp", "The Scavenger's Camp", "Warden Ossa", True)])
    B = dict(Bsave, selected="order:order_keep_charge", tracked="order:order_keep_charge", focus="order:order_keep_charge",
             detail=dict(title="Keep the Charge", meta="Warden Ossa · Outer Berms · field order 3 of 13", status="TRACKED",
                         summary=CHARGE_BRIEF, steps=[("Gather the parts", "current"), ("Build and fit the Salvaged Capacitor Cell at Brann's bench", "todo")],
                         now=gather, reward="20 credits", track=("Tracking this mission", False, False), at="end"))
    out.append(write("journal-2-pinned-focus", "Journal: pinned, Track unavailable, keyboard focus",
                     workspace("journal", missions_body(B), hints(track=False), notice=("info", "Tracking Keep the Charge."), telemetry="LINK DEGRADED · WARD · 17:00")))

    # C: Ward notes after the scavenger's notebook, the cairn and Pell's manifest
    C_ = dict(stamp_answer="Node 07. Pell matched the mark on the scavenger’s sketch to a consignment in the dock ledger.",
              entries=[("Scavenger’s last page", "Three nights, the same worker. Match the two strokes in the drawing to the leaning spar at the survey cairn."),
                       ("Survey cairn", "The notch in the wash aligns with the old loading rail. The pencil marks record a freight route."),
                       ("Pell’s manifest", "Pell found the same stamp in the Node 07 tally. The receiver’s name is missing, but the consignment still has a loading rail.")],
              ward_notes="Meet the colonists, trade at Basic General, and establish a Lattice link. WASD or arrows move; Shift runs; the mouse turns the camera (hold Left Alt for a pointer). The mouse wheel zooms into first person. E interacts. Tab opens the field pack and J the journal. Esc closes a panel or pauses. R returns to East Gate.")
    out.append(write("journal-3-ward-notes", "Journal: Ward notes", workspace("journal", notes_body(C_), hints(notes=True), telemetry="LINK DEGRADED · WARD · 17:00")))

    # D: a new game (the fewest missions: QuestJournal always builds Arrival and, with the primer, its mission)
    D = dict(active=[M("arrival", "Arrival in Ward", "Linn"), M("primer", "Warden's Primer", "Warden Ossa")], completed=[],
             selected="arrival", tracked="arrival",
             detail=dict(title="Arrival in Ward", meta="Linn · Ward · the hill and the market avenue", status="TRACKED", summary=ARRIVAL_BRIEF,
                         steps=[("Reach the Hill Tree", "current"), ("Meet the colonists · 0/4 conversations", "todo"), ("Buy a water flask at Basic General", "todo"),
                                ("Sell your scrap at Basic General", "todo"), ("Use the Lattice Jack", "todo")],
                         now="Reach the Hill Tree." + "<br>" + AMBER % "HILL TREE · 43 m · on your compass",
                         reward="A place on the hill.", track=("Keep tracking this mission", True, False)))
    out.append(write("journal-4-new-game", "Journal: new game", workspace("journal", missions_body(D), hints(), telemetry="LINK DEGRADED · WARD · 17:00", credits="25", carry="4.1 / 30 kg")))

    # E: Larger Text, a reachable late save (QuestJournal.Rebuild order: Arrival, Primer, orders, errands, Home,
    # freight): field order 11 Long Arm current, orders 1-10 complete; Med Run done, Word from the Karaveen open; the
    # home leased and used; A Receiver Unlisted open and tracked (AutoTrack prefers the freight mission).
    E_active = [M("order:order_long_arm", "Long Arm", "Warden Ossa"), M("errand:errand_karaveen_letter", "Word from the Karaveen", "Nadje"),
                M("freight", "A Receiver Unlisted", "Scavenger's notebook")]
    E_done = [M("arrival", "Arrival in Ward", "Linn", True), M("primer", "Warden's Primer", "Warden Ossa", True)] + [
        M("order:" + i, n, "Warden Ossa", True) for i, n in [("order_steady_hands", "Steady Hands"), ("order_scavenger_camp", "The Scavenger's Camp"),
                                                             ("order_keep_charge", "Keep the Charge"), ("order_kit_helmet", "Warden Kit: Helm"),
                                                             ("order_bore_true", "Bore It True"), ("order_nothing_off_the_shelf", "Nothing Off the Shelf"),
                                                             ("order_depot_foreman", "The Depot Foreman"), ("order_kit_arms", "Warden Kit: Bracers"),
                                                             ("order_kit_hands", "Warden Kit: Gloves"), ("order_kit_legs", "Warden Kit: Leg Plates")]] + [
        M("errand:order_med_run", "Med Run", "Tamsin", True), M("home", "A Roof in Ward", "Linn", True)]
    E = dict(active=E_active, completed=E_done, selected="freight", tracked="freight", focus=None,
             detail=dict(title="A Receiver Unlisted", meta="Scavenger's notebook · Ward · Outer Berms", status="TRACKED", summary=FREIGHT_BRIEF,
                         steps=[("Read the scavenger's last page.", "done"),
                                ("At the freight survey cairn, face the leaning spar and compare the sketch (J → Ward Notes).", "current"),
                                ("Follow the worker route, or ask Pell about the manifest.", "todo"),
                                ("Collect the pump seals from the freight box.", "todo"),
                                ("Hear Oren's need for seals at the ration court.", "todo"),
                                ("Find Daro and hear what the Karaveen need.", "todo"),
                                ("Deliver first to the ration court or to the Karaveen cart at Node 07.", "todo")],
                         now="At the freight survey cairn, face the leaning spar and compare the sketch (J → Ward Notes)." + "<br>"
                             + AMBER % "FREIGHT SURVEY CAIRN · 15 m · on your compass",
                         reward="First pump-seal delivery", track=("Keep tracking this mission", True, False)))
    out.append(write("journal-5-larger-longest", "Journal: Larger Text, a late save, longest strings",
                     workspace("journal", missions_body(E, True), hints(), larger=True, credits="415", carry="27.9 / 30 kg", ncu="NCU 5 / 6",
                               telemetry="LINK NOMINAL · OUTER BERMS · 17:00")))

    # F: a completed mission selected (journal-2's save, The Scavenger's Camp focused): COMPLETE, no NOW, no Track
    F = dict(Bsave, selected="order:order_scavenger_camp", tracked="order:order_keep_charge", focus="order:order_scavenger_camp",
             detail=dict(title="The Scavenger's Camp", meta="Warden Ossa · Outer Berms · field order 2 of 13", status="COMPLETE",
                         summary=CAMP_BRIEF, steps=[("Recover the Scavenger's Notebook", "done")], reward="10 credits"))
    out.append(write("journal-6-completed", "Journal: a completed mission selected",
                     workspace("journal", missions_body(F), hints(track=False), telemetry="LINK DEGRADED · WARD · 17:00")))

    # in context (the frame's own HUD shows The Scavenger's Camp tracked with Med Run and Node 07 Manifest open)
    G = dict(active=[M("order:order_scavenger_camp", "The Scavenger's Camp", "Warden Ossa"), M("errand:order_med_run", "Med Run", "Tamsin"),
                     M("errand:errand_dock_manifest", "Node 07 Manifest", "Pell"), M("home", "A Roof in Ward", "Linn")],
             completed=[M("arrival", "Arrival in Ward", "Linn", True), M("primer", "Warden's Primer", "Warden Ossa", True),
                        M("order:order_steady_hands", "Steady Hands", "Warden Ossa", True)],
             selected="order:order_scavenger_camp", tracked="order:order_scavenger_camp", focus="order:order_scavenger_camp")
    for key, (frame, night, tele, carry, dist) in ctx_frames.items():
        G["detail"] = dict(DETAIL_CAMP, now=esc(CAMP_BRIEF) + "<br>" + AMBER % ("SCAVENGER'S CAMP · %d m · on your compass" % dist))
        ws = workspace("journal", missions_body(G), hints(), bg=False, night=night, telemetry=tele, carry=carry, over=True)
        out.append(write("ctx-journal-" + key, "Journal in context, " + key, context_page_html(ws, frame), 1920, 1080))
    return out


def context_page_html(ws, frame):
    from common import matrix3d
    return ('<div class="ctx" style="background-image:url(\'../assets/%s\')"></div>' % frame
            + '<div style="position:absolute;left:0;top:0;transform:%s;transform-origin:0 0">%s</div>' % (matrix3d(), ws))
