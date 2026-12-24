import os
import re
from flask import Flask, jsonify, request
from yt_dlp import YoutubeDL

app = Flask(__name__)
PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Best part of the song</title>
<style>
  :root { color-scheme: light dark; }
  body { font-family: "Trebuchet MS", sans-serif; max-width: 40rem; margin: 3rem auto; padding: 0 1rem; }
  input { width: 100%; box-sizing: border-box; padding: .8rem; font-size: 1rem; }
  button { margin-top: .7rem; padding: .7rem 1.2rem; font-size: 1rem; border: 0; background: #5b2a86; color: #fff; cursor: pointer; }
  iframe { width: 100%; aspect-ratio: 16/9; border: 0; margin-top: 1rem; }
</style>
</head>
<body>
  <h1>Find the most replayed part of a song</h1>
  <input id="url" placeholder="Paste a YouTube link">
  <button id="go">Find best part</button>
  <p id="msg" role="status"></p>
  <div id="player"></div>
<script>
const $ = id => document.getElementById(id);
const time = s => Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
$("go").onclick = async () => {
  $("msg").textContent = "Checking the video…";
  $("player").replaceChildren();
  $("go").disabled = true;
  try {
    const res = await fetch("/peak?url=" + encodeURIComponent($("url").value));
    const text = await res.text();
    let data;
    try { data = JSON.parse(text); }
    catch { throw new Error(`Server sent a web page, not data (status ${res.status}).`); }
    if (!res.ok) throw new Error(data.error);
    if (!data.parts.length) throw new Error("No clear peak part found in this video.");
    $("msg").textContent = `${data.title}: ${data.parts.length} peak part(s)`;
    const frame = document.createElement("iframe");
    frame.allow = "autoplay; encrypted-media";
    const play = part => {
      frame.src = `https://www.youtube.com/embed/${data.id}?start=${part.start}&end=${part.end}&autoplay=1`;
    };
    data.parts.forEach((part, i) => {
      const button = document.createElement("button");
      button.textContent = `Part ${i + 1}: ${time(part.start)} to ${time(part.end)}`;
      button.style.marginRight = ".5rem";
      button.onclick = () => play(part);
      $("player").append(button);
    });
    $("player").append(frame);
    play(data.parts[0]);
  } catch (e) {
    $("msg").textContent = e.message;
  }
  $("go").disabled = false;
};
</script>
</body>
</html>
"""
ID_RE = re.compile(r"(?:youtu\.be/|[?&]v=|/shorts/)([\w-]{11})")


@app.errorhandler(Exception)
def show_error(exc):
    app.logger.exception(exc)
    code = getattr(exc, "code", 500)
    return jsonify(error=f"Server error {code}: {type(exc).__name__}: {str(exc)[:300]}"), code


@app.route("/")
def home():
    return PAGE


def top_parts(heatmap, count=3):
    peaks = []
    for i, p in enumerate(heatmap):
        if p["start_time"] < 10:  # everyone watches the opening
            continue
        before = heatmap[i - 1]["value"] if i > 0 else 0
        after = heatmap[i + 1]["value"] if i + 1 < len(heatmap) else 0
        if p["value"] >= before and p["value"] >= after:
            peaks.append(p)
    peaks.sort(key=lambda p: p["value"], reverse=True)

    parts = []
    for p in peaks:
        if p["value"] < peaks[0]["value"] * 0.4:  # too weak to count
            break
        start = max(0, int((p["start_time"] + p["end_time"]) / 2) - 10)
        if all(abs(start - q["start"]) >= 30 for q in parts):
            parts.append({"start": start, "end": start + 20})
        if len(parts) == count:
            break
    return sorted(parts, key=lambda q: q["start"])


@app.route("/peak")
def peak():
    match = ID_RE.search(request.args.get("url", ""))
    if not match:
        return jsonify(error="Paste a valid YouTube video link."), 400
    video_id = match.group(1)
    try:
        options = {"quiet": True, "skip_download": True,
                   "ignore_no_formats_error": True}
        if os.environ.get("PROXY_URL"):
            options["proxy"] = os.environ["PROXY_URL"]
        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(
                f"https://www.youtube.com/watch?v={video_id}", download=False)
    except Exception as exc:
        app.logger.warning(exc)
        return jsonify(error=f"Could not read this video: {str(exc)[:300]}"), 502

    heatmap = info.get("heatmap")
    if not heatmap:
        return jsonify(error="YouTube has no 'Most replayed' graph for this video."), 404

    parts = top_parts(heatmap)
    return jsonify(id=video_id, title=info.get("title", "Video"), parts=parts)


if __name__ == "__main__":
    app.run(debug=True)
