## Workspace pass: report

**What changed**
- **Rows end whole.** I added `AnchorScrollFit` in InventoryView.cs. It shortens a scroll view from its foot to the last line, box or picture that ends whole, and it moves a programmatic scroll on to a whole row at the top. A press no longer scrolls under the pointer.
  - It is attached to every scroll view on the character pages.
  - Diagnostics' software column is now a scroll view of its own (`lattice-software-scroll`).
  - Every Anchor scroll view now shows the rule 4 track.
- **Figures.** ARMOUR & KIT now uses the same still hologram as the Items page. On both figures, leaders end at the body's outline: CharacterPreview samples the baked vertices into bands, and `AnchorInventoryLayout.EdgeEnd` places each end.
- **Weights.** The header reads `PACK 28.2 / 30 kg` and the footer `CARRY 52.4 / 30 kg OVER`.
- **Equipment and Stats.** The preview column is now a section with cyan corner marks. The rifle fills its slot box and its worn-kit box. The foot no longer uses an ellipsis. The inspector no longer repeats Take off. Derived values have no RANGE column.
- **Larger Text and floor.** The pack header and hotbar badges are fixed. The floor grid stays between the box columns.
- **Weapon card.** The sockets caption now sits under the sockets, and a leader's end snaps to the weapon model.
- **Drop on the figure.** A drop away from any box is refused, as on main, and the refusal shows on the notice line. `DropElsewhere` was already wired.
- **Check scripts.** The two state assertions in `check_draggable_ui.py` are restored. `check_ui_reference.py` is retired, with a note in `maps/qa-tooling.md` 0.8. Both of my checks now assert cut lettering, the figures' outlines, the two weights and the drop. APPS.md 11.2 records all of this.

**Results**
- `check_anchor_inventory_native`: 74/74.
- `check_anchor_pages_native`: 66/68 on the final player (rig-b4r). The two failures are not in my files: Ctrl+Left and F1 from the Assistant leave the state at Slate. That is the applications writer's SlatePanel; the same steps passed before (pages-chk4).
- Edit Mode with the full filter: 496/496. Nothing failed in other owners' files.
- `CharacterSheetTests.FooterRemove…` was changed on purpose: the inspector's own Remove used to be asserted disabled, and is now absent.

**Seen page by page**
- Every page's foot ends whole, in the first view and after a selection, at 13:00, 20:30, 720p and Larger Text (`tools/cuts.py` finds 0 cut lines).
- ARMOUR & KIT shows the hologram, with leaders ending at the body's edge.
- Diagnostics' software column scrolls inside its own section.
- Stats has two clean columns.

**Still differs from concept 1**
- The backing's colour comes from the rig's shader.
- Our figure is smaller and plainer than the concept's suit, with eleven boxes instead of seven.
- Grid cells are 50 units tall against 71.
- The card's rifle is warm-toned and its socket pictures are tiny.
- A leader passes over the magazine.
- A faint image of the world shows through the sections.

**Not verified:** Reduced Motion, hover and drag states, the cost of the outline sampling.

Builds: workspace-b1r, workspace-b2 and workspace-b3r (b1 and b3 were killed by the memory watchdog). The late fixes were seen on rig-b4r, the rig writer's build.

Day side-by-side: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-workspace/side-by-side-day.png
Contact sheet: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-workspace/contact.png
Record: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-workspace/README.md
