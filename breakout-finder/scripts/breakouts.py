#!/usr/bin/env python3
"""
breakout-finder: find YouTube videos that beat their own channel's normal views.

Free. No API key, no account, no paid plan. Uses public YouTube data via yt-dlp.

A "breakout" = a video's views divided by the MEDIAN views of the same
channel's recent uploads. 5x means five times what that channel usually gets.
Comparing a video to its own channel is what makes the signal fair: 100K views
is a flop for a 10M-subscriber channel and a monster hit for a 5K one.

Usage:
  python breakouts.py @somechannel                      # one channel
  python breakouts.py @chan1 https://youtube.com/@chan2 # several channels
  python breakouts.py --topic "claude code tutorial"    # whole topic, many channels
  python breakouts.py @somechannel --shorts             # Shorts instead of long videos
Options: --recent N (uploads per channel, default 50), --min 2.0 (ratio to call a
breakout), --top 15, --out DIR (default ./breakout-report)
"""
import argparse, csv, json, os, re, statistics, subprocess, sys, time
from datetime import datetime

# ---------- yt-dlp access (installed automatically if missing) ----------

def ensure_ytdlp():
    try:
        import yt_dlp  # noqa: F401
        return
    except ImportError:
        pass
    print("Installing yt-dlp (free, one time)...", file=sys.stderr)
    cmd = [sys.executable, "-m", "pip", "install", "--user", "--quiet", "yt-dlp"]
    if subprocess.run(cmd).returncode != 0:
        # Some Linux Pythons need this flag; harmless to try second.
        subprocess.run(cmd + ["--break-system-packages"], check=True)


def ytdlp_json(url, flat=True, limit=None):
    """Return a list of entry dicts from yt-dlp. Never raises: returns [] on failure."""
    args = [sys.executable, "-m", "yt_dlp", "-J", "--no-warnings", "--ignore-errors"]
    if flat:
        args.append("--flat-playlist")
    if limit:
        args += ["--playlist-end", str(limit)]
    args.append(url)
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=300,
                           encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        print(f"  timed out: {url}", file=sys.stderr)
        return []
    if r.returncode != 0 and not r.stdout.strip():
        msg = (r.stderr or "").strip().splitlines()[-1:] or ["unknown error"]
        print(f"  could not read {url}: {msg[0]}", file=sys.stderr)
        return []
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        # yt-dlp prints "null" when YouTube refuses or blocks the request
        print(f"  could not read {url}: YouTube returned no data (blocked network or bot check?)", file=sys.stderr)
        return []
    return data.get("entries") or ([data] if data.get("id") else [])


# Tests swap this out to run without the network.
FETCH = ytdlp_json

# ---------- helpers ----------

def channel_url(target, shorts=False):
    t = target.strip().rstrip("/")
    if re.match(r"^@[\w.\-]+$", t):
        base = f"https://www.youtube.com/{t}"
    elif t.startswith("http"):
        base = re.sub(r"/(videos|shorts|streams|featured|about)$", "", t)
    else:  # bare name -> treat as handle
        base = f"https://www.youtube.com/@{t.lstrip('@')}"
    return base + ("/shorts" if shorts else "/videos")


def fmt_views(n):
    if n is None:
        return "?"
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{n/div:.1f}{suf}".replace(".0", "")
    return str(int(n))


def fmt_len(sec):
    if not sec:
        return ""
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def clean(entries):
    out = []
    for e in entries:
        v = e.get("view_count")
        if v is None or not e.get("id"):
            continue
        out.append({
            "id": e["id"],
            "title": (e.get("title") or "").strip(),
            "views": int(v),
            "duration": e.get("duration"),
            "upload_date": e.get("upload_date"),
            "channel": e.get("channel") or e.get("uploader") or "",
            "channel_url": e.get("channel_url") or e.get("uploader_url") or "",
        })
    return out


def score_channel(videos, skip_newest=2):
    """Median of the channel's recent uploads. The newest few are skipped from the
    median (they haven't finished collecting views) but are still scored."""
    pool = [v["views"] for v in videos[skip_newest:]] or [v["views"] for v in videos]
    med = statistics.median(pool) if pool else 0
    for v in videos:
        v["median"] = med
        v["ratio"] = (v["views"] / med) if med else 0.0
    return med


def add_dates(rows, max_lookups=15):
    """Flat listings usually lack upload dates; look up the top rows individually."""
    for r in rows[:max_lookups]:
        if r.get("upload_date"):
            continue
        full = FETCH(f"https://www.youtube.com/watch?v={r['id']}", flat=False)
        if full:
            r["upload_date"] = full[0].get("upload_date")
            r["views"] = full[0].get("view_count") or r["views"]
            if r.get("median"):
                r["ratio"] = r["views"] / r["median"]
        time.sleep(0.5)  # polite pace


def age_days(d):
    try:
        return (datetime.now() - datetime.strptime(d, "%Y%m%d")).days
    except (TypeError, ValueError):
        return None

# ---------- modes ----------

