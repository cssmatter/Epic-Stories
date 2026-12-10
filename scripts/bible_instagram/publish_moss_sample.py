"""Publish one MOSS-TTS-Nano voice sample without advancing the daily queue."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from youtube_uploader import upload_video
from scripts.bible_pilot.upload import graph

STATE = ROOT / 'data/bible-instagram/moss-sample-upload.json'
POST = json.loads((ROOT / 'data/bible-instagram/manifest-v2.json').read_text(encoding='utf-8'))[20]
VIDEO = ROOT / 'moss-voice-sample.mp4'
VIDEO_URL = 'https://github.com/cssmatter/Epic-Stories/releases/download/bible-moss-voice-sample/moss-voice-sample.mp4'
IOS = 'https://apps.apple.com/app/id6770936148'
ANDROID = 'https://play.google.com/store/apps/details?id=com.cssmatter.biblestudylibrary'


def save(state):
    STATE.write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')
    if os.environ.get('GITHUB_ACTIONS'):
        subprocess.run(['git', 'add', str(STATE)], check=True)
        if subprocess.run(['git', 'diff', '--cached', '--quiet']).returncode:
            subprocess.run(['git', 'commit', '-m', 'Record MOSS voice sample upload [skip ci]'], check=True)
            subprocess.run(['git', 'pull', '--rebase', 'origin', 'main'], check=True)
            subprocess.run(['git', 'push', 'origin', 'HEAD:main'], check=True)


def main():
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    caption = (f"{POST['quote']}\n\nRead {POST['scripture']} in the 52-Week Bible Study app.\n"
               f"iOS: {IOS}\nAndroid: {ANDROID}\n\n"
               '#Jesus #Bible #BibleStudy #Christian #Faith #Instagram #Trending')
    if not state.get('youtube'):
        video_id = upload_video(str(VIDEO),
                                'Jesus is the Shepherd | Natural Voice Bible Study #Shorts',
                                caption, category_id='27',
                                keywords='Jesus,Bible,Christian,Shorts,Bible study',
                                token_file='token_godisgreatest.pickle', privacy_status='public')
        if not video_id:
            raise RuntimeError('YouTube did not return an ID')
        state['youtube'] = f'https://youtu.be/{video_id}'
        save(state)
    if not state.get('instagram'):
        account = os.environ['IG_BUSINESS_ID']
        if not state.get('container_id'):
            state['container_id'] = graph('POST', f'{account}/media', media_type='REELS',
                                          video_url=VIDEO_URL, caption=caption,
                                          share_to_feed='true')['id']
            save(state)
        for _ in range(60):
            status = graph('GET', state['container_id'], fields='status_code')['status_code']
            if status == 'FINISHED':
                break
            if status in ('ERROR', 'EXPIRED', 'PUBLISHED'):
                raise RuntimeError(f'Instagram container status {status}; reconcile before retry')
            time.sleep(10)
        else:
            raise RuntimeError('Instagram processing timed out')
        state['instagram_id'] = graph('POST', f'{account}/media_publish',
                                      creation_id=state['container_id'])['id']
        save(state)
        state['instagram'] = graph('GET', state['instagram_id'], fields='permalink')['permalink']
        save(state)
    print(state)


if __name__ == '__main__':
    main()
