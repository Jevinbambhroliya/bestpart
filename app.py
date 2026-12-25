import hmac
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
<link href="https://fonts.googleapis.com/css2?family=Baloo+Bhai+2:wght@500;800&display=swap" rel="stylesheet">
<style>
  :root { color-scheme: dark; --bg:#1d1038; --card:#2c1a52; --gold:#ffb627; --pink:#ff4f81; --text:#fff6ea; }
  body { font-family: "Baloo Bhai 2", "Trebuchet MS", sans-serif; background: radial-gradient(circle at 50% 0, #4a2170, var(--bg) 34rem) fixed var(--bg); color: var(--text); max-width: 42rem; margin: 0 auto; padding: 4rem 1rem; }
  header { text-align: center; }
  h1 { font-size: 2.6rem; line-height: 1.1; margin: .5rem 0; }
  h2 { color: var(--gold); margin-top: 2rem; }
  .disc { width: 9rem; height: 9rem; margin: auto; border-radius: 50%; background: radial-gradient(circle, var(--bg) 0 5%, var(--gold) 6% 30%, transparent 31%), repeating-radial-gradient(circle, #0d0818 0 3px, #2b2238 4px 5px); box-shadow: 0 0 40px #ff4f8166; animation: spin 6s linear infinite; position: relative; }
  .disc::after { content: "♪"; position: absolute; inset: 0; display: grid; place-items: center; transform: translateY(-1.4rem); color: var(--bg); font-size: 1.6rem; }
  .bars { display: flex; justify-content: center; align-items: end; gap: 4px; height: 2rem; margin: 1rem 0; }
  .bars i { width: 6px; height: 100%; background: linear-gradient(var(--gold), var(--pink)); border-radius: 3px; transform-origin: bottom; animation: beat .9s ease-in-out infinite alternate; }
  .bars i:nth-child(2n) { animation-delay: -.5s; } .bars i:nth-child(3n) { animation-delay: -.2s; }
  @keyframes spin { to { rotate: 1turn; } }
  @keyframes beat { from { transform: scaleY(.2); } }
  @media (prefers-reduced-motion: reduce) { .disc, .bars i { animation: none; } }
  input, select, button { font: inherit; padding: .5rem 1rem; margin: .25rem .25rem .25rem 0; border-radius: 2rem; }
  input, select { background: var(--card); color: var(--text); border: 2px solid #7049a8; }
  #url { width: 100%; box-sizing: border-box; padding: .9rem 1.3rem; }
  button { border: 0; background: var(--pink); color: #23051a; font-weight: 800; cursor: pointer; }
  button:hover { filter: brightness(1.12); }
  :focus-visible { outline: 3px solid var(--gold); }
  #go { width: 100%; background: linear-gradient(90deg, var(--gold), var(--pink)); font-size: 1.15rem; }
  ul { list-style: none; padding: 0; }
  li { display: flex; align-items: center; gap: .3rem; background: var(--card); border-radius: 1rem; padding: .4rem; margin: .5rem 0; }
  li button:first-child { flex: 1; text-align: left; background: none; color: var(--text); }
  li button:last-child { background: none; color: var(--pink); }
  #now { background: var(--card); border-radius: 1.2rem; padding: .8rem; }
  #now iframe { width: 100%; aspect-ratio: 16/9; height: auto; border: 0; border-radius: .8rem; }
  #open { position: absolute; top: .8rem; right: 1rem; background: var(--card); color: var(--text); }
  aside { position: fixed; top: 0; right: 0; bottom: 0; width: 15rem; padding: 1rem; background: var(--card); box-shadow: -10px 0 40px #0008; z-index: 2; }
  aside label { display: block; margin: 1rem 0; }
  li strong, li small { display: block; }
  li strong { font-size: 1.15rem; line-height: 1.3; }
  li small { font-size: .85rem; font-weight: 500; opacity: .6; }
  li button:first-child { display: flex; align-items: center; gap: .8rem; padding: .2rem; min-width: 0; }
  li img { width: 3.5rem; height: 3.5rem; object-fit: cover; border-radius: .5rem; flex: none; }
  li span { min-width: 0; }
  body { padding-bottom: 6rem; }
  #lock { position: fixed; bottom: 1rem; right: 1rem; z-index: 1; box-shadow: 0 4px 16px #0008; }
  #shield { position: fixed; inset: 0; z-index: 10; touch-action: none; user-select: none; }
  #shield[hidden] { display: none; }
  #unlock { position: absolute; bottom: 2rem; left: 50%; translate: -50%; background: var(--gold); touch-action: none; }
  #sky { position: fixed; inset: 0; width: 100%; height: 100%; z-index: -1; pointer-events: none; }
  header { border: 1px solid var(--gold); outline: 1px solid #ffb62766; outline-offset: 6px; border-radius: 12rem 12rem 1.5rem 1.5rem; padding: 2rem 1rem 1rem; background: #1d103899; }
  h1 { font-family: "Cinzel Decorative", serif; background: linear-gradient(90deg, var(--gold), #fff3c4, var(--pink), var(--gold)); background-size: 300%; -webkit-background-clip: text; background-clip: text; color: transparent; animation: shine 8s linear infinite; }
  @keyframes shine { to { background-position: 300%; } }
  .playing .disc { animation-duration: 2s; box-shadow: 0 0 70px var(--pink); }
  .playing .bars i { animation-duration: .4s; }
  li, #now { background: #2c1a52cc; border: 1px solid #ffb62733; transition: transform .2s, border-color .2s; }
  li:hover { transform: translateY(-3px); border-color: var(--gold); }
  @media (prefers-reduced-motion: reduce) { h1 { animation: none; } li { transition: none; } }
  #listen { position: absolute; top: .8rem; left: 1rem; background: var(--gold); }
  .disc, .playing .disc { animation-duration: 8s; }
  .bars i, .playing .bars i { animation-play-state: paused; }
</style>
<link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700&display=swap" rel="stylesheet">
</head>
<body>
  <button id="open">Settings</button>
  <aside id="side" hidden>
    <button id="close">Close</button>
    <label><input type="checkbox" id="auto"> Auto play next</label>
    <label>Order <select id="order"><option value="line">In line</option><option value="shuffle">Shuffle</option></select></label>
  </aside>
  <button id="lock">🔒 Touch lock</button>
  <div id="shield" hidden><button id="unlock">Hold to unlock</button></div>
  <button id="listen">🎤 Move with music</button>
  <canvas id="sky" aria-hidden="true"></canvas>
  <header><div class="disc"></div><div class="bars"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div><h1>Best Part of the Song</h1><p>Paste a song link and hear only the parts people love.</p></header>
  <input id="url" placeholder="Paste a YouTube link">
  <button id="go">Find best part</button>
  <p id="msg" role="status"></p>
  <div id="now" hidden>
    <div id="yt"></div>
    <div id="parts"></div>
    <button id="next">Next</button>
  </div>
  <div id="save" hidden>
    <input id="songname" placeholder="Song name">
    <input id="singer" placeholder="Singer name">
    <select id="album"></select><br>
    <button id="savePublic">Save to public library</button>
    <button id="savePrivate">Save to my private library</button>
  </div>
  <p><label>Album <select id="filter"><option>All</option></select></label>
  <input id="search" placeholder="Search song or singer"></p>
  <h2>Public library</h2>
  <button id="allPublic">Play these songs</button>
  <ul id="publicList"></ul>
  <h2>My private library</h2>
  <button id="allPrivate">Play these songs</button>
  <ul id="privateList"></ul>
  <footer style="text-align:center;font-size:.8rem;opacity:.6;margin-top:2rem">Made by Jevin Bambhroliya</footer>
<script src="https://www.youtube.com/iframe_api"></script>
<script>
const $ = id => document.getElementById(id);
const time = s => Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
const read = (key, other) => {
  try { return JSON.parse(localStorage.getItem(key)) || other; } catch { return other; }
};
const write = (key, value) => localStorage.setItem(key, JSON.stringify(value));
for (const name of ["Gujarati", "English", "South", "Bollywood", "Other"]) {
  $("album").add(new Option(name));
  $("filter").add(new Option(name));
}
let found = null, queue = [], qi = 0, pi = 0, player = null, last = 0, publicSongs = [];

const settings = read("settings", { auto: true, order: "line" });
$("auto").checked = settings.auto;
$("order").value = settings.order;
$("side").onchange = () => write("settings", { auto: $("auto").checked, order: $("order").value });
$("open").onclick = () => $("side").hidden = false;
$("close").onclick = () => $("side").hidden = true;

function songName(song) {
  if (song.name) return song.name;
  const clean = song.title.split(/[|｜]/)[0]
    .replace(/[([{][^)\]}]*[)\]}]/g, "")
    .replace(/^\s*(full\s+)?(lyrical|lyrics|video|audio)\s*(video|song)?\s*:/i, "")
    .replace(/\b(official\s+(music\s+|lyric\s+)?(video|audio|song)|full\s+(video\s+)?song|(full\s+)?video\s+song|lyrical(\s+video)?)\b/gi, "");
  const bits = clean.split(/\s[-–—:]\s/).map(b => b.trim()).filter(Boolean);
  const singer = (song.singer || "").toLowerCase();
  // "Singer - Song" titles: skip the part that is just the singer
  const other = bits.find(b => !singer || !singer.includes(b.toLowerCase()));
  return other || bits[0] || song.title;
}

function play() {
  const song = queue[qi], part = song.parts[pi];
  const video = { videoId: song.id, startSeconds: part.start, endSeconds: part.end };
  $("now").hidden = false;
  $("msg").textContent = `${songName(song)}, ${song.singer || "singer unknown"}: part ${pi + 1} of ${song.parts.length}`;
  $("parts").replaceChildren(...song.parts.map((p, i) =>
    button(`${time(p.start)} to ${time(p.end)}`, () => { pi = i; play(); })));
  if (player) {
    if (player.loadVideoById) player.loadVideoById(video);
    return;
  }
  if (!window.YT || !YT.Player) {
    $("msg").textContent = "The YouTube player is still loading. Press again.";
    return;
  }
  player = new YT.Player("yt", { events: {
    onReady: () => play(),
    onStateChange: e => {
      document.body.classList.toggle("playing", e.data === 1);
      // YouTube can report the end twice, so ignore a repeat
      if (e.data === 0 && $("auto").checked && Date.now() - last > 1500) {
        last = Date.now();
        next();
      }
    }
  } });
}

function next() {
  if (!queue.length) return;
  if (pi + 1 < queue[qi].parts.length) pi++;
  else {
    pi = 0;
    if ($("order").value === "shuffle" && queue.length > 1) {
      let other;
      do { other = Math.floor(Math.random() * queue.length); } while (other === qi);
      qi = other;
    } else qi = (qi + 1) % queue.length;
  }
  play();
}
$("next").onclick = next;

function start(songs, index) {
  queue = songs; qi = index; pi = 0;
  if (queue.length) play();
}

function button(label, action) {
  const b = document.createElement("button");
  b.textContent = label;
  b.onclick = action;
  return b;
}

async function api(path, options) {
  const res = await fetch(path, options);
  const text = await res.text();
  let data;
  try { data = JSON.parse(text); }
  catch { throw new Error(`Server sent a web page, not data (status ${res.status}).`); }
  if (!res.ok) throw new Error(data.error);
  return data;
}

const shown = songs => songs.filter(s =>
  ($("filter").value === "All" || (s.album || "Other") === $("filter").value) &&
  `${songName(s)} ${s.singer || ""}`.toLowerCase().includes($("search").value.toLowerCase()));

function fill(list, songs, remove) {
  const visible = shown(songs);
  $(list).replaceChildren(...visible.map((song, i) => {
    const li = document.createElement("li");
    const row = button("", () => start(visible, i));
    const name = document.createElement("strong");
    const singer = document.createElement("small");
    name.textContent = songName(song);
    singer.textContent = song.singer || "Unknown singer";
    const cover = new Image();
    cover.src = `https://i.ytimg.com/vi/${song.id}/mqdefault.jpg`;
    cover.alt = "";
    cover.loading = "lazy";
    const words = document.createElement("span");
    words.append(name, singer);
    row.append(cover, words);
    li.append(row, button("Delete", () => remove(song)));
    return li;
  }));
  if (!visible.length) $(list).textContent = "No songs here yet.";
}

function render() {
  fill("publicList", publicSongs, async song => {
    const password = prompt("Admin password to delete this public song:");
    if (!password) return;
    try {
      await api("/public/" + song.id, { method: "DELETE", headers: { "X-Password": password } });
      loadPublic();
    } catch (e) { $("msg").textContent = e.message; }
  });
  fill("privateList", read("songs", []), song => {
    write("songs", read("songs", []).filter(s => s.id !== song.id));
    render();
  });
}
$("filter").onchange = $("search").oninput = render;
$("allPublic").onclick = () => start(shown(publicSongs), 0);
$("allPrivate").onclick = () => start(shown(read("songs", [])), 0);

async function loadPublic() {
  try { publicSongs = (await api("/public")).songs; render(); }
  catch (e) { $("publicList").textContent = e.message; }
}

$("go").onclick = async () => {
  $("msg").textContent = "Checking the video…";
  $("save").hidden = true;
  $("go").disabled = true;
  try {
    found = await api("/peak?url=" + encodeURIComponent($("url").value));
    if (!found.parts.length) throw new Error("No clear peak part found in this video.");
    $("singer").value = found.singer || "";
    $("songname").value = songName(found);
    $("save").hidden = false;
    start([found], 0);
  } catch (e) { $("msg").textContent = e.message; }
  $("go").disabled = false;
};

const chosen = () => ({ ...found, name: $("songname").value.trim(), singer: $("singer").value.trim(), album: $("album").value });

$("savePublic").onclick = async () => {
  const song = chosen();
  try {
    await api("/public/" + song.id, { method: "POST",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(song) });
    $("msg").textContent = "Saved to the public library.";
    loadPublic();
  } catch (e) { $("msg").textContent = e.message; }
};

$("savePrivate").onclick = () => {
  const song = chosen();
  try {
    write("songs", [...read("songs", []).filter(s => s.id !== song.id), song]);
    $("msg").textContent = "Saved to your private library.";
    render();
  } catch { $("msg").textContent = "This browser would not save the song."; }
};

let wake = null, hold = null;
async function stayAwake() {
  try { wake = await navigator.wakeLock.request("screen"); }
  catch { $("unlock").textContent = "Hold to unlock (screen may still sleep)"; }
}
$("lock").onclick = () => { $("shield").hidden = false; stayAwake(); };
$("unlock").onpointerdown = () => {
  hold = setTimeout(() => {
    $("shield").hidden = true;
    if (wake) wake.release();
    wake = null;
  }, 1500);
};
$("unlock").onpointerup = $("unlock").onpointerleave = $("unlock").onpointercancel = () => clearTimeout(hold);
$("unlock").oncontextmenu = e => e.preventDefault();
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && !$("shield").hidden) stayAwake();
});

const sky = $("sky"), pen = sky.getContext("2d");
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const notes = Array.from({ length: 22 }, (_, i) => ({ x: Math.random(), y: Math.random(), size: 14 + Math.random() * 18, mark: "♪♫♬♩"[i % 4] }));
let flow = 0, energy = 1;
const dots = Array.from({ length: 140 }, () => ({ x: Math.random() * innerWidth, y: Math.random() * innerHeight }));
let ear = null, mic = null, spectrum, bass = 0, mid = 0, punch = 0, usual = 0, loud = .25;
const level = (from, to) => spectrum.slice(from, to).reduce((t, v) => t + v, 0) / (to - from) / 255;

function hear() {
  if (!ear) { bass = mid = punch = 0; return; }
  ear.getByteFrequencyData(spectrum);
  const low = level(1, 10);                 // bass range
  loud = Math.max(low, loud * .998, .12);   // adjust to the speaker volume
  bass += (low / loud - bass) * .5;
  mid += (level(10, 90) - mid) * .4;
  punch = Math.max(Math.max(0, low - usual) * 5, punch * .85); // sudden hit
  usual += (low - usual) * .08;
}

$("listen").onclick = async () => {
  if (mic) {
    mic.getTracks().forEach(t => t.stop());
    mic = ear = null;
    $("listen").textContent = "🎤 Move with music";
    return;
  }
  try {
    // These filters are off so the song from the speaker isn't removed
    mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
    const audio = new AudioContext();
    audio.resume();
    ear = audio.createAnalyser();
    ear.fftSize = 1024;
    ear.smoothingTimeConstant = .5;
    audio.createMediaStreamSource(mic).connect(ear);
    spectrum = new Uint8Array(ear.frequencyBinCount);
    $("listen").textContent = "🎤 Stop listening";
  } catch {
    $("msg").textContent = "Allow the microphone so the page can move with the music.";
  }
};

function bassRing() {
  const disc = document.querySelector(".disc").getBoundingClientRect();
  const cx = disc.left + disc.width / 2, cy = disc.top + disc.height / 2;
  dots.forEach((d, i) => {
    const angle = i / dots.length * Math.PI * 2;
    const tone = ear ? spectrum[2 + Math.min(i, dots.length - i)] / 255 : 0; // each dot has its own pitch
    const radius = disc.width * .62 + bass * 18 + tone * 45 + punch * 40;
    const tx = cx + Math.cos(angle) * radius, ty = cy + Math.sin(angle) * radius;
    d.x = still ? tx : d.x + (tx - d.x) * .3;
    d.y = still ? ty : d.y + (ty - d.y) * .3;
    pen.globalAlpha = .9;
    pen.fillStyle = i % 2 ? "#ffb627" : "#ff4f81";
    pen.beginPath();
    pen.arc(d.x, d.y, 1.8 + bass * 2 + punch * 2, 0, 7);
    pen.fill();
  });
}

function draw() {
  const w = sky.width = innerWidth, h = sky.height = innerHeight;
  const playing = document.body.classList.contains("playing");
  hear();
  energy = ear ? .2 + bass + punch * 2 : .25; // movement follows the sound
  flow += ear ? mid * .09 + punch * .05 : .002;
  ["#ffb627", "#ff4f81", "#8a5cff", "#3fd0c9"].forEach((color, n) => {
    for (let line = 0; line < 5; line++) {
      pen.beginPath();
      for (let x = 0; x <= w + 12; x += 12) {
        const y = h * (.3 + n * .17) + line * 7 + Math.sin(x * .006 + flow * (n + 1) * .7 + line * .25) * 30 * energy;
        x ? pen.lineTo(x, y) : pen.moveTo(x, y);
      }
      pen.strokeStyle = color;
      pen.globalAlpha = .18;
      pen.stroke();
    }
  });
  pen.fillStyle = "#ffd978";
  pen.globalAlpha = .4;
  for (const note of notes) {
    note.y -= .0006 * energy;
    if (note.y < -.05) note.y = 1.05;
    pen.font = `${note.size}px serif`;
    pen.fillText(note.mark, note.x * w + Math.sin(flow * 2 + note.size) * 18, note.y * h);
  }
  bassRing();
  document.querySelectorAll(".bars i").forEach((bar, i) => {
    bar.style.animation = "none";
    bar.style.transform = `scaleY(${ear ? .15 + spectrum[2 + i * 6] / 300 : .2})`;
  });
  if (!still) requestAnimationFrame(draw);
}
draw();

render();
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


ALBUMS = ["Gujarati", "English", "South", "Bollywood", "Other"]


@app.route("/public/<video_id>", methods=["POST"])
def public_save(video_id):
    cached = db("HGET", "cache", video_id)
    if not cached:
        return jsonify(error="Find the peak parts first, then save."), 400
    sent = request.get_json(silent=True) or {}
    song = json.loads(cached)
    song["name"] = str(sent.get("name", ""))[:100]
    song["singer"] = str(sent.get("singer", ""))[:80]
    song["album"] = sent.get("album") if sent.get("album") in ALBUMS else "Other"
    db("HSET", "public", video_id, json.dumps(song))
    return jsonify(ok=True)


@app.route("/public/<video_id>", methods=["DELETE"])
def public_delete(video_id):
    password = os.environ.get("ADMIN_PASSWORD", "")
    given = request.headers.get("X-Password", "")
    if not password or not hmac.compare_digest(password.encode(), given.encode()):
        return jsonify(error="Wrong password, or ADMIN_PASSWORD is not set in Vercel."), 403
    db("HDEL", "public", video_id)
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
    song = {"id": video_id, "title": info.get("title", "Video"), "parts": parts,
            "name": info.get("track") or "",
            "singer": ", ".join(info.get("artists") or [])
            or (info.get("channel") or "").replace(" - Topic", "")}
    if parts:
        try:
            db("HSET", "cache", video_id, json.dumps(song))
        except Exception as exc:
            app.logger.warning(exc)
    return jsonify(song)


if __name__ == "__main__":
    app.run(debug=True)
