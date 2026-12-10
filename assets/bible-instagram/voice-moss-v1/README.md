# Bible Reel narration

The MP3 files in this folder were generated locally with
[MOSS-TTS-Nano](https://github.com/OpenMOSS/MOSS-TTS-Nano), using its English
`Adam` voice preset. `001.mp3` through `100.mp3` read the corresponding quote
from `data/bible-instagram/manifest-v2.json`; `cta.mp3` reads the download card.

The scheduled workflow uses these finished audio files. It does not download
the model or call Microsoft Edge TTS when publishing a Reel. To regenerate the
files, run `python scripts/bible_instagram/generate_moss_audio.py --model-repo
C:\git\MOSS-TTS-Nano` from this repository on a machine with the model files.
