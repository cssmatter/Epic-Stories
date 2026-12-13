"""Publish the 50 illustrated Hindi Shayari Reels twice daily in India."""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
ART = ROOT / 'assets/shayari/image-reels'
QUOTES = ROOT / 'data/shayari/image-reels.json'
STATE = ROOT / 'data/shayari/image-reels-state.json'
OUT = ROOT / 'output/shayari-image-reels'
MUSIC = ROOT / 'assets/shayari/A Quiet Thought - Wayne Jones.mp3'
START = dt.date(2026, 12, 14)
HOURS = (11, 20)
RELEASE = 'shayari-image-reels'
HASHTAGS = '#HindiShayari #Shayari #HindiPoetry #ShayariReels #TrendingReels'
TRENDING_AUDIO_SEARCHES = (
    'Dilruba Dilnasheen', 'Barsaat', 'Arz Kiya Hai', 'Khat',
    'Tu Mil Jaaye', 'Alfaaz',
)
CURATED_HINDI_TITLES = {
    'maya maya (instrumental)', 'nayi rahein', 'vayam', 'pyar ka kalma',
    'zara si hansi', 'baatein', 'mutyaar ve', 'winter in delhi (feat. nuno silva)',
}


def due_indices(now, requested=None):
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    if requested:
        candidates = [requested]
    else:
        local = now.astimezone(ZoneInfo('Asia/Kolkata'))
        day = (local.date() - START).days
        # Reels 001 and 002 were published as launch samples on December 13.
        through = 2 + day * 2 + sum(local.hour >= hour for hour in HOURS)
        candidates = range(1, min(50, through) + 1)
    pending = [i for i in candidates if 1 <= i <= 50 and not
               (state.get(str(i), {}).get('instagram') and state.get(str(i), {}).get('youtube'))]
    pending.sort(key=lambda i: bool(state.get(str(i), {}).get('instagram')))
    return pending[:2]


def save(state, index):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if os.environ.get('GITHUB_ACTIONS'):
        subprocess.run(['git', 'add', str(STATE)], check=True)
        if subprocess.run(['git', 'diff', '--cached', '--quiet']).returncode:
            subprocess.run(['git', 'commit', '-m', f'Record Shayari Reel {index:03} [skip ci]'], check=True)
            subprocess.run(['git', 'pull', '--rebase', 'origin', 'main'], check=True)
            subprocess.run(['git', 'push', 'origin', 'HEAD:main'], check=True)


def render(index):
    image = ART / f'{index:03}.jpg'
    if not image.is_file() or not MUSIC.is_file():
        raise FileNotFoundError(f'Artwork or music missing for Shayari Reel {index}')
    OUT.mkdir(parents=True, exist_ok=True)
    video = OUT / f'reel-{index:03}.mp4'
    subprocess.run([
        'ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', '30', '-i', str(image),
        '-stream_loop', '-1', '-i', str(MUSIC), '-t', '15',
        '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p',
        '-af', 'volume=0.25,afade=t=in:st=0:d=1,afade=t=out:st=13:d=2',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-r', '30',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(video),
    ], check=True)
    return video


def title_matches_search(query, title):
    phrase = ' ' + re.sub(r'[^\w]+', ' ', query.casefold()).strip() + ' '
    candidate = ' ' + re.sub(r'[^\w]+', ' ', title.casefold()).strip() + ' '
    return phrase in candidate


