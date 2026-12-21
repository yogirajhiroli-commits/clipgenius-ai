# ClipGenius AI — local MVP

A beginner-friendly prototype that accepts a YouTube URL, downloads the video, transcribes speech with Faster-Whisper, ranks candidate moments using simple transcript heuristics, and exports up to five vertical 9:16 MP4 clips.

## Important
- Only process videos you own or have explicit permission to download and edit.
- Respect YouTube's Terms of Service, copyright, and the creator's rights. This is a local prototype, not a guarantee that downloading is permitted.
- "Automatic highlight detection" is a basic heuristic (hook words, questions, punctuation, and speech density), not a trained viral-prediction model. Always review clips before publishing.
- Processing runs locally. The first Whisper run downloads a speech model and can take several minutes. CPU processing can be slow.

## Requirements
- Python 3.10–3.12
- FFmpeg installed and available on PATH (`ffmpeg` and `ffprobe` commands work)
- Internet for downloading permitted source videos and the first model download

## Setup — Windows
1. Install Python from https://www.python.org/downloads/ and tick **Add Python to PATH**.
2. Install FFmpeg. One simple option is `winget install Gyan.FFmpeg`, then close and reopen Command Prompt.
3. Unzip this project.
4. Open Command Prompt inside the `clipgenius_mvp` folder.
5. Create and activate a virtual environment:

   ```bat
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   ```

6. Install dependencies:

   ```bat
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

7. Start the website:

   ```bat
   python app.py
   ```

8. Open http://127.0.0.1:5000 in your browser.

## Setup — macOS / Linux
Install Python 3.10–3.12 and FFmpeg using your package manager, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

## How it works
1. yt-dlp retrieves the selected video (subject to access and platform restrictions).
2. Faster-Whisper creates a transcript.
3. The app scores transcript windows and selects non-overlapping moments.
4. FFmpeg crops to a centered 9:16 frame, burns in subtitles when the installed FFmpeg build supports the subtitles filter, and writes MP4 files to `outputs/`.

## Troubleshooting
- **`ffmpeg` not found:** install FFmpeg, reopen the terminal, and verify `ffmpeg -version`.
- **`No module named ...`:** activate `.venv` and run `pip install -r requirements.txt`.
- **YouTube says sign-in required / unavailable:** do not try to bypass access controls. Use a video you can lawfully access and process; this MVP does not support authenticated or private videos.
- **No speech detected:** choose a video with clear spoken audio.
- **Slow processing:** set `WHISPER_MODEL=tiny` (faster, less accurate) or `small` (slower, more accurate). On Windows Command Prompt: `set WHISPER_MODEL=tiny` before `python app.py`.
- **Captions missing:** your FFmpeg build may not include libass. The video still exports with vertical cropping; install an FFmpeg build with libass support for burned-in subtitles.

## Next improvements
A production version should add job queues, progress reporting, upload support, face-aware reframing, better highlight models, storage limits, authentication, rate limits, and a compliant source-video workflow.


## Online demo deployment
See `README_ONLINE.md` for deploying the Docker app to Hugging Face Spaces.
