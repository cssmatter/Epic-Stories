"""Publish one original Bible artwork Reel per US Eastern day in 2027."""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bible_instagram import reel_v2 as previous

MANIFEST = ROOT / 'data/bible-daily-art/manifest.json'
STATE = ROOT / 'data/bible-daily-art/upload-state.json'
READY = ROOT / 'data/bible-daily-art/READY'
ART = ROOT / 'assets/bible-daily-art/finished'
MUSIC = ROOT / 'assets/bible-daily-art/music/reflection-bed.wav'
OUT = ROOT / 'output/bible-daily-art/daily'
RELEASE = 'bible-daily-art-2027'
START = dt.date(2027, 1, 1)
TOTAL = 365
ET = ZoneInfo('America/New_York')


def read_state():
    return json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}


def due_indices(now, requested=None):
    if not READY.is_file():
        return []
    state = read_state()
    if requested:
        return [requested] if 1 <= requested <= TOTAL and not (
            state.get(str(requested), {}).get('instagram') and
            state.get(str(requested), {}).get('youtube')) else []
    local = now.astimezone(ET)
    through = min(TOTAL, (local.date() - START).days + 1)
    if local.hour < 8 or through < 1:
        return []
    posted_today = any(row.get('instagram_et_date') == local.date().isoformat()
                       for row in state.values())
    if not posted_today:
        pending_ig = [i for i in range(1, through + 1)
                      if not state.get(str(i), {}).get('instagram')]
        if pending_ig:
            return pending_ig[:1]
    pending_youtube = [i for i in range(1, through + 1)
                       if state.get(str(i), {}).get('instagram') and
                       not state.get(str(i), {}).get('youtube')]
    return pending_youtube[:1]


def run(*args):
    subprocess.run(args, check=True)


def render(index):
    from PIL import Image, ImageDraw, ImageFilter
    import qrcode

    post = json.loads(MANIFEST.read_text(encoding='utf-8'))[index - 1]
    image = ART / post['file']
    if not image.is_file() or not MUSIC.is_file():
        raise FileNotFoundError(f'Artwork or music missing for {index:03}')
    OUT.mkdir(parents=True, exist_ok=True)
    artwork = Image.open(image).convert('RGB')
    canvas = artwork.resize((1080, 1920)).filter(ImageFilter.GaussianBlur(65))
    artwork.thumbnail((1080, 1920), Image.Resampling.LANCZOS)
    canvas.paste(artwork, ((1080-artwork.width)//2, (1920-artwork.height)//2))
    canvas.save(OUT / 'art.jpg', quality=92)

    cta = Image.new('RGB', (1080, 1920), '#101a29')
    draw = ImageDraw.Draw(cta)
    draw.text((540, 190), 'Keep growing in faith', font=previous.font(55),
              fill='#f7e6ba', anchor='mm')
    draw.text((540, 280), 'Scan to study in the app', font=previous.font(37),
              fill='#f5eee0', anchor='mm')
    icon = Image.open(previous.APP).convert('RGBA').resize((190, 190))
    cta.paste(icon, (445, 355), icon)
    for label, url, x in (('iOS', previous.IOS, 65), ('Android', previous.ANDROID, 575)):
        qr = qrcode.QRCode(border=4, box_size=11,
                           error_correction=qrcode.constants.ERROR_CORRECT_H)
        qr.add_data(url)
        qr.make(fit=True)
        code = qr.make_image(fill_color='#182334', back_color='white').convert('RGB')
        cta.paste(code.resize((440, 440), Image.Resampling.NEAREST), (x, 800))
        draw.text((x + 220, 1310), label, font=previous.font(40),
                  fill='#f5eee0', anchor='mm')
    cta.save(OUT / 'cta.jpg', quality=92)

    video = OUT / f'reel-{index:03}.mp4'
    run('ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
        '-loop', '1', '-framerate', '30', '-t', '10', '-i', str(OUT / 'art.jpg'),
        '-loop', '1', '-framerate', '30', '-t', '5', '-i', str(OUT / 'cta.jpg'),
        '-i', str(MUSIC), '-filter_complex',
        '[0:v][1:v]concat=n=2:v=1:a=0,format=yuv420p[v];'
        '[2:a]atrim=duration=15,afade=t=in:st=0:d=1,afade=t=out:st=13:d=2[a]',
        '-map', '[v]', '-map', '[a]', '-t', '15', '-r', '30',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '22',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(video))
    return video


def save(state, index):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if os.environ.get('GITHUB_ACTIONS'):
        run('git', 'add', str(STATE))
        if subprocess.run(['git', 'diff', '--cached', '--quiet']).returncode:
            run('git', 'commit', '-m', f'Record 2027 Bible artwork {index:03} [skip ci]')
            run('git', 'pull', '--rebase', 'origin', 'main')
            run('git', 'push', 'origin', 'HEAD:main')


def publish(index, video, post):
    from scripts.bible_instagram.instagram_retry import publish_reel
    from youtube_uploader import upload_video

    state = read_state()
    entry = state.setdefault(str(index), {})
    if not entry.get('instagram'):
        url = (f'https://github.com/cssmatter/Epic-Stories/releases/download/'
               f'{RELEASE}/reel-{index:03}.mp4')
        publish_reel(os.environ['IG_BUSINESS_ID'], url, post['caption'], entry,
                     lambda: save(state, index))
        if entry.get('instagram'):
            entry['instagram_et_date'] = dt.datetime.now(dt.timezone.utc).astimezone(ET).date().isoformat()
            save(state, index)
    if not entry.get('youtube'):
        title = f"{post['quote']} | Daily Bible Study #Shorts"[:100]
        try:
            video_id = upload_video(str(video), title, post['caption'], category_id='27',
                                    keywords='Jesus,Bible,Bible Study,Christian,Daily Devotional',
                                    token_file='token_godisgreatest.pickle', privacy_status='public')
        except Exception as exc:
            if 'uploadLimitExceeded' in str(exc) or 'exceeded the number of videos' in str(exc):
                print(f'YouTube upload limit reached for {index:03}; Instagram is live. Will retry.')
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
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
                output.write(f'indices={value}\n')
        print(value or 'No due daily artwork')
        return
    if not args.index or not 1 <= args.index <= TOTAL:
        raise SystemExit('Choose an artwork index 1-365')
    post = json.loads(MANIFEST.read_text(encoding='utf-8'))[args.index-1]
    if post['id'] != args.index:
        raise ValueError('Manifest index mismatch')
    video = OUT / f'reel-{args.index:03}.mp4'
    if not args.publish_existing:
        video = render(args.index)
    if not args.render_only:
        publish(args.index, video, post)


if __name__ == '__main__':
    main()
