# Workspace pass: the shell, Inventory, character pages and Diagnostics (25 November 2026, 02:40-04:50)

Task label `workspace`. Worked from `../reports/verify-2.md` (REMAINING 2-13), the findings of `../reports/other.json`
that name these files or scripts, and the task's six items. What changed in the code: `anchor/APPS.md` section 11.2.

## Files

| File | What |
| --- | --- |
| `side-by-side-day.png` | **Day.** Concept 1's workspace (left, its own aspect) beside ours (13:00, the worn rifle picked), same panel width |
| `side-by-side-night.png` | Night (20:30), same |
| `contact.png` | Every final frame rectified (1.5 px a panel unit), labelled: Equipment (PRIMARY, SECONDARY with the grip socket, ARMOUR & KIT, ARMOUR with the chest picked), Implants with a socket picked, Stats (Derived, Attributes), Craft, Diagnostics, night, Larger Text, 1280 x 720, and the Items page (weapon, consumable, More, night, Larger Text, 720) |
| `captures/` | The 21 whole game frames with their layout and anchor json: 15 from capture run `workspace-pcap3`, 6 from `workspace-icap3` |
| `rect/` | Each frame rectified |
| `tools/cuts.py` | Lists lettering a scroll viewport cuts in layout dumps (the rule the checks assert) |
| `tools/make_final.py` | Copies, rectifies, pairs and makes the contact sheet |

## Builds and runs

