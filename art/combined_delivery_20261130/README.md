# Combined Ward delivery, 30 November 2026

Carl authorized integrating the recent work into the normal Linux game, retaining
the resident repairs, committing, building, testing and removing verified redundant
files. Work is local to Dawn; no push or Day deployment is included.

The integration starts from `b47db9ddd9bec2d5cbb01d3d77662e9a41d6f9c3`.
The prior normal player and source were copied and verified before shared writes.
The existing resident walking clips, supported vehicle detours, stable yielding,
50-person roster, city layers and both drivable vehicles remain the baseline.

Included additions:

- Pip R4: field maintenance, physical transport and repair, voluntary companion
  link, animated walking and durable Continue state. The weathered robot and the
  localized collidable West Gate gravel grade are included.
- The Mule winding workshop: salvageable stator, graded winding at Brann's bench,
  first fitting and better-winding refits, journal and Slate guidance, saved torque
  quality. The Hauler retains its existing service behavior.
- Ten finished civilian/guard appearances replace existing adult resident slots.
  Population, identities and routes stay fixed. Each imported appearance has its
  own rig, idle/rest/walk clips and 50,000/7,000-triangle LODs. Old arm-pose
  components bound to a replaced template's bones retire with that template.

Source handoffs are frozen outside the checkout in
`~/.local/state/ward-programme/first-robot/handoff-main-b47db9ddd-r4-v1`
and `~/.local/state/ward-programme/mule-workshop/integration-handoff-20261130`.
The exact Pip patch is applied first, then the workshop's **after-Pip** patch.
Both mission registrations and both sets of vehicle/save fields are retained.
People import inputs are bound by `art/ward_people_20261130/integration-freeze.json`.

`unity/evidence/combined_delivery/20261130` contains the new integration results.
Historical private qualification is retained under the original programme evidence;
it does not certify this combined player. The fresh full EditMode suite passes 1,127/1,127, with no skips and Editor exit 0.
The first two runs retain the original catalogue-count and icon-canvas failures.
The new stator has a native 164px illustration; the older 22 illustrations keep
their 192px checks. Both original sell-rule checks and all icon uniqueness checks
remain. Build, native acceptance, installation and cleanup are still pending.

The Editor job wrapper holds both shared locks inside one recognized capped scope,
stops for a user player, restores Unity's incidental settings and retains failed
attempts. Native checks use a private Mesa display. They establish the recorded
functional scope, not default-quality GPU performance.
