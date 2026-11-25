"""One-off: the remaining round-2 replacements in tools/build.py (each must match exactly once)."""
from pathlib import Path

p = Path(__file__).resolve().parents[2] / 'tools' / 'build.py'
s = p.read_text()
R = [
    ("""         + settings_hints(hint(['up', '/', 'down'], 'Choose') + hint(['Esc'], 'Close list'), tab=False),
         tag='12 SETTINGS""",
     """         + settings_hints(hint(['up', '&', 'down'], 'Choose') + hint(['Esc'], 'Close list'), tab=False),
         tag='12 SETTINGS"""),
    ("""    # 18, 19 knock-down card: a Lattice notice in the right column, over the new HUD
    day = [(2, 'Medkit'), (6, 'Scrap Alloy'), (2, 'Nanite Bloom Crust'), (1, 'Field Vest')]
    page('18-knockdown-day', game('berms-waystation-1300') + ctx_hud() + knockdown(day),
         tag='18 KNOCK-DOWN · LATTICE NOTICE · 13:00 · FOUR LOSSES')
    dusk = [(2, 'Medkit'), (6, 'Scrap Alloy'), (2, 'Nanite Bloom Crust'), (3, 'Copper Filament'), (1, 'Neural Targeting Implant Mk II'), (1, 'Field Rifle')]
    page('19-knockdown-dusk', game('berms-waystation-2050') + ctx_hud(slots=('', 'PISTOL'), needs=('100%', '62%', '70%', '3.1 / 30.0 kg'))
         + knockdown(dusk, more=5, found='Warden Rifle Receiver', drain=0.4),
         tag='19 KNOCK-DOWN · 20:30 · LONGEST (6 LINES + AND 5 MORE, FOUND AGAIN)')
    page('19b-knockdown-empty', game('berms-waystation-1300') + ctx_hud(slots=('', 'PISTOL'), needs=('100%', '91%', '88%', '1.2 / 30.0 kg'))
         + knockdown([], notice=NOTICE_POST, drain=0.9),
         tag='19B KNOCK-DOWN · NOTHING TAKEN · NO STATION FOUND (BACK TO THE POST)')
    page('19c-knockdown-larger', game('berms-waystation-2050') + ctx_hud(slots=('', 'PISTOL'), needs=('100%', '62%', '70%', '3.1 / 30.0 kg'))
         + knockdown(dusk[:3], more=8, found='Warden Rifle Receiver', drain=0.4), frame_cls='af-larger-text lt',
         tag='19C KNOCK-DOWN · LARGER TEXT · 3 LINES + AND 8 MORE')""",
     """    # 18, 19 knock-down card: a Lattice notice in the right column, drawn over native captures of the built HUD (round 2;
    # hud4 on build inv4b, 24 Nov 22:32). No Outer Berms capture has a free right column (each shows its own notice plate,
    # which a translucent plate drawn over it would not hide), so these are Ward frames: the top-left place reads THE WARD.
    day = [(2, 'Medkit'), (6, 'Scrap Alloy'), (2, 'Nanite Bloom Crust'), (1, 'Field Vest')]
    page('18-knockdown-day', hud_capture('hud-1300-first') + knockdown(day),
         tag='18 KNOCK-DOWN · LATTICE NOTICE · 13:00 · FOUR LOSSES · OVER A NATIVE HUD FRAME (WARD, FIRST PERSON)')
    dusk = [(2, 'Medkit'), (6, 'Scrap Alloy'), (2, 'Nanite Bloom Crust'), (3, 'Copper Filament'), (1, 'Neural Targeting Implant Mk II'), (1, 'Field Rifle')]
    page('19-knockdown-dusk', hud_capture('hud-2030-ward') + knockdown(dusk, more=5, found='Warden Rifle Receiver', drain=0.4),
         tag='19 KNOCK-DOWN · 20:30 · LONGEST (6 LINES + AND 5 MORE, FOUND AGAIN) · NATIVE HUD FRAME')
    page('19b-knockdown-empty', hud_capture('hud-1300-ward') + knockdown([], notice=NOTICE_POST, drain=0.9),
         tag='19B KNOCK-DOWN · NOTHING TAKEN · NO STATION FOUND (BACK TO THE POST) · NATIVE HUD FRAME')
    page('19c-knockdown-larger', hud_capture('hud-1300-larger') + knockdown(dusk[:3], more=8, found='Warden Rifle Receiver', drain=0.4),
         frame_cls='af-larger-text lt',
         tag='19C KNOCK-DOWN · LARGER TEXT · 3 LINES + AND 8 MORE · NATIVE LARGER-TEXT HUD FRAME')"""),
    ("""    page('21d-photo-larger', game('ward-follow-2050') + photo(dof=False, sel='Aperture'), frame_cls='af-larger-text lt',""",
     """    page('21d-photo-larger', game('ward-follow-2050') + photo(dof=False, sel='Exposure'), frame_cls='af-larger-text lt',"""),
    ("""         + '<div class="hints">' + hint(['Wheel'], 'Scroll') + hint(['Enter'], 'Confirm') + '</div>',""",
     """         + '<div class="hints">' + hint(['mouse-wheel'], 'Scroll') + hint(['Enter'], 'Confirm') + '</div>',"""),
    ("""                          foot('Video settings are up to date.', video_actions(disabled=('discard-video', 'apply-video')), icon_name='lock'), scroll=0)""",
     """                          foot('Video settings are up to date.', video_actions(disabled=('discard-video', 'apply-video')), **why), scroll=0)"""),
    ("""    page('s720-20-photo-mode', game('ward-follow-2050') + photo(dof=False, sel='Aperture'), frame_cls='small-window lt',""",
     """    page('s720-20-photo-mode', game('ward-follow-2050') + photo(dof=False, sel='Exposure'), frame_cls='small-window lt',"""),
    ("""    page('s720-01-pause', backdrop('ward-courtyard-1300') + pause_column(None, top=200) + keys_block(PAUSE_KEYS, 760, 330, width=620)""",
     """    page('s720-01-pause', backdrop('ward-courtyard-1300') + pause_column(None, top=200) + keys_block(PAUSE_KEYS, 760, 330, width=720)"""),
    ("""         + keys_block(PAUSE_KEYS, 760, 330, width=620) + pause_hints(), frame_cls='af-larger-text lt',""",
     """         + keys_block(PAUSE_KEYS, 760, 330, width=720) + pause_hints(), frame_cls='af-larger-text lt',"""),
    ("""Revision 2 (24 Nov 2026, after the independent review in boards/review-system)""",
     """Round 2 (24 Nov 2026, later): boards/RULES.md applied (key hints, the System focus bar, unavailable controls, overflow)
and the knock-down boards moved onto native captures of the built HUD; see CHANGES-2.md.
Revision 2 (24 Nov 2026, after the independent review in boards/review-system)"""),
]
for old, new in R:
    n = s.count(old)
    if n != 1:
        raise SystemExit(f'{n} matches for: {old[:80]!r}')
    s = s.replace(old, new)
p.write_text(s)
print('patched', p)
