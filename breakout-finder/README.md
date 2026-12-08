# Breakout Finder: free YouTube outlier finder for Claude

Paste a channel or type a topic. Claude finds the videos that did 2x, 5x, 20x
better than that channel normally does, explains why they won, and gives you
video ideas that ride on them.

- **Free:** public YouTube data via [yt-dlp](https://github.com/yt-dlp/yt-dlp). No API key, no sign-up, no paid tool.
- **Fair:** every video is compared with its own channel's median, so small channels' hits show up next to big ones.
- **Ideas:** Claude reads the report and suggests titles and thumbnails that sit next to proven winners, with honest packaging only.

## Install (Claude Code)
1. Copy the `breakout-finder` folder into `~/.claude/skills/` (or your project's `.claude/skills/`).
2. Ask Claude: *"Find breakout videos for @somechannel"* or *"What's breaking out in claude code tutorials?"*

Needs Python 3.9+ and internet access to YouTube. yt-dlp installs itself on first run.

## Run it by hand
```
python scripts/breakouts.py @channel1 @channel2
python scripts/breakouts.py --topic "kids action songs"
python scripts/breakouts.py @channel --shorts --min 1.5
```
Output: `breakout-report/report.md` and `breakouts.csv`.

## How the ratio works
ratio = video views ÷ median views of the channel's last 50 uploads. The newest
2 uploads are left out of the median, because they're still collecting views.

## Limits
- Reads one channel at a time (a topic search reads up to 12 channels), so it is slower than paid tools that search all of YouTube at once.
- Views only. It can't see click-through rate, watch time or thumbnail tests.
- Use it on public data only, and respect YouTube's terms.

MIT licence. By Vishal S Bhandare.
