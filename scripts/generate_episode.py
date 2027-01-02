#!/usr/bin/env python3
"""Generate one episode end-to-end: themed music, thumbnail, long video,
upload.txt, and (optionally) a GitHub release.

Usage examples:
  python scripts/generate_episode.py --category sleep --minutes 180 --no-release
  python scripts/generate_episode.py --theme cloud-nap --category sleep
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))


import arrange  # noqa: E402
import abclib  # noqa: E402
import medley  # noqa: E402
import make_video  # noqa: E402
import themes  # noqa: E402
import render_track  # noqa: E402

STATE = ROOT / "state" / "state.json"
LOG = ROOT / "logs" / "episodes.log"
CONTENT = ROOT / "content"
MIDI = ROOT / "midi"
TRACKS = ROOT / "wav" / "episode"

ARRANGEMENTS = ["twinkle", "brahms", "schubert", "flies"]
THEME_ORDER = sorted(themes.THEMES, key=lambda s: themes.THEMES[s]["week"])

CATEGORY = {
    "sleep": dict(minutes=180, thumb="thumb_night.png", label="수면 피아노",
                  emoji="🌙", tone="reference", suffix="아기 수면"),
    "play": dict(minutes=120, thumb="thumb_play.png", label="놀이 피아노",
                 emoji="🧸", tone="soft", suffix="아기 놀이"),
    "healing": dict(minutes=120, thumb="thumb_nap.png", label="힐링 피아노",
                    emoji="🕊", tone="soft", suffix="포근한 힐링"),
}


def _load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"next_index": 0, "last": None}


def _save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=2))


def _dur(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def _timestamps(paths, xfade):
    t = 0.0
    lines = []
    for p in paths:
        m, s = divmod(int(round(t)), 60)
        h, m = divmod(m, 60)
        stamp = f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
        lines.append((stamp, Path(p).stem))
        t += _dur(p) - xfade
    return lines, t


def _write_upload(directory, theme_slug):
    tags = themes.hashtags(theme_slug)
    tagline = ("아기자장가, 수면음악, 자장가, 피아노자장가, 태교음악, "
               "lullaby, baby sleep, sleep music, piano lullaby")
    body = f"""🌙 포근한 피아노, 잠드는 밤. 포근피아노입니다.

아이와 부모의 밤을 위한 잔잔한 피아노를 담았습니다.

📌 원곡은 퍼블릭 도메인 자장가이며, 편곡·연주·녹음은 포근피아노의 창작물입니다.
🎹 Piano: Salamander Grand Piano (Yamaha C5) by Alexander Holm, CC BY 3.0 -- rendered with sfizz.

© 2026 포근피아노 PogunPiano. All rights reserved.
무단 복제·재업로드를 금합니다. / Unauthorized reuse is not permitted.
편안한 밤 되세요. 댓글로 오늘의 밤을 남겨주세요 🌙

{tagline}

