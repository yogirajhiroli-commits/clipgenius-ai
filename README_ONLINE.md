# Deploy ClipGenius AI online with Hugging Face Spaces (free CPU demo)

## Before you start
This is a demo deployment. CPU transcription and video rendering can be slow.
The Space has temporary storage; generated clips may disappear when the Space restarts.
Only process videos you own or have permission to download/edit, and follow YouTube's terms.

## 1. Create a Hugging Face account
Go to https://huggingface.co/ and create/sign in to your account.

## 2. Create a new Space
- Open https://huggingface.co/new-space
- Choose a name, e.g. `clipgenius-ai`
- Choose **Docker** as the Space SDK
- Choose **CPU Basic** hardware for the initial demo
- Choose Public if you want anyone with the link to use it
- Create Space

## 3. Upload this project
Upload the contents of this project folder to the Space repository:
`app.py`, `requirements.txt`, `Dockerfile`, `templates/`, and `static/`.
You can upload files using the website's Files tab, or connect GitHub/Git.

## 4. Wait for the build
The Space builds the Docker image and starts the app. The first build/model download can take a while.
Open the Space page when its status becomes Running.

## 5. Test it
Paste a short test video URL that you own or are authorized to process.
The first request downloads the Whisper model. Later requests may be faster while the Space stays awake.

## Important limitations of this MVP
- The current app processes each request synchronously. Long videos may exceed platform request limits or be interrupted.
- CPU-only speech recognition and FFmpeg encoding can be slow.
- Space local storage is temporary. Download outputs promptly.
- The basic highlight selection is heuristic, not a trained viral-content model.
- Public Spaces are accessible to anyone. Do not add private API keys or personal data to the repository.

## For a reliable public product
Next engineering steps: move processing into a background job queue, store outputs in object storage, add job progress/status polling, enforce duration/size limits, add per-user rate limits and authentication, and use a production database.