| Build | Runs | What it showed |
| --- | --- | --- |
| workspace-b1 (02:47, killed 137), **workspace-b1r** (02:53) | `workspace-pcap1`, `workspace-pchk1` 38/44 | Scroll feet whole on the weapon pages, Stats and Diagnostics; ARMOUR on the hologram with edge leaders. Two faults: the body map's inspector was never fitted (its child stands 581 units out of a 309-unit content container, with no geometry event), and clicks after a wheel were lost (the band changed while scrolled and the view clamped its offset; focus on press scrolled the row away before the release) |
| **workspace-b2** (03:27) | `workspace-pchk2` 63/66, `workspace-ichk1` **74/74** | Both fixed; still cut: the implants inspector after a socket click (measured before the rebuilt content was laid out); the check's own wheel helper wheeled the wrong way for a row hidden under the band |
| workspace-b3 (04:04, killed), **workspace-b3r** (04:12) | `workspace-pcap3`, `workspace-icap3` (final frames) | Every page whole at its foot in its first view and after a selection, at 13:00, 20:30, 720p and Larger Text, except one sliver (below) |
| rig-b3 (04:21, the rig writer's; it replaced b3r and carries all of the above) | `workspace-pchk3` **65/68**, `workspace-ichk3` **74/74** | The three failures are not this task's: Ctrl+Left from the Assistant and then F1 (the Assistant keeps the state Slate, in the applications writer's rebuilt SlatePanel; both passed on pages4b) and one exception from my Diagnostics focus handler, fixed after (below) |

| rig-b4r (04:50, the rig writer's; the final tree of these files) | `workspace-pcap4` (Equipment and Diagnostics at 13:00 and Larger Text), `workspace-pchk4` **66/68** | The late fixes below seen: 0 cut rows in every frame, Larger Text ARMOUR included; the Equipment foot under Larger Text no longer a sliver; no runtime exception. The two failures are the Assistant's (Ctrl+Left and F1 leave the state Slate) |

Edit Mode, the programme filter (`em-workspace-em1`, 04:41, the final tree): **496 of 496**.

Late fixes, built only by rig-b4r: the nested-scroll rows (the page's foot also respects the inspector's lines under
Larger Text), the focus handlers' guard against a target outside the scroll's content (the `ArgumentException` in
`workspace-pchk3`), and the Equipment foot's selection label (min-width 120; hidden under Larger Text, where
`workspace-pcap3` showed it wrapped a few letters a line). `captures/1300-large-eq-armour` and `-eq-secondary` are from
`workspace-pcap4`; the other page frames from `workspace-pcap3`.

## Items

verify-2 REMAINING:

| # | State | What was done, what was seen |
| --- | --- | --- |
| 2 | Done | `AnchorScrollFit` on every scroll of the character pages and Diagnostics; Diagnostics' software column is its own scroll. `tools/cuts.py`: 0 cut rows in every frame of `workspace-pcap3` and `workspace-pcap4` (pcap3 still had a 2.7-unit sliver of the Larger Text ARMOUR description, fixed for pcap4). Pages check: no cut lettering in each page's first view and after each selection, at 1080p and 720p |
| 3 | Done | ARMOUR & KIT shows the same still hologram in the idle pose; every leader ends 3 units off the body's outline (the hands leader at the hand) |
| 4 | Done | Items figure: leaders run along the row and then 45 degrees to the outline at the part's height or as near as the route reaches; none crosses the body (`side-by-side-day.png`) |
| 5 | Done | Larger Text weapon card: the rarity no longer runs over ACC (`rect/rect-1300-large-inv-weapon.png`); the rifle is still small there |
| 6 | Done | The Equipment preview column is a section with the panel backing and cyan corner marks; the mint brackets are gone; no street seen through it |
| 7 | Done | Larger Text narrow column: the slots on a second header line inside the border; hotbar key at the cell's top left; the FEET box is below the fold whole, with the track |
| 8 | Done | `PACK 28.2 / 30 kg` in the header, `CARRY 52.4 / 30 kg OVER` in the footer |
| 9 | Done | The floor grid stays between the box columns; the rifle fills the worn box's width |
| 10 | Partly | No RANGE column on Derived values; a faint shape of the world still shows through the sections (the backing's 0.952 alpha and the rig's composite; concept 1's panel is see-through too) |
| 11 | Not done | The backing's hue and depth are the rig's shader (`AnchorHologram`), not these files |
| 12 | Partly | The foot line moved under the sockets and MOD SLOTS hidden, so the barrel's leader no longer passes behind a caption; its end snaps to the model's nearest projected vertex. Not done: the rifle's own rust-orange materials (the model's, not the interface's), the 12 x 6 px fitted barrel picture in its socket, and the leader's straight run passes the magazine |
| 13 | Done | The rifle fills the PRIMARY SLOT box; the inspector's own Take off is shown only while a socket is selected |
| 14 | Done | This record; the evidence names the builds the frames and checks really ran on |
| 15 | See "Not verified" |  |

The task's list:

| # | State | Notes |
| --- | --- | --- |
| 1 | Done (see 2 above) | Rows end whole; every Anchor scroll view shows rule 4's track (8-unit hit area, 3-unit cyan-faint track, 3-unit cyan-dim thumb at least 40 long) |
| 2 | Done | As 3 and 4 above |
| 3 | Done | As 8 above |
| 4 | Done | Preview column (6), Stats column (10), Larger Text looked at in `workspace-pcap3` / `icap3` frames (`contact.png`) |
| 5 | Done | `DropElsewhere` was already wired by the previous round (`WearOnFigure`); a pack item released on the figure away from a box now changes nothing, as on main, and the refusal shows on the notice line (main's own line is not on this page). Asserted by the inventory check. The release watchdog's path itself was not exercised |
| 6 | Done | `check_draggable_ui.py` asserts Tab → Inventory and J → Journal again (modal hosted, only the Paused modal dragged); `check_ui_reference.py` retired (exits 2 with the reason; `maps/qa-tooling.md` 0.8) |

`other.json`: the Esc-during-a-drag finding (`CharacterLoadoutPanel.cs:144`) is "only if Carl wants": not changed.

## What still differs from concept 1 (day pair)

- The backing is darker and greener than the concept's blue slate (the rig's shader).
- The concept's figure is a detailed armoured suit standing larger; ours is the colonist's own still copy, and eleven
  worn boxes (concept seven).
- Grid cells are 50 units tall against 71: our tools row (search, chips, order, list) takes the difference.
- The card shows two bars and More; the rifle view is smaller and warm-toned where the concept's is a large grey render;
  the socket pictures are small.
- The footer has two verbs (the game has no Compare, Mod or Drop for a pack item); the bar has nine entries.

## Not verified

- The late fixes were seen only at 13:00 and under Larger Text (`workspace-pcap4`), not at night or 720p.
- Reduced Motion (nothing here animates); hover, focus and drag states in a frame; anything in motion; a 4K screen.
- Larger Text with real input (captures only); the check runs its pointer subset at 720p, not under Larger Text.
- The cost of the outline sampling (about 9,000 vertices projected when the figure's camera moves) and of the 5 Hz
  scroll poll was not measured.
- Map, Journal and the Assistant belong to the applications writer; `tools/cuts.py` flags one cut line there
  (`1300-app-assistant`: SCHEMATICS at the foot).
