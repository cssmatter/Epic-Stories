"""Spot-check MOSS narration against the quote manifest with local Whisper."""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parents[2]
VOICE = ROOT / 'assets/bible-instagram/voice-moss-v1'
POSTS = json.loads((ROOT / 'data/bible-instagram/manifest-v2.json').read_text(encoding='utf-8'))
INDICES = (1, 4, 21, 33, 50, 75, 100)


def clean(text):
    return re.sub(r'[^a-z0-9]+', '', text.casefold())


def main():
    model = WhisperModel('base', device='cpu', compute_type='int8')
    for index in INDICES:
        expected = POSTS[index - 1]['quote']
        segments, _ = model.transcribe(str(VOICE / f'{index:03}.mp3'), language='en')
        heard = ' '.join(segment.text.strip() for segment in segments)
        score = SequenceMatcher(None, clean(expected), clean(heard)).ratio()
        print(f'{index:03}: {score:.2f} {heard}')
        if score < .75:
            raise RuntimeError(f'MOSS narration {index:03} needs review')
    segments, _ = model.transcribe(str(VOICE / 'cta.mp3'), language='en')
    heard = ' '.join(segment.text.strip() for segment in segments)
    print(f'cta: {heard}')
    if SequenceMatcher(None, clean('Scan to download the Bible Study app.'),
                       clean(heard)).ratio() < .75:
        raise RuntimeError('MOSS CTA narration needs review')


if __name__ == '__main__':
    main()
