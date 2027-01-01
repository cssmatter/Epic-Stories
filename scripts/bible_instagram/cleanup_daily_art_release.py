"""Remove temporary Reel media after Instagram and YouTube both succeed."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
index = int(sys.argv[1])
state = json.loads((root / 'data/bible-daily-art/upload-state.json').read_text(encoding='utf-8'))
record = state.get(str(index), {})
if record.get('instagram') and record.get('youtube'):
    result = subprocess.run(['gh', 'release', 'delete-asset', 'bible-daily-art-2027',
                             f'reel-{index:03}.mp4', '--yes'], capture_output=True, text=True)
    if result.returncode and 'not found' not in result.stderr.lower():
        raise RuntimeError(result.stderr)
else:
    print(f'Keeping reel-{index:03}.mp4 until both posts are recorded')
