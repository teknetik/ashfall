# Berms cables, grounded (22 November 2026)

Carl, after the Wash scrapyard crane: "Yes ground all four". `DP_Cables` (the depot hall's cable runs, authored from
that hall's origin) had been placed by the Berms passes with nothing to hang from, each under an invisible box
collider, at Southern cache, Fallen Tube pylon, Relay knoll and Post relay.

- `ground_cables.py` keeps each strand's plan shape, drapes it on that site's ground and lays the standing length as a
  slack loop. Nothing is more than 0.1 m up and nothing has a collider.
- `install.sh install` exports, installs (`Editor/BermsCablesPass20261122.cs`) and verifies against the collider
  ground. The old instances stay in place, inactive. `install.sh rollback` restores them.
- Re-run `install.sh install` after a Berms expansion or next-level install.
