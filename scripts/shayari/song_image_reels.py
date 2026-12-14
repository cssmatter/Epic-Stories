"""Publish the 100-song-inspired Shayari Reel series on Instagram."""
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
ART = ROOT / 'assets/shayari/song-reels'
SONGS = ROOT / 'data/shayari/song-image-reels.json'
STATE = ROOT / 'data/shayari/song-image-reels-state.json'
OUT = ROOT / 'output/shayari-song-reels'
MUSIC = ROOT / 'assets/shayari/A Quiet Thought - Wayne Jones.mp3'
START = dt.date(2027, 1, 8)
HOURS = (11, 20)
RELEASE = 'shayari-image-reels'
HASHTAGS = '#HindiShayari #Shayari #HindiPoetry #ShayariReels #TrendingReels'
TRENDING = {
    'friendship': ('Dilruba Dilnasheen', 'Yaaron', 'Atrangi Yaari', 'Tera Yaar Hoon Main'),
    'love': ('Dilruba Dilnasheen', 'Alfaaz', 'Barsaat', 'Arz Kiya Hai', 'Tu Mil Jaaye'),
    'heartbreak': ('Khat', 'Gehra Hua', 'Agar Tum Saath Ho', 'Channa Mereya', 'Banjaara'),
    'bewafa': ('Pachtaoge', 'Bewafa Sanam', 'Dil Tod Ke', 'Zaroori Tha', 'Aadat'),
}
CURATED_TITLES = {
    'maya maya (instrumental)', 'nayi rahein', 'vayam', 'pyar ka kalma',
    'zara si hansi', 'baatein', 'mutyaar ve', 'winter in delhi (feat. nuno silva)',
}


def state_data():
    return json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}


def due_indices(now, requested=None):
    state = state_data()
    if requested:
        candidates = [requested]
    else:
        old_state_path = ROOT / 'data/shayari/image-reels-state.json'
        old_state = json.loads(old_state_path.read_text(encoding='utf-8'))
        if any(not (old_state.get(str(i), {}).get('instagram') and
                    old_state.get(str(i), {}).get('youtube'))
               for i in range(1, 51)):
            return []
        if any(not (ART / f'{i:03}.jpg').is_file() for i in range(1, 101)):
            return []
        local = now.astimezone(ZoneInfo('Asia/Kolkata'))
        day = (local.date() - START).days
        through = day * 2 + sum(local.hour >= hour for hour in HOURS)
        candidates = range(1, min(100, through) + 1)
    pending = [i for i in candidates if 1 <= i <= 100 and
               not state.get(str(i), {}).get('instagram')]
    return pending[:2]


def save(state, index):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n',
                     encoding='utf-8')
    if os.environ.get('GITHUB_ACTIONS'):
        subprocess.run(['git', 'add', str(STATE)], check=True)
        if subprocess.run(['git', 'diff', '--cached', '--quiet']).returncode:
            subprocess.run(['git', 'commit', '-m',
                            f'Record song-inspired Shayari Reel {index:03} [skip ci]'],
                           check=True)
            subprocess.run(['git', 'pull', '--rebase', 'origin', 'main'], check=True)
            subprocess.run(['git', 'push', 'origin', 'HEAD:main'], check=True)


def render(index):
    image = ART / f'{index:03}.jpg'
    if not image.is_file() or not MUSIC.is_file():
        raise FileNotFoundError(f'Artwork or music missing for song-inspired Reel {index}')
    OUT.mkdir(parents=True, exist_ok=True)
    video = OUT / f'song-reel-{index:03}.mp4'
    subprocess.run([
        'ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', '30',
        '-i', str(image), '-stream_loop', '-1', '-i', str(MUSIC), '-t', '15',
        '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p',
        '-af', 'volume=0.25,afade=t=in:st=0:d=1,afade=t=out:st=13:d=2',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-r', '30',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(video),
    ], check=True)
    return video


def normalized(value):
    return re.sub(r'[^\w]+', ' ', value.casefold()).strip()


