import json
import os
import re
from flask import Flask, jsonify, request
from urllib.request import Request, urlopen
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
  <div id="save" hidden>
    <button id="savePublic">Save to public library</button>
    <button id="savePrivate">Save to my private library</button>
  </div>
  <div id="player"></div>
  <h2>Public library</h2>
  <ul id="publicList"></ul>
  <h2>My private library</h2>
  <ul id="privateList"></ul>
<script>
const $ = id => document.getElementById(id);
const time = s => Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
let current = null;
const mine = () => {
  try { return JSON.parse(localStorage.getItem("songs")) || []; } catch { return []; }
};
const store = songs => localStorage.setItem("songs", JSON.stringify(songs));

async function api(path, options) {
  const res = await fetch(path, options);
  const text = await res.text();
  let data;
  try { data = JSON.parse(text); }
  catch { throw new Error(`Server sent a web page, not data (status ${res.status}).`); }
  if (!res.ok) throw new Error(data.error);
  return data;
}

function button(label, action) {
  const b = document.createElement("button");
  b.textContent = label;
  b.style.marginRight = ".5rem";
  b.onclick = action;
  return b;
}

function show(song) {
  current = song;
  $("player").replaceChildren();
  $("save").hidden = !song.parts.length;
  if (!song.parts.length) {
    $("msg").textContent = "No clear peak part found in this video.";
    return;
  }
  $("msg").textContent = `${song.title}: ${song.parts.length} peak part(s)`;
  const frame = document.createElement("iframe");
  frame.allow = "autoplay; encrypted-media";
  const play = p => {
    frame.src = `https://www.youtube.com/embed/${song.id}?start=${p.start}&end=${p.end}&autoplay=1`;
  };
  song.parts.forEach((p, i) =>
    $("player").append(button(`Part ${i + 1}: ${time(p.start)} to ${time(p.end)}`, () => play(p))));
  $("player").append(frame);
  play(song.parts[0]);
}

function fill(list, songs, remove) {
  $(list).replaceChildren(...songs.map(song => {
    const li = document.createElement("li");
    li.append(button(song.title, () => show(song)));
    if (remove) li.append(button("Remove", () => remove(song.id)));
    return li;
  }));
  if (!songs.length) $(list).textContent = "No songs saved yet.";
}

const loadPrivate = () => fill("privateList", mine(), id => {
  store(mine().filter(s => s.id !== id));
  loadPrivate();
});

async function loadPublic() {
  try { fill("publicList", (await api("/public")).songs); }
  catch (e) { $("publicList").textContent = e.message; }
}

$("go").onclick = async () => {
  $("msg").textContent = "Checking the video…";
  $("player").replaceChildren();
  $("save").hidden = true;
  $("go").disabled = true;
  try { show(await api("/peak?url=" + encodeURIComponent($("url").value))); }
  catch (e) { $("msg").textContent = e.message; }
  $("go").disabled = false;
};

$("savePublic").onclick = async () => {
  try {
    await api("/public/" + current.id, { method: "POST" });
    $("msg").textContent = "Saved to the public library.";
    loadPublic();
  } catch (e) { $("msg").textContent = e.message; }
};

$("savePrivate").onclick = () => {
  try {
    store([...mine().filter(s => s.id !== current.id), current]);
    $("msg").textContent = "Saved to your private library.";
    loadPrivate();
  } catch { $("msg").textContent = "This browser would not save the song."; }
};

loadPrivate();
loadPublic();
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


def top_parts(heatmap):
    points = [p for p in heatmap if p["start_time"] >= 10]  # skip the opening
    if not points:
        return []
    average = sum(p["value"] for p in points) / len(points)

    parts = []
    joined = False
    for p in points:
        if p["value"] > average:
            if joined:  # neighbours above average make one longer part
                parts[-1]["end"] = int(p["end_time"])
            else:
                parts.append({"start": int(p["start_time"]), "end": int(p["end_time"])})
            joined = True
        else:
            joined = False
    return parts


def setting(*endings):
    # Also matches prefixed names such as STORAGE_KV_REST_API_URL
    for ending in endings:
        for name, value in os.environ.items():
            if name.endswith(ending):
                return value


def db(*command):
    url = setting("KV_REST_API_URL", "REDIS_REST_URL")
    token = setting("KV_REST_API_TOKEN", "REDIS_REST_TOKEN")
    if not url or not token:
        raise RuntimeError("The public library database is not connected yet.")
    req = Request(url, data=json.dumps(command).encode(),
                  headers={"Authorization": f"Bearer {token}"})
    with urlopen(req, timeout=10) as res:
        return json.load(res)["result"]


@app.route("/public")
def public_list():
    values = db("HVALS", "public")
    return jsonify(songs=[json.loads(v) for v in values])


@app.route("/public/<video_id>", methods=["POST"])
def public_save(video_id):
    # Only songs this server has analysed can be saved, so visitors can't post fake data
    song = db("HGET", "cache", video_id)
    if not song:
        return jsonify(error="Find the peak parts first, then save."), 400
    db("HSET", "public", video_id, song)
    return jsonify(ok=True)


@app.route("/peak")
def peak():
    match = ID_RE.search(request.args.get("url", ""))
    if not match:
        return jsonify(error="Paste a valid YouTube video link."), 400
    video_id = match.group(1)
    try:
        saved = db("HGET", "cache", video_id)
        if saved:
            return jsonify(json.loads(saved))
    except Exception as exc:
        app.logger.warning(exc)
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
    song = {"id": video_id, "title": info.get("title", "Video"), "parts": parts}
    if parts:
        try:
            db("HSET", "cache", video_id, json.dumps(song))
        except Exception as exc:
            app.logger.warning(exc)
    return jsonify(song)


if __name__ == "__main__":
    app.run(debug=True)
