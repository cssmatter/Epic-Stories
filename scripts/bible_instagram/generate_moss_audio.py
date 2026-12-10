"""Generate and cache MOSS-TTS-Nano voice for all Bible quote Reels.

Run locally with the model repository and its ONNX weights installed. The
scheduled GitHub workflow consumes the finished MP3 files, not the model.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'data/bible-instagram/manifest-v2.json'
DEST = ROOT / 'assets/bible-instagram/voice-moss-v1'
CTA = 'Scan to download the Bible Study app.'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-repo', type=Path, required=True)
    parser.add_argument('--index', type=int, help='Generate one quote only')
    parser.add_argument('--cta-only', action='store_true', help='Generate the QR-card line only')
    parser.add_argument('--voice', default='Adam')
    args = parser.parse_args()
    repo = args.model_repo.resolve()
    sys.path.insert(0, str(repo))
    from onnx_tts_runtime import OnnxTtsRuntime

    runtime = OnnxTtsRuntime(model_dir=repo / 'models', thread_count=4,
                             max_new_frames=375, do_sample=True,
                             sample_mode='fixed', execution_provider='cpu')
    posts = json.loads(MANIFEST.read_text(encoding='utf-8'))
    selected = [] if args.cta_only else ([posts[args.index - 1]] if args.index else posts)
    jobs = [(f"{post['id']:03}.mp3", post['quote']) for post in selected]
    if not args.index:
        jobs.append(('cta.mp3', CTA))
    DEST.mkdir(parents=True, exist_ok=True)
    for name, text in jobs:
        output = DEST / name
        if output.exists() and output.stat().st_size > 1000:
            print(f'cached {name}', flush=True)
            continue
        with tempfile.TemporaryDirectory() as temp:
            wav = Path(temp) / 'voice.wav'
            runtime.synthesize(text=text, voice=args.voice,
                               output_audio_path=wav, sample_mode='fixed',
                               do_sample=True, streaming=True,
                               max_new_frames=375, seed=42,
                               enable_wetext=False,
                               enable_normalize_tts_text=True)
            subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
                            '-i', str(wav), '-ac', '1', '-ar', '48000',
                            '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                            '-codec:a', 'libmp3lame', '-b:a', '96k',
                            str(output)], check=True)
        print(f'generated {name}', flush=True)


if __name__ == '__main__':
    main()
