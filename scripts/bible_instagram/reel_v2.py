"""Render and publish the 100 native-lettering quote artworks as daily Reels/Shorts."""
import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
MANIFEST = ROOT / 'data/bible-instagram/manifest-v2.json'
STATE = ROOT / 'data/bible-instagram/v2-reel-upload-state.json'
OUT = ROOT / 'output/bible-instagram-v2/daily'
APP = ROOT / 'assets/bible-year/app.png'
VOICE = ROOT / 'assets/bible-instagram/voice-moss-v1'
HOURS = (8, 11, 14, 17, 20)
START = dt.date(2026, 12, 10)
RELEASE = 'bible-instagram-v2-reels'
IOS = 'https://apps.apple.com/app/id6770936148'
ANDROID = 'https://play.google.com/store/apps/details?id=com.cssmatter.biblestudylibrary'


def selected_index(now):
    local = now.astimezone(ZoneInfo('America/New_York'))
    if local.hour not in HOURS:
        return None
    index = 1 + (local.date() - START).days * 5 + HOURS.index(local.hour)
    return index if 1 <= index <= 100 else None


def due_indices(now, requested=None):
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    if requested:
        candidates = [requested]
    else:
        local = now.astimezone(ZoneInfo('America/New_York'))
        day = (local.date() - START).days
        due_through = day * 5 + sum(local.hour >= hour for hour in HOURS)
        # The campaign became live on December 12. Earlier artwork remains
        # archived; every due post from launch onward stays in the retry queue.
        candidates = range(11, min(100, due_through) + 1)
    pending = [index for index in candidates if 1 <= index <= 100 and
               not (state.get(str(index), {}).get('youtube') and
                    state.get(str(index), {}).get('instagram'))]
    # Keep new Instagram posts on schedule even while the YouTube account is
    # temporarily upload-limited and older Shorts await a retry.
    pending.sort(key=lambda index: bool(state.get(str(index), {}).get('instagram')))
    return pending[:5]


def run(*args):
    subprocess.run(args, check=True)


def duration(path):
    result = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                                      'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(path)])
    return float(result)


def font(size):
    from PIL import ImageFont
    for path in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                 'C:/Windows/Fonts/arial.ttf'):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_frames(index):
    from PIL import Image, ImageDraw, ImageFilter
    import qrcode

    image = Image.open(ROOT / f'assets/bible-instagram/finished-v2/{index:03}.jpg').convert('RGB')
    canvas = Image.new('RGB', (1080, 1920), '#f5f1e9')
    background = image.resize((1080, 1920)).filter(ImageFilter.GaussianBlur(75))
    canvas.paste(background, (0, 0))
    canvas.paste(image.resize((1080, 1350)), (0, 225))
    canvas.save(OUT / 'art.jpg', quality=93)

    cta = Image.new('RGB', (1080, 1920), '#f5f1e9')
    draw = ImageDraw.Draw(cta)
    draw.text((540, 190), 'Continue your Bible study', font=font(56),
              fill='#3b302a', anchor='mm')
    draw.text((540, 280), 'Scan to download the app', font=font(38),
              fill='#5a4d41', anchor='mm')
    icon = Image.open(APP).convert('RGBA').resize((190, 190))
    cta.paste(icon, (445, 355), icon)
    for name, url, x in (('iOS', IOS, 65), ('Android', ANDROID, 575)):
        qr = qrcode.QRCode(border=4, box_size=11,
                           error_correction=qrcode.constants.ERROR_CORRECT_H)
        qr.add_data(url)
        qr.make(fit=True)
        code = qr.make_image(fill_color='#292b27', back_color='white').convert('RGB')
        cta.paste(code.resize((440, 440), Image.Resampling.NEAREST), (x, 800))
        draw.text((x + 220, 1310), name, font=font(40), fill='#3b302a', anchor='mm')
    cta.save(OUT / 'cta.jpg', quality=93)


def make_voice(index):
    for source, destination in ((VOICE / f'{index:03}.mp3', OUT / 'quote.mp3'),
                                (VOICE / 'cta.mp3', OUT / 'cta.mp3')):
        if not source.is_file():
            raise FileNotFoundError(f'MOSS-TTS-Nano voice missing: {source}')
        shutil.copyfile(source, destination)


