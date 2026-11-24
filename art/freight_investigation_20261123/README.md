# Ward freight investigation

This chapter follows the camp search in the native Linux opening. The existing equipment orders still run alongside it. A player who finishes the normal Foreman order first can return to the freight investigation later.

## A Receiver Unlisted

Search the scavenger’s camp, read the loose page, and open **J → Ward Notes** to see the sketch. At the cairn, face the leaning spar. Follow the loading worker or show Pell the mark and use the dock manifest. A destroyed worker leaves a cached report at the rail. The worker’s recognition of the wrist unit opens the Depot Foreman hunt. Ossa offers the same control core, relay key and schematic progression on either route. The slam recovery gives a player who reads the flare time to fire again.

The loading rail contains a single consignment of pump seals. Talk to Oren and Daro, then deliver at the ration court or Node 07. The first recipient gets the shipment and the other still needs one. Cargo left in the home locker can be retrieved. Lost cargo can be reclaimed at the rail. The freight evidence and trackable lead appear in the existing journal.

## The Return Pulse

Once the first shipment is delivered and the Foreman is dealt with, use the existing Warden waystation. The maintenance panel brings the loading rail back into service. The receiver lets the player listen for an acknowledgement. Each releases a second set of seals for the remaining recipient. The source of the pulse remains unknown.

On an eligible repaired-lane sortie the winch offers a loading job. Stay with the load, deal with the approaching patrol, and log the shipment for pay. The release post lets the player withdraw. A new sortie can offer the job again.

## Local authoring and verification

The scene objects are under **Freight investigation**. The one-time Editor pass is `FreightInvestigationPass20261123` with steps `install,verify`. The chapter reuses the existing camp, dock, ration court, residents and worker model. Dialogue and story flags drive the journal, both deliveries and Continue. The bench repair comes from the Steady Hands recipe source and its `AssemblyBenchInstall20261120 recipe` pass. Linn’s revised armour direction is captioned.

Use the programme’s shared Unity lock for the native player and Editor. The reference player for this chapter is `batch-playtest-b2`. Collect fresh saves in isolated folders. Runtime and performance evidence belongs in `unity/evidence/freight/20261123`. The first-time-player targets are 20–30 minutes from camp to consequence and four of five players able to explain the worker’s routine, where their lead came from and who benefited. Those figures require human observations.

## Blind opening playtest

Human testing is pending at Carl's request. To record a session on Dawn, launch the player with `python3 unity/tools/record_opening_playtest.py /absolute/path/to/AthenHill.x86_64 /absolute/path/to/new-run-folder`. The player uses an isolated save. The optional `--start-save` argument accepts a copy of an existing save for a matched chapter start. Let the participant play normally, quit through the game, then record their account of what the worker was doing, what clue they used and who benefited. Automated runs with seeded equipment, scripted travel or pre-completed missions cannot establish those timings or answers.

## Playable review build

The Linux player is `unity/AthenHill/Builds/batch-freight-review2/AthenHill.x86_64`. The [native evidence record](../../unity/evidence/freight/20261123/README.md) identifies each build, scenario, fixture, timing and outstanding human-playtest target. The revised player runs on Dawn from the `codex/freight-investigation` working branch.
