"""Separate five-per-day Christmas/New Year Instagram Reel campaign."""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bible_instagram import reel_v2 as renderer

MANIFEST = ROOT / 'data/bible-christmas/manifest.json'
STATE = ROOT / 'data/bible-christmas/upload-state.json'
ART = ROOT / 'assets/bible-christmas/finished'
VOICE = ROOT / 'assets/bible-christmas/voice-moss'
OUT = ROOT / 'output/bible-christmas/daily'
RELEASE = 'bible-christmas-reels'
START = dt.date(2026, 12, 10)
HOURS = (9, 12, 15, 18, 21)
READY = ROOT / 'data/bible-christmas/READY'


def selected_index(now):
    if not READY.is_file():
        return None
    local = now.astimezone(ZoneInfo('America/New_York'))
    if local.hour not in HOURS:
        return None
    index = (local.date() - START).days * 5 + HOURS.index(local.hour) + 1
    return index if 1 <= index <= 160 else None


def due_indices(now, requested=None):
    if not READY.is_file():
        return []
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    if requested:
        candidates = [requested]
    else:
        local = now.astimezone(ZoneInfo('America/New_York'))
        day = (local.date() - START).days
        candidates = [day * 5 + slot + 1 for slot, hour in enumerate(HOURS)
                      if local.hour >= hour]
        if not candidates:
            candidates = [(day - 1) * 5 + slot + 1 for slot in range(5)]
    return [index for index in candidates if 1 <= index <= 160 and
            not state.get(str(index), {}).get('instagram')]


def make_frames(index):
    from PIL import Image, ImageDraw, ImageFilter
    import qrcode
    image = Image.open(ART / f'{index:03}.jpg').convert('RGB')
    canvas = Image.new('RGB', (1080, 1920), '#090e20')
    background = image.resize((1080, 1920)).filter(ImageFilter.GaussianBlur(70))
    canvas.paste(background, (0, 0))
    # Preserve the generated typography and the full portrait composition.
    image.thumbnail((1080, 1920), Image.Resampling.LANCZOS)
    canvas.paste(image, ((1080-image.width)//2, (1920-image.height)//2))
    canvas.save(OUT / 'art.jpg', quality=92)
    cta = Image.new('RGB', (1080, 1920), '#0b1125')
    draw = ImageDraw.Draw(cta)
    draw.text((540, 195), 'Continue your Bible study', font=renderer.font(54),
              fill='#e9d6a4', anchor='mm')
    draw.text((540, 285), 'Scan to download the app', font=renderer.font(36),
              fill='#f5eee0', anchor='mm')
    icon = Image.open(renderer.APP).convert('RGBA').resize((190, 190))
    cta.paste(icon, (445, 355), icon)
    for label, url, x in (('iOS', renderer.IOS, 65), ('Android', renderer.ANDROID, 575)):
        qr = qrcode.QRCode(border=4, box_size=11, error_correction=qrcode.constants.ERROR_CORRECT_H)
        qr.add_data(url)
        qr.make(fit=True)
        code = qr.make_image(fill_color='#181b27', back_color='white').convert('RGB')
        cta.paste(code.resize((440, 440), Image.Resampling.NEAREST), (x, 800))
        draw.text((x+220, 1310), label, font=renderer.font(40), fill='#f5eee0', anchor='mm')
    cta.save(OUT / 'cta.jpg', quality=92)


def save(state, index):
    STATE.write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')
    if os.environ.get('GITHUB_ACTIONS'):
        subprocess.run(['git', 'add', str(STATE)], check=True)
        if subprocess.run(['git', 'diff', '--cached', '--quiet']).returncode:
            subprocess.run(['git', 'commit', '-m', f'Record Christmas Reel {index:03} [skip ci]'], check=True)
            subprocess.run(['git', 'pull', '--rebase', 'origin', 'main'], check=True)
            subprocess.run(['git', 'push', 'origin', 'HEAD:main'], check=True)


def publish(index, post):
    from scripts.bible_instagram.instagram_retry import publish_reel
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    entry = state.setdefault(str(index), {})
    if not entry.get('instagram'):
        account = os.environ['IG_BUSINESS_ID']
        url = f'https://github.com/cssmatter/Epic-Stories/releases/download/{RELEASE}/reel-{index:03}.mp4'
        publish_reel(account, url, post['caption'], entry, lambda: save(state, index))
    print(entry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', type=int)
    parser.add_argument('--select-only', action='store_true')
    parser.add_argument('--render-only', action='store_true')
    parser.add_argument('--publish-existing', action='store_true')
    parser.add_argument('--due', action='store_true')
    args = parser.parse_args()
    index = args.index or selected_index(dt.datetime.now(dt.timezone.utc))
    if args.due:
        indices = due_indices(dt.datetime.now(dt.timezone.utc), args.index)
        value = ' '.join(map(str, indices))
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
                output.write(f'indices={value}\n')
        print(value or 'No due Reels')
        return
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    if args.select_only:
        if index and state.get(str(index), {}).get('instagram'):
            index = None
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
                output.write(f'index={index or ""}\n')
        print(index or 'Outside campaign slot or already published')
        return
    if not index or not 1 <= index <= 160:
        raise SystemExit('No valid Christmas post selected')
    post = json.loads(MANIFEST.read_text(encoding='utf-8'))[index-1]
    if post['id'] != index or not (ART / post['file']).is_file():
        raise FileNotFoundError(f'Artwork missing or mismatched for {index}')
    if not (VOICE / f'{index:03}.mp3').is_file():
        raise FileNotFoundError(f'MOSS voice missing for {index}')
    renderer.OUT = OUT
    renderer.VOICE = VOICE
    renderer.make_frames = make_frames
    if not args.publish_existing:
        renderer.make_video(index)
    if not args.render_only:
        publish(index, post)


if __name__ == '__main__':
    main()