def choose_instagram_audio(index, state, entry):
    """Choose a distinct eligible Hindi track, preferring current India trends."""
    from scripts.bible_pilot.upload import graph

    saved = entry.get('instagram_audio')
    if saved and saved.get('audio_id'):
        return {'audio_id': saved['audio_id'], 'audio_volume': 80,
                'video_volume': 0}

    used = {(item.get('instagram_audio') or {}).get('audio_id')
            for item in state.values() if isinstance(item, dict)}
    used.discard(None)
    queries = list(TRENDING_AUDIO_SEARCHES)
    offset = (index - 1) % len(queries)
    queries = queries[offset:] + queries[:offset] + ['Hindi songs', 'Bollywood']
    fallback = []

    for query in queries:
        try:
            result = graph('GET', 'ig_audio', audio_type='music',
                           user_id=os.environ['IG_BUSINESS_ID'],
                           search_query=query)
        except RuntimeError as exc:
            print(f'Instagram audio search unavailable for {query!r}: {exc}')
            continue
        tracks = result.get('audio', [])
        fallback.extend(tracks)
        if query in TRENDING_AUDIO_SEARCHES:
            matches = [track for track in tracks
                       if title_matches_search(query, track.get('title', ''))
                       and track.get('audio_id')]
            fresh = next((track for track in matches
                          if track.get('audio_id') not in used), None)
            if fresh:
                selected = fresh
                break
    else:
        selected = None

    if not selected:
        curated = [track for track in fallback
                   if track.get('title', '').casefold() in CURATED_HINDI_TITLES]
        selected = next((track for track in curated
                         if track.get('audio_id') not in used), None)
        if not selected and curated:
            selected = curated[(index - 1) % len(curated)]
    if not selected or not selected.get('audio_id'):
        raise RuntimeError('Instagram returned no usable Hindi or trending music track')

    entry['instagram_audio'] = {
        'audio_id': selected['audio_id'],
        'title': selected.get('title', ''),
        'artist': selected.get('display_artist', ''),
    }
    save(state, index)
    print('Selected Instagram music:', entry['instagram_audio'])
    return {'audio_id': selected['audio_id'], 'audio_volume': 80,
            'video_volume': 0}


def publish(index, video, quote):
    from scripts.bible_instagram.instagram_retry import publish_reel
    from youtube_uploader import upload_video
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    entry = state.setdefault(str(index), {})
    caption = quote + '\n\n' + HASHTAGS
    if not entry.get('instagram'):
        url = (f'https://github.com/cssmatter/Epic-Stories/releases/download/'
               f'{RELEASE}/reel-{index:03}.mp4')
        publish_reel(os.environ['IG_BUSINESS_ID'], url, caption, entry,
                     lambda: save(state, index),
                     audio_configuration=choose_instagram_audio(index, state, entry))
    if not entry.get('youtube'):
        try:
            video_id = upload_video(str(video), quote.splitlines()[0][:75] + ' #Shorts', caption,
                                    category_id='22', keywords='Shayari,Hindi Shayari,Hindi Poetry,Ghazal',
                                    token_file='token_shayari.pickle', privacy_status='public')
        except Exception as exc:
            if 'uploadLimitExceeded' in str(exc) or 'exceeded the number of videos' in str(exc):
                print(f'YouTube upload limit reached; Instagram Reel {index:03} is live. Will retry.')
                return
            raise
        if not video_id:
            raise RuntimeError('YouTube did not return a video ID')
        entry['youtube'] = f'https://youtu.be/{video_id}'
        save(state, index)
    print(entry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', type=int)
    parser.add_argument('--due', action='store_true')
    parser.add_argument('--render-only', action='store_true')
    parser.add_argument('--publish-existing', action='store_true')
    args = parser.parse_args()
    if args.due:
        indices = due_indices(dt.datetime.now(dt.timezone.utc), args.index)
        value = ' '.join(map(str, indices))
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
                out.write(f'indices={value}\n')
        print(value or 'No due Shayari Reels')
        return
    if not args.index or not 1 <= args.index <= 50:
        raise SystemExit('Choose a Shayari Reel index 1-50')
    quotes = json.loads(QUOTES.read_text(encoding='utf-8'))
    if len(quotes) != 50:
        raise ValueError('Expected 50 original Hindi Shayari quotes')
    video = OUT / f'reel-{args.index:03}.mp4'
    if not args.publish_existing:
        video = render(args.index)
    if not args.render_only:
        if not video.is_file():
            raise FileNotFoundError(video)
        publish(args.index, video, quotes[args.index - 1])


if __name__ == '__main__':
    main()
