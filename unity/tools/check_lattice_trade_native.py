"""Fresh-save terminal milestone on the private native input display."""
import asyncio
import importlib
import os

import showcase_qa as S


def body():
    run_dir = S.launch()
    S.start()
    # A new save shows the wrist boot. The first key clears it with input still owned.
    S.qa.tap('space', settle=.5)
    os.environ['ATHEN_NATIVE_DIR'] = str(run_dir)
    os.environ['ATHEN_NATIVE_PID'] = (run_dir / 'pid').read_text().strip()
    os.environ['ATHEN_LATTICE_MILESTONE_ONLY'] = '1'
    trade = importlib.import_module('check_hall_district_city_loop')
    asyncio.run(trade.main())
    S.ok((run_dir / 'lattice-trade.json').exists(),
         'Walk to Mira, trade exact item and credit deltas, inspect pack and Stats, then resume movement and look')


if __name__ == '__main__':
    S.run(body)
