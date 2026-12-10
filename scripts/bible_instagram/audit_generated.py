"""Check native image lettering against the scheduled quote and verse."""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from rapidocr import RapidOCR

ROOT = Path(__file__).resolve().parents[2]
manifest = ROOT / 'data/bible-instagram/manifest-v2.json'
if not manifest.exists():
    manifest = ROOT / 'data/bible-instagram/manifest.json'
POSTS = json.loads(manifest.read_text(encoding='utf-8'))
ART = ROOT / 'assets/bible-instagram/generated-v2'


def norm(value):
    return re.sub(r'[^a-z0-9]+', '', value.casefold())


def main():
    ocr = RapidOCR()
    report = []
    for post in POSTS:
        path = ART / f"{post['id']:03}.png"
        if not path.exists():
            report.append({'id': post['id'], 'status': 'missing'})
            continue
        result = ocr(str(path))
        text = ' '.join(result.txts or [])
        expected = norm(post['quote'] + ' ' + post['scripture'])
        found = norm(text)
        score = SequenceMatcher(None, expected, found).ratio()
        report.append({'id': post['id'], 'score': round(score, 3), 'ocr': text})
    out = ROOT / 'output/bible-instagram-v2/audit.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('Checked:', len(report))
    print('Flagged:')
    for row in report:
        if row.get('score', 0) < .90:
            print(row)


if __name__ == '__main__':
    main()
