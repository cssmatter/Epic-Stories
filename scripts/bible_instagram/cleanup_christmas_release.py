"""Remove hosted MP4 after Instagram confirms publication."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
index = int(sys.argv[1])
state = json.loads((ROOT / 'data/bible-christmas/upload-state.json').read_text())
if state.get(str(index), {}).get('instagram'):
    result = subprocess.run(['gh', 'release', 'delete-asset', 'bible-christmas-reels',
                             f'reel-{index:03}.mp4', '--yes'], capture_output=True, text=True)
    if result.returncode and 'not found' not in result.stderr.lower():
        raise RuntimeError(result.stderr)
else:
    print(f'Keeping reel-{index:03}.mp4 until Instagram confirms publication')
