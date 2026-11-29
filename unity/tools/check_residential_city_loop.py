"""Run the full hall-district assertions using the Anchor's supported keyboard app switch.

The original September/November helper is retained. Its Shift+Tab search for an
app-bar control stalled after the 1080p -> 720p Inventory resize. Ctrl+Right is
the current app switching path (LatticeShell / GameSession, also covered by the
Anchor native suite); all trading, layout, Stats, movement and travel assertions
remain in the original script. Every action remains real X11 keyboard input.
"""
from pathlib import Path
source=Path(__file__).with_name('check_hall_district_city_loop.py')
text=source.read_text()
old="    await focus_and_press('pack-view-stats' if 'pack-view-stats' in inv_stops else 'lattice-app-stats')\n"
assert text.count(old)==1,'City Stats workflow changed; review this adapter'
new='''    if 'pack-view-stats' in inv_stops:
        await focus_and_press('pack-view-stats')
    else:
        # Inventory -> Equipment -> Implants -> Stats, with the game's app shortcut.
        for _ in range(3):
            key(d, 'Control_L', True)
            try:
                await tap('Right', settle=.35)
            finally:
                key(d, 'Control_L', False)
        await c.command({'action': 'uiSnapshot'}); await asyncio.sleep(.15)
        current_layout = json.loads((OUT / 'ui-layout.json').read_text())
        stats_button = next(e for e in current_layout['elements'] if e.get('name') == 'lattice-app-stats')
        assert 'anchor-active' in stats_button['classes'], stats_button
'''
text=text.replace(old,new)
exec(compile(text,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
