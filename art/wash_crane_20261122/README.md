# Wash scrapyard crane, collapsed (22 November 2026)

Carl spotted the workshop crane at the Wash scrapyard "suspended in the air with little to no support" and chose
option 1: collapse it. The 2 October expansion placed `PHD_Crane` (a bridge crane that needs a hall and rails) and
`DP_Cables` (the depot hall's cable runs) with neither, plus a box collider over each: an invisible wall across the yard.

- `collapse.py` takes the same meshes, UVs and materials apart into rigid groups and settles them: girder bedded in the
  sand at one end and across the scrap heap at the other, hoist and carriages on their sides, rails flat, hook down,
  new slack cables draped on the ground. It proves every part chains to a support (`collapse.json`: `unsupported`).
- `install.sh install` exports, installs (`Editor/WashCranePass20261122.cs`) and verifies. The old two instances stay
  in place, inactive. `install.sh rollback` brings them back.
- Re-run `install.sh install` after any `BermsExpansePass` install: that rebuilds the site with the floating props.

The same cable prop at the other four sites is grounded by `art/berms_cables_20261122` (Carl: "Yes ground all four").