def phrase_in_title(phrase, title):
    expected = normalized(phrase)
    actual = normalized(title)
    return bool(expected and re.search(rf'(?<!\w){re.escape(expected)}(?!\w)', actual))


def choose_audio(index, record, state, entry):
    from scripts.bible_pilot.upload import graph

    previous = entry.get('instagram_audio')
    if previous and previous.get('audio_id'):
        return {'audio_id': previous['audio_id'], 'audio_volume': 80,
                'video_volume': 0}

    used = {(item.get('instagram_audio') or {}).get('audio_id')
            for item in state.values() if isinstance(item, dict)}
    used.discard(None)
    try:
        old_state = json.loads((ROOT / 'data/shayari/image-reels-state.json').read_text())
    except FileNotFoundError:
        old_state = {}
    used.update((item.get('instagram_audio') or {}).get('audio_id')
                for item in old_state.values() if isinstance(item, dict))
    used.discard(None)

    mood_queries = TRENDING.get(record['mood'], ())
    preferred = [record['song']]
    rotated = list(mood_queries)
    if rotated:
        offset = (index - 1) % len(rotated)
        rotated = rotated[offset:] + rotated[:offset]
    queries = preferred + rotated + ['Hindi songs', 'Bollywood']
    fallback = []
    for query in queries:
        try:
            result = graph('GET', 'ig_audio', audio_type='music',
                           user_id=os.environ['IG_BUSINESS_ID'],
                           search_query=query)
        except RuntimeError as exc:
            print(f'Catalog search unavailable for {query!r}: {exc}')
            continue
        tracks = result.get('audio', [])
        fallback.extend(tracks)
        if query in preferred or query in mood_queries:
            matches = [track for track in tracks if track.get('audio_id') and
                       phrase_in_title(query, track.get('title', ''))]
            selected = next((track for track in matches
                             if track['audio_id'] not in used), None)
            if selected:
                break
    else:
        selected = None

    if not selected:
        curated = [track for track in fallback if track.get('audio_id') and
                   track.get('title', '').casefold() in CURATED_TITLES]
        selected = next((track for track in curated
                         if track['audio_id'] not in used), None)
        if not selected and curated:
            selected = curated[(index - 1) % len(curated)]
    if not selected or not selected.get('audio_id'):
        raise RuntimeError(f'No eligible catalog song found for Reel {index:03}')

    entry['instagram_audio'] = {
        'audio_id': selected['audio_id'],
        'title': selected.get('title', ''),
        'artist': selected.get('display_artist', ''),
        'inspired_by': record['song'],
    }
    save(state, index)
    print('Selected catalog music:', entry['instagram_audio'])
    return {'audio_id': selected['audio_id'], 'audio_volume': 80,
            'video_volume': 0}


def publish(index, video, record):
    from scripts.bible_instagram.instagram_retry import publish_reel

    state = state_data()
    entry = state.setdefault(str(index), {})
    caption = record['quote'] + '\n\n' + HASHTAGS
    if entry.get('instagram'):
        print(entry)
        return
    audio = choose_audio(index, record, state, entry)
    video_url = (f'https://github.com/cssmatter/Epic-Stories/releases/download/'
                 f'{RELEASE}/song-reel-{index:03}.mp4')
    publish_reel(os.environ['IG_BUSINESS_ID'], video_url, caption, entry,
                 lambda: save(state, index), audio_configuration=audio)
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
        print(value or 'No due song-inspired Shayari Reels')
        return
    if not args.index or not 1 <= args.index <= 100:
        raise SystemExit('Choose a song-inspired Reel index 1-100')
    songs = json.loads(SONGS.read_text(encoding='utf-8'))
    if len(songs) != 100:
        raise ValueError('Expected exactly 100 song-inspired Shayari entries')
    record = songs[args.index - 1]
    video = OUT / f'song-reel-{args.index:03}.mp4'
    if not args.publish_existing:
        video = render(args.index)
    if not args.render_only:
        if not video.is_file():
            raise FileNotFoundError(video)
        publish(args.index, video, record)


if __name__ == '__main__':
    main()
