"""Generate the Christmas campaign's quote voiceovers with local MOSS ONNX."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'data/bible-christmas/manifest.json'
DEST = ROOT / 'assets/bible-christmas/voice-moss'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-repo', type=Path, required=True)
    parser.add_argument('--index', type=int)
    parser.add_argument('--voice', default='Adam')
    args = parser.parse_args()
    repo = args.model_repo.resolve()
    sys.path.insert(0, str(repo))
    from onnx_tts_runtime import OnnxTtsRuntime
    runtime = OnnxTtsRuntime(model_dir=repo / 'models', thread_count=4,
                             max_new_frames=375, do_sample=True,
                             sample_mode='fixed', execution_provider='cpu')
    posts = json.loads(MANIFEST.read_text(encoding='utf-8'))
    selected = [posts[args.index-1]] if args.index else posts
    jobs = [(f"{post['id']:03}.mp3", post['quote']) for post in selected]
    if not args.index:
        jobs.append(('cta.mp3', 'Scan to download the Bible Study app.'))
    DEST.mkdir(parents=True, exist_ok=True)
    for name, text in jobs:
        output = DEST / name
        if output.exists() and output.stat().st_size > 1000:
            continue
        with tempfile.TemporaryDirectory() as temp:
            wav = Path(temp) / 'voice.wav'
            runtime.synthesize(text=text, voice=args.voice, output_audio_path=wav,
                               sample_mode='fixed', do_sample=True, streaming=True,
                               max_new_frames=375, seed=42, enable_wetext=False,
                               enable_normalize_tts_text=True)
            subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
                            '-i', str(wav), '-ac', '1', '-ar', '48000',
                            '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                            '-codec:a', 'libmp3lame', '-b:a', '96k', str(output)], check=True)
        print(f'generated {name}', flush=True)

if __name__ == '__main__':
    main()
