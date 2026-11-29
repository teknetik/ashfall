# Native art review — repaircourt-r3

Reviewed all 22 original native day/night captures on 28 November 2026, plus the
first candidate's real-input third/first-person views. Originals remain under the
programme's `native/final-captures/run`; reduced QA contact sheets are under
`unity/evidence/next_area/20261127/review`. Resolution 1920 × 1080, High,
render scale 1.0, OpenGL Core, private 3,072 MB streaming budget. This is the
current Ward material/architecture standard, not a claim of GTA6 parity.

| Category | Score / 5 | Observed result and limits |
| --- | --- | --- |
| Composition and silhouette | 4 | Separate two/three-storey homes frame the open working court; the low bay is a readable destination. Both prior street ends connect. Boundary/roof massing remains deliberately simple. |
| Human scale and construction | 4 | Recessed windows, full-height doors, supported balcony, coping, canopy struts and the bay threshold read correctly beside the 1.8 m player. The small anvil is on a braced waist-height pedestal. |
| Material and surface detail | 4 | Existing Ward stone/metal/cloth materials retain metre UVs and readable relief; poster proportions and torn alpha are retained. Wider bright masonry edges can shimmer; no new global shader change is claimed. |
| Lighting and depth | 4 in court/bay; 3 in outer night lanes | Sun/shade separation, window interiors and practical pools read well. The workshop has warm task light. Outer lanes and the unlit shared wall remain dimmer at night, with sky fill retaining the walking line. |
| Density and ordinary life | 4 | Off-wall shared table, work island, repair stock, usable bay, textiles and localized sand/growth/rubbish explain use. No new residents or functioning workshop interaction was added; existing city life remains next door. |
| Character and animation | Existing content | No model/rig/animation replacement. Final household/resident regression is recorded separately; no new character fidelity claim. |
| Temporal stability and pacing | 4 on measured new route | 112.4 s warmed walk: 59.9 FPS, p50 14.93 / p95 27.70 / p99 33.48 ms, maximum 73.22 ms. 70 of 6,739 frames exceed 33 ms. A separate 163.05 s native walkthrough was recorded at 20 fps; it is not the timing sample. Wide bright masonry edge shimmer remains visible. |
| UI/readability and traversal | 4 | Final new-area and installed-path runs each pass 119/119, with ground/camera checks, jumping, inventory movement blocking, first-person bay access and a night return. The saved/reopened scene passes 1,218 samples. Existing households/residents pass 92/92 and city/range 10/10. |

The first native review found an underdressed bay and an anvil on the floor.
The final art adds stock/tools, a braced pedestal, a newly visible face on the
shared boundary, proper paper aspect ratios and stable litter identifiers.
No full Edit Mode suite, whole-city High/steady-30 or default-residency-budget
approval is inferred from these images. Actual final frame costs and regression
results belong in the evidence README and performance summary.

Matched day/night pairs for all six original city cameras were reviewed after
qualification. Existing landmarks/materials remain intact; actor and leaf phases
vary between runs. Agent review accepts this bounded area with the recorded
lighting/pacing limits. No human blind playtest or user acceptance is claimed.
