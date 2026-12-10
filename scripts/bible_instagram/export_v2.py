"""Export generated native-text artwork without adding text or overlays."""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/bible-instagram/generated-v2'
FINISHED = ROOT / 'assets/bible-instagram/finished-v2'
MANIFEST = ROOT / 'data/bible-instagram/manifest-v2.json'
OVERRIDES = {
    4: ('Even in deep water, Christ is near.', 'A reflection on Matthew 14:22-33'),
    24: ('Your identity is found in Christ, who lives in you.', 'Galatians 2:20'),
}


def main():
    posts = json.loads((ROOT / 'data/bible-instagram/manifest.json').read_text(encoding='utf-8'))
    FINISHED.mkdir(parents=True, exist_ok=True)
    for post in posts:
        index = post['id']
        if index in OVERRIDES:
            post['quote'], post['scripture'] = OVERRIDES[index]
        post['file'] = f'{index:03}.jpg'
        verse = 'Matthew 14:22-33' if index == 4 else post['scripture']
        post['caption'] = (f"{post['quote']}\n\nRead {verse} in the "
                           '52-Week Bible Study app. Find the download links in our bio.\n\n'
                           '#Jesus #Bible #Trending #Instagram #BibleStudy')
        source = SOURCE / f'{index:03}.png'
        if not source.exists():
            raise FileNotFoundError(source)
        Image.open(source).convert('RGB').save(
            FINISHED / post['file'], quality=88, optimize=True, subsampling=0)
    MANIFEST.write_text(json.dumps(posts, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Exported {len(posts)} artworks to {FINISHED}')


if __name__ == '__main__':
    main()
