"""Delete a Reel asset only after both publishing destinations are recorded."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state = json.loads((ROOT / 'data/bible-instagram/v2-reel-upload-state.json').read_text())
index = int(sys.argv[1])
record = state.get(str(index), {})
if record.get('youtube') and record.get('instagram'):
    subprocess.run(['gh', 'release', 'delete-asset', 'bible-instagram-v2-reels',
                    f'reel-{index:03}.mp4', '--yes'], check=True)
else:
    print(f'Keeping reel-{index:03}.mp4 until YouTube and Instagram are complete')
