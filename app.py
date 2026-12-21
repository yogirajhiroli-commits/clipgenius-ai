import os, re, uuid, json, subprocess, shutil
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

BASE = Path(__file__).resolve().parent
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024 * 1024

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout)[-2500:])
    return p.stdout

def require_tool(name):
    if not shutil.which(name):
        raise RuntimeError(f"{name} is not installed or not on PATH. Install FFmpeg and restart your terminal.")

def download_youtube(url, work):
    # Only use videos you own or are authorized to download/edit.
    require_tool("ffmpeg")
    from yt_dlp import YoutubeDL
    target = str(work / "source.%(ext)s")
    opts = {
        "format": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
        "outtmpl": target,
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        path = Path(ydl.prepare_filename(info))
        if not path.exists():
            candidates = list(work.glob("source.*"))
            if not candidates:
                raise RuntimeError("The downloaded video file could not be found.")
            path = candidates[0]
        # yt-dlp may merge into mp4
        mp4 = work / "source.mp4"
        if mp4.exists():
            path = mp4
        return path, info.get("title", "YouTube video")

def get_duration(video):
    require_tool("ffprobe")
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(video)])
    return float(out.strip())

def transcribe(video):
    from faster_whisper import WhisperModel
    model = WhisperModel(os.getenv("WHISPER_MODEL", "base"), device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(video), vad_filter=True, word_timestamps=False)
    return [{"start": float(s.start), "end": float(s.end), "text": s.text.strip()} for s in segments if s.text.strip()]

def sentence_units(segments):
    units, buf = [], []
    for s in segments:
        buf.append(s)
        joined = " ".join(x["text"] for x in buf)
        if re.search(r'[.!?]["\']?$', s["text"].strip()) or (buf[-1]["end"] - buf[0]["start"] >= 12):
            units.append({"start": buf[0]["start"], "end": buf[-1]["end"], "text": joined})
            buf = []
    if buf:
        units.append({"start": buf[0]["start"], "end": buf[-1]["end"],
                      "text": " ".join(x["text"] for x in buf)})
    return units

HOOK_WORDS = ["secret", "mistake", "why", "how", "best", "worst", "never", "always",
              "important", "surprising", "incredible", "problem", "solution", "truth",
              "actually", "finally", "number", "first", "easy", "money", "free"]

def choose_clips(segments, duration, count=5, target=40):
    units = sentence_units(segments)
    if not units:
        raise RuntimeError("No speech was detected. Try a video with clear spoken audio.")
    # Candidate windows are transcript-centered, 25-55 seconds long.
    candidates = []
    for i, u in enumerate(units):
        start = max(0, u["start"] - 2)
        end = min(duration, start + target)
        if end - start < 18:
            continue
        text = " ".join(x["text"] for x in units if x["start"] < end and x["end"] > start)
        words = re.findall(r"\b[\w']+\b", text.lower())
        if len(words) < 25:
            continue
        score = sum(1.7 for w in HOOK_WORDS if w in words)
        score += min(len(words) / 100, 1.5)
        score += min(text.count("?") * 0.5, 1.5)
        score += min(text.count("!") * 0.35, 1.0)
        # Prefer a self-contained, reasonably dense spoken passage.
        score += min((len(words) / max(end-start, 1)) / 3, 1.5)
        candidates.append({"start": start, "end": end, "text": text, "score": score})
    candidates.sort(key=lambda c: c["score"], reverse=True)
    chosen = []
    for c in candidates:
        if all(c["end"] <= x["start"] or c["start"] >= x["end"] for x in chosen):
            chosen.append(c)
        if len(chosen) >= count:
            break
    if not chosen:
        # fallback: evenly spaced clips
        step = max(25, duration / max(count, 1))
        for i in range(count):
            s = min(max(0, i * step), max(0, duration - 25))
            chosen.append({"start": s, "end": min(duration, s + target), "text": "", "score": 0})
    return sorted(chosen, key=lambda c: c["start"])

def srt_time(seconds):
    ms = int(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def write_srt(segments, clip_start, clip_end, path):
    rows, idx = [], 1
    for seg in segments:
        a, b = max(seg["start"], clip_start), min(seg["end"], clip_end)
        if b <= a:
            continue
        txt = seg["text"].replace("-->", "→").strip()
        if not txt:
            continue
        rows += [str(idx), f"{srt_time(a-clip_start)} --> {srt_time(b-clip_start)}", txt, ""]
        idx += 1
    path.write_text("\n".join(rows), encoding="utf-8")

def render_clip(video, clip, all_segments, dest):
    require_tool("ffmpeg")
    srt = dest.with_suffix(".srt")
    write_srt(all_segments, clip["start"], clip["end"], srt)
    # Portrait center crop; captions are burned in when FFmpeg has libass.
    escaped = str(srt).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920,setsar=1,"
          f"subtitles='{escaped}':force_style='FontName=Arial,FontSize=17,"
          "Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
          "BorderStyle=1,Outline=3,Shadow=1,Alignment=2,MarginV=150'")
    try:
        run(["ffmpeg", "-y", "-ss", str(clip["start"]), "-i", str(video),
             "-t", str(clip["end"]-clip["start"]), "-vf", vf,
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
             "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dest)])
    except Exception:
        # Fallback without subtitles if the FFmpeg build lacks libass.
        run(["ffmpeg", "-y", "-ss", str(clip["start"]), "-i", str(video),
             "-t", str(clip["end"]-clip["start"]), "-vf",
             "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
             "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dest)])
    finally:
        if srt.exists():
            srt.unlink()

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/generate")
def generate():
    url = request.form.get("url", "").strip()
    if not re.match(r"^https?://(www\.)?(youtube\.com|youtu\.be)/", url):
        return jsonify(error="Please enter a valid YouTube video URL."), 400
    job = uuid.uuid4().hex[:10]
    work = OUT / job
    work.mkdir(parents=True, exist_ok=True)
    try:
        video, title = download_youtube(url, work)
        duration = get_duration(video)
        if duration > 3 * 60 * 60:
            raise RuntimeError("For this MVP, videos must be 3 hours or shorter.")
        transcript = transcribe(video)
        clips = choose_clips(transcript, duration)
        results = []
        for i, clip in enumerate(clips, 1):
            filename = f"clip_{i}.mp4"
            render_clip(video, clip, transcript, work / filename)
            results.append({"name": filename, "url": f"/outputs/{job}/{filename}",
                            "start": round(clip["start"]), "end": round(clip["end"]),
                            "text": clip["text"][:220]})
        return jsonify(job=job, title=title, clips=results,
                       note="AI ranking is heuristic in this free MVP; review clips before publishing.")
    except Exception as e:
        return jsonify(error=str(e)), 500

@app.get("/outputs/<job>/<filename>")
def output_file(job, filename):
    return send_from_directory(OUT / secure_filename(job), secure_filename(filename), as_attachment=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "7860")), debug=False)
