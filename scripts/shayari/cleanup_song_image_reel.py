"""Remove temporary Instagram video after publication is recorded."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
index = int(sys.argv[1])
state = json.loads((root / 'data/shayari/song-image-reels-state.json').read_text(encoding='utf-8'))
record = state.get(str(index), {})
if record.get('instagram'):
    result = subprocess.run(['gh', 'release', 'delete-asset', 'shayari-image-reels',
                             f'song-reel-{index:03}.mp4', '--yes'],
                            capture_output=True, text=True)
    if result.returncode and 'not found' not in result.stderr.lower():
        raise RuntimeError(result.stderr)
else:
    print(f'Keeping song-reel-{index:03}.mp4 until Instagram publication is recorded')
