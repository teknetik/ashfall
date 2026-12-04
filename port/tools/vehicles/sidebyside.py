"""Unreal frame beside the Unity R17 frame of the same subject (vehicles area). Usage: sidebyside.py OUT_DIR UNREAL_RUN_DIR [PIP_RUN_DIR]"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
U = REPO / 'unity/evidence'
PAIRS = [
    ('mule', 'mule_loaded.png', U / 'berms_journey/20261130/native-cargo-20261130T172121/cargo/loaded-and-fuel.png'),
    ('mule_seated', 'mule_seated.png', U / 'vehicle_delivery/20261128/native/mule-native-media-day-r1/run/driver-seated-side.png'),
    ('hauler', 'hauler_parked.png', U / 'road_hauler/20261129/cpu-media-prefix-20261129T185455/02-hauler-native-side.png'),
    ('hauler_bay', 'hauler_power_bay_open.png', U / 'road_hauler/20261129/cpu-media-prefix-20261129T185455/02b-hauler-native-power-bay-open.png'),
    ('crate_carried', 'crate_carried.png', U / 'vehicle_delivery/20261128/native/mule-native-media-day-r1/run/worker-1-carry.png'),
    ('growers_arrival', 'growers_arrival.png', U / 'berms_journey/20261130/native-cargo-20261130T172121/cargo/growers-arrival.png'),
    ('pip', 'pip_follow.png', U / 'berms_journey/20261130/native-visual-20261130T164817/visual/cam_journey_pip-1300.png'),
]


def main():
    out, run = Path(sys.argv[1]), Path(sys.argv[2])
    pip_run = Path(sys.argv[3]) if len(sys.argv) > 3 else run
    out.mkdir(parents=True, exist_ok=True)
    for name, ue, unity in PAIRS:
        src = (pip_run if name.startswith('pip') else run) / ue
        if not src.exists() or not unity.exists():
            print('skip', name, src.exists(), unity.exists()); continue
        p = out / (name + '.png')
        subprocess.run(['magick', str(src), '-resize', 'x540', str(unity), '-resize', 'x540', '-background', '#141414', '-splice', '8x0',
                        '+append', '-gravity', 'North', '-splice', '0x26', '-fill', '#e6e6e6', '-pointsize', '15',
                        '-annotate', '+0+4', 'left: Unreal (%s)   right: Unity R17 (%s)' % (src.name, unity.name), str(p)], check=True)
        print(p)


main()
