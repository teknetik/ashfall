"""Fresh-save terminal milestone on the private native input display."""
import asyncio
import importlib
import os
import uuid

import showcase_qa as S
from check_inventory_redesign import launch


def body():
    save = S.OUT / 'save'
    save.mkdir()
    # Use the same named QA scope as the inventory runner so the native wrapper
    # can clean up the player if the harness itself is interrupted.
    launch(S.OUT, save, S.qa.EXE, 'ashfall-lattice-trade-' + uuid.uuid4().hex[:10])
    run_dir = S.OUT / 'run'
    S.start()
    os.environ['ATHEN_NATIVE_DIR'] = str(run_dir)
    os.environ['ATHEN_NATIVE_PID'] = (run_dir / 'pid').read_text().strip()
    os.environ['ATHEN_LATTICE_MILESTONE_ONLY'] = '1'
    trade = importlib.import_module('check_hall_district_city_loop')
    asyncio.run(trade.main())
    S.ok((run_dir / 'lattice-trade.json').exists(),
         'Walk to Mira, trade exact item and credit deltas, inspect pack and Stats, then resume movement and look')


if __name__ == '__main__':
    S.run(body)