def run_channels(targets, recent, shorts):
    rows, summary = [], []
    for t in targets:
        url = channel_url(t, shorts)
        print(f"Reading {url} ...", file=sys.stderr)
        vids = clean(FETCH(url, flat=True, limit=recent))
        if len(vids) < 5:
            print(f"  only {len(vids)} videos with view counts; skipped", file=sys.stderr)
            continue
        name = vids[0]["channel"] or t
        for v in vids:
            v["channel"] = v["channel"] or name
        med = score_channel(vids)
        summary.append({"channel": name, "videos": len(vids), "median": med,
                        "best": max(v["ratio"] for v in vids)})
        rows += vids
    return rows, summary


def run_topic(query, recent, shorts, max_channels=12):
    print(f"Searching YouTube for: {query}", file=sys.stderr)
    hits = clean(FETCH(f"ytsearch40:{query}", flat=True))
    if shorts:
        hits = [h for h in hits if (h["duration"] or 0) <= 180]
    else:
        hits = [h for h in hits if (h["duration"] or 0) > 180 or h["duration"] is None]
    by_channel = {}
    for h in hits:
        key = h["channel_url"] or h["channel"]
        if key and key not in by_channel:
            by_channel[key] = h
    rows, summary = [], []
    for key, hit in list(by_channel.items())[:max_channels]:
        target = hit["channel_url"] or hit["channel"]
        r, s = run_channels([target], recent, shorts)
        if not s:
            continue
        summary += s
        # keep the search hit (scored) plus that channel's own breakouts
        ids = {hit["id"]}
        rows += [v for v in r if v["id"] in ids or v["ratio"] >= 2]
    return rows, summary

# ---------- report ----------

def write_report(rows, summary, args):
    os.makedirs(args.out, exist_ok=True)
    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: r["ratio"], reverse=True):
        if r["id"] not in seen:
            seen.add(r["id"]); uniq.append(r)
    breakouts = [r for r in uniq if r["ratio"] >= args.min]
    top = breakouts[: args.top]
    add_dates(top)
    top.sort(key=lambda r: r["ratio"], reverse=True)

    with open(os.path.join(args.out, "breakouts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ratio", "views", "channel_median", "channel", "title", "length",
                    "upload_date", "url"])
        for r in breakouts:
            w.writerow([f"{r['ratio']:.1f}", r["views"], int(r["median"]), r["channel"],
                        r["title"], fmt_len(r["duration"]), r.get("upload_date") or "",
                        f"https://www.youtube.com/watch?v={r['id']}"])

    what = f'topic "{args.topic}"' if args.topic else ", ".join(args.targets)
    kind = "Shorts" if args.shorts else "long videos"
    L = [f"# Breakout report: {what} ({kind})",
         f"_Generated {datetime.now():%Y-%m-%d %H:%M}. Ratio = views / that channel's median "
         f"over its last {args.recent} uploads (newest 2 left out of the median)._", "",
         "## Channels read", "| Channel | Videos read | Median views | Best ratio |",
         "|---|---|---|---|"]
    for s in sorted(summary, key=lambda s: s["median"], reverse=True):
        L.append(f"| {s['channel']} | {s['videos']} | {fmt_views(s['median'])} | {s['best']:.1f}x |")
    L += ["", f"## Top breakouts (ratio {args.min}x or more)"]
    if not top:
        L.append("None found at this threshold. Try --min 1.5 or more channels.")
    else:
        L += ["| # | Ratio | Views | Channel | Title | Length | Age |", "|---|---|---|---|---|---|---|"]
        for i, r in enumerate(top, 1):
            age = age_days(r.get("upload_date"))
            age_s = f"{age} d" if age is not None else ""
            title = r["title"].replace("|", "/")
            L.append(f"| {i} | **{r['ratio']:.1f}x** | {fmt_views(r['views'])} | {r['channel']} | "
                     f"[{title}](https://www.youtube.com/watch?v={r['id']}) | "
                     f"{fmt_len(r['duration'])} | {age_s} |")
    young = [r for r in top if (age_days(r.get("upload_date")) or 999) < 7]
    if young:
        L += ["", f"Note: {len(young)} of these are under a week old; their ratio can still move."]
    L += ["", "Full list: breakouts.csv"]
    path = os.path.join(args.out, "report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return path, len(breakouts)


def main(argv=None):
    p = argparse.ArgumentParser(description="Find YouTube breakout videos for free.")
    p.add_argument("targets", nargs="*", help="channel handles (@name) or channel URLs")
    p.add_argument("--topic", help="search a topic instead of naming channels")
    p.add_argument("--shorts", action="store_true", help="score Shorts instead of long videos")
    p.add_argument("--recent", type=int, default=50, help="uploads per channel to read")
    p.add_argument("--min", type=float, default=2.0, help="ratio that counts as a breakout")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--out", default="breakout-report")
    args = p.parse_args(argv)
    if not args.targets and not args.topic:
        p.error("give at least one channel or --topic")
    if FETCH is ytdlp_json:
        ensure_ytdlp()
    if args.topic:
        rows, summary = run_topic(args.topic, args.recent, args.shorts)
    else:
        rows, summary = run_channels(args.targets, args.recent, args.shorts)
    if not summary:
        print("No channel could be read. Check the handle, or your internet connection.",
              file=sys.stderr)
        return 1
    path, n = write_report(rows, summary, args)
    print(f"Done: {n} breakouts. Report: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
