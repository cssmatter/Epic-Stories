"""Delete an episode release only after all three published URLs are saved."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
episode = sys.argv[1]
state = json.loads((ROOT / 'data/bible-year/upload-state.json').read_text())
record = state.get(episode, {})
if all(record.get(key, {}).get('url') for key in ('youtube_short', 'youtube_long', 'instagram')):
    subprocess.run(['gh', 'release', 'delete', f'bible-{episode}', '--yes', '--cleanup-tag'], check=True)
else:
    print(f'Keeping bible-{episode} until both YouTube videos and Instagram are complete')