def make_video(index):
    OUT.mkdir(parents=True, exist_ok=True)
    make_frames(index)
    make_voice(index)
    # Hold the quote artwork for exactly 10 seconds, then the QR card for 5.
    # Speed up speech only when needed, leaving a short pause at each end.
    for name, seconds, voice in (('art', 10, 'quote'), ('cta', 5, 'cta')):
        target = OUT / f'{name}.mp4'
        speed = max(1.0, duration(OUT / f'{voice}.mp3') / (seconds - .35))
        tempo = []
        while speed > 2:
            tempo.append('atempo=2')
            speed /= 2
        tempo.append(f'atempo={speed:.4f}')
        tempo.append('apad')
        run('ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-loop', '1',
            '-framerate', '30', '-i', str(OUT / f'{name}.jpg'),
            '-i', str(OUT / f'{voice}.mp3'),
            '-vf', 'format=yuv420p', '-c:v', 'libx264', '-preset', 'fast',
            '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-af', ','.join(tempo),
            '-frames:v', str(seconds * 30), '-t', str(seconds),
            '-movflags', '+faststart', str(target))
    (OUT / 'parts.txt').write_text("file 'art.mp4'\nfile 'cta.mp4'\n", encoding='utf-8')
    result = OUT / f'reel-{index:03}.mp4'
    run('ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat',
        '-safe', '0', '-i', str(OUT / 'parts.txt'), '-c', 'copy', '-t', '15',
        '-movflags', '+faststart', str(result))
    return result


def save(state, index):
    STATE.write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')
    if os.environ.get('GITHUB_ACTIONS'):
        run('git', 'add', str(STATE))
        if subprocess.run(['git', 'diff', '--cached', '--quiet']).returncode:
            run('git', 'commit', '-m', f'Record Bible image reel {index:03} [skip ci]')
            run('git', 'pull', '--rebase', 'origin', 'main')
            run('git', 'push', 'origin', 'HEAD:main')


def publish(index, path, post):
    from youtube_uploader import upload_video
    from scripts.bible_instagram.instagram_retry import publish_reel

    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    entry = state.setdefault(str(index), {})
    caption = (f"{post['quote']}\n\nSee more Bible studies in our app. Check the link in our bio.\n\n"
               '#Jesus #Bible #BibleStudy #Christian #Faith #Prayer #Scripture #ChristianReels #Trending')
    # Instagram is the primary destination for this campaign. A YouTube
    # upload-limit error must not prevent the Reel from being published.
    if not entry.get('instagram'):
        account = os.environ['IG_BUSINESS_ID']
        url = (f'https://github.com/cssmatter/Epic-Stories/releases/download/'
               f'{RELEASE}/reel-{index:03}.mp4')
        publish_reel(account, url, caption, entry, lambda: save(state, index))
    if not entry.get('youtube'):
        title = f"{post['quote']} | Bible Study #Shorts"[:100]
        try:
            video_id = upload_video(str(path), title, caption, category_id='27',
                                    keywords='Jesus,Bible,Bible Study,Christian,Shorts',
                                    token_file='token_godisgreatest.pickle', privacy_status='public')
        except Exception as exc:
            if 'uploadLimitExceeded' in str(exc) or 'exceeded the number of videos' in str(exc):
                print(f'YouTube upload limit reached for reel {index:03}; Instagram is published. Retrying later.')
                return
            raise
        if not video_id:
            raise RuntimeError('YouTube did not return an ID')
        entry['youtube'] = f'https://youtu.be/{video_id}'
        save(state, index)
    print(entry)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--index', type=int)
    ap.add_argument('--select-only', action='store_true')
    ap.add_argument('--render-only', action='store_true')
    ap.add_argument('--publish-existing', action='store_true')
    ap.add_argument('--due', action='store_true')
    args = ap.parse_args()
    index = args.index or selected_index(dt.datetime.now(dt.timezone.utc))
    if args.due:
        indices = due_indices(dt.datetime.now(dt.timezone.utc), args.index)
        value = ' '.join(map(str, indices))
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
                out.write(f'indices={value}\n')
        print(value or 'No due Reels')
        return
    if args.select_only:
        if index and STATE.exists():
            previous = json.loads(STATE.read_text(encoding='utf-8')).get(str(index), {})
            if previous.get('youtube') and previous.get('instagram'):
                print(f'Already published: {index}')
                index = None
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
                out.write(f'index={index or ""}\n')
        print(index or 'Outside posting hours')
        return
    if not index or not 1 <= index <= 100:
        raise SystemExit('No valid post selected')
    post = json.loads(MANIFEST.read_text(encoding='utf-8'))[index - 1]
    path = OUT / f'reel-{index:03}.mp4' if args.publish_existing else make_video(index)
    if not args.render_only:
        publish(index, path, post)
    print(path)


if __name__ == '__main__':
    main()
