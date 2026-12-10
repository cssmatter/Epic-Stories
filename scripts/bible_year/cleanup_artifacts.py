"""Keep the newest Pages deployment and unfinished episode previews."""
import json
import os
import subprocess
from pathlib import Path

repo = os.environ['GH_REPO']

def api(path, method='GET'):
    args = ['gh', 'api', path]
    if method != 'GET':
        args += ['-X', method]
    result = subprocess.run(args, capture_output=True, text=True, check=True)
    return json.loads(result.stdout) if result.stdout.strip() else None

artifacts = api(f'repos/{repo}/actions/artifacts?per_page=100')['artifacts']
pages = [a for a in artifacts if a['name'] == 'github-pages']
newest_pages = max(pages, key=lambda a: a['created_at'])['id'] if pages else None
state_path = Path('data/bible-year/upload-state.json')
state = json.loads(state_path.read_text()) if state_path.exists() else {}
for artifact in artifacts:
    name = artifact['name']
    if artifact['id'] == newest_pages:
        continue
    if name.startswith('bible-day-'):
        episode = name.removeprefix('bible-')
        record = state.get(episode, {})
        if not all(record.get(key, {}).get('url') for key in ('youtube_short', 'youtube_long', 'instagram')):
            continue
    elif name != 'github-pages' and name not in ('bible-pilot-results', 'bible-instagram-v2-sample-result'):
        continue
    run_id = artifact.get('workflow_run', {}).get('id')
    if run_id and api(f'repos/{repo}/actions/runs/{run_id}')['status'] != 'completed':
        continue
    api(f"repos/{repo}/actions/artifacts/{artifact['id']}", 'DELETE')
    print(f"Deleted {name} ({artifact['size_in_bytes']} bytes)")