{' '.join(tags)}
"""
    (directory / "upload.txt").write_text(body)
    return body


def generate(category="sleep", theme_slug=None, minutes=None, date=None,
             no_release=False, pad=False, reps=0, thumb=None):
    st = _load_state()
    if theme_slug is None:
        theme_slug = THEME_ORDER[st["next_index"] % len(THEME_ORDER)]
    t = themes.theme(theme_slug)
    date = date or dt.date.today().isoformat()
    if category == "auto":
        wd = dt.date.fromisoformat(date).weekday()  # Mon=0
        category = "sleep" if wd == 1 else ("play" if wd == 4 else "sleep")
    cfg = CATEGORY[category]
    minutes = minutes or cfg["minutes"]
    tone_shift = {"sleep": -2, "play": 2, "healing": 0}[category]
    if reps == 0:
        reps = {"sleep": 6, "play": 4, "healing": 4}[category]
    slug = f"{date}_{theme_slug}"
    outdir = CONTENT / slug
    outdir.mkdir(parents=True, exist_ok=True)
    TRACKS.mkdir(parents=True, exist_ok=True)
    idx = st["next_index"]

    # --- music: arrangements only, 4 tunes x 3 variations = 12 tracks ---
    profiles = [
        dict(shift=tone_shift, trans=0, expr=0.7, bass="quarter", rhythm=0.0),
        dict(shift=tone_shift - 3, trans=12, expr=1.0, bass="quarter", rhythm=0.0),
        dict(shift=tone_shift - 1, trans=0, expr=0.85, bass="cradle", rhythm=0.5),
    ]
    tracks = []
    for v, prof in enumerate(profiles):
        for ti, name in enumerate(ARRANGEMENTS):
            shift = prof["shift"] + ((idx + ti) % 2)
            tune = abclib.parse_file(str(ROOT / "tunes" / f"{name}.abc"))
            mid = MIDI / f"ep_{name}_v{v}.mid"
            pad_path = str(mid.with_suffix(".pad.mid")) if pad else None
            midi = arrange.arrange(tune, reps=reps, transpose=prof["trans"],
                                   out_path=str(mid), key_shift=shift,
                                   pad_out=pad_path, bass_style=prof["bass"],
                                   expressiveness=prof["expr"],
                                   rhythm_variation=prof["rhythm"])
            wav = TRACKS / f"{name}_v{v}.wav"
            render_track.render_track(midi, wav, pad_midi=pad_path)
            tracks.append((wav, f"{name} v{v + 1}"))

    playlist = [str(w) for w, _ in tracks]

    # --- diversity selection (keep the most varied 8) ---
    try:
        import select_library
        chosen, (smean, smax) = select_library.select(playlist, min(12, len(playlist)))
        playlist = chosen
        print(f"[select] {len(playlist)} tracks mean={smean:.3f} max={smax:.3f}")
    except Exception as e:  # noqa: BLE001
        print("[episode] selection skipped:", e)

    # --- medley + thumbnail + video ---
    medley_wav = ROOT / "output" / f"medley_{slug}.wav"
    medley.build_medley(playlist, medley_wav, minutes=minutes, xfade=2.5)
    thumb_src = Path(thumb) if thumb else ROOT / "images" / "pogunpiano" / cfg["thumb"]
    thumb = outdir / "thumbnail.png"
    thumb.write_bytes(thumb_src.read_bytes())

    video = ROOT / "output" / f"{slug}_{minutes}min.mp4"
    make_video.make_video(medley_wav, thumb, video, minutes=minutes,
                          second_image=ROOT / "images" / "pogunpiano.png",
                          switch_seconds=300, tone=cfg["tone"])

    # --- copy + write metadata ---
    title = f"{t['title_ko']} {minutes // 60}시간 {cfg['emoji']} {cfg['suffix']} | PogunPiano"
    _write_upload(outdir, theme_slug)
    meta = {"date": date, "theme": theme_slug, "category": category,
            "title": title, "minutes": minutes, "video": video.name,
            "tracks": [Path(p).name for p in playlist],
            "audience": "not_made_for_kids"}
    (outdir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))

    # --- release ---
    if not no_release:
        tag = f"v{date}-{theme_slug}"
        subprocess.run(["gh", "release", "create", tag, str(video),
                        str(outdir / "upload.txt"), "--repo",
                        "dawunkim93-eng/baby-sleep-music",
                        "--title", title, "--notes", f"{category} · {theme_slug}"],
                       check=True)

    # --- state + log ---
    st["next_index"] = (idx + 1) % len(THEME_ORDER)
    st["last"] = {"date": date, "theme": theme_slug, "category": category}
    _save_state(st)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{dt.datetime.now().isoformat()} {slug} {category} {minutes}min\n")

    medley_wav.unlink(missing_ok=True)
    print(f"[episode] done: {video}")


def main():
    ap = argparse.ArgumentParser(description="Generate a PogunPiano episode")
    ap.add_argument("--category", choices=list(CATEGORY) + ["auto"], default="auto")
    ap.add_argument("--theme", default=None)
    ap.add_argument("--minutes", type=int, default=None)
    ap.add_argument("--date", default=None)
    ap.add_argument("--no-release", action="store_true")
    ap.add_argument("--pad", action="store_true", help="add low warm-pad layer")
    ap.add_argument("--reps", type=int, default=0, help="0 = auto by category")
    ap.add_argument("--thumb", default=None, help="override thumbnail image path")
    args = ap.parse_args()
    generate(args.category, args.theme, args.minutes, args.date,
             args.no_release, args.pad, args.reps, args.thumb)


if __name__ == "__main__":
    main()
