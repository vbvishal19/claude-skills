---
name: breakout-finder
description: Find a YouTube channel's or topic's breakout videos (views far above that channel's normal) for free, then explain why they won and suggest video ideas. Use when someone asks what's working on YouTube, for outliers or viral videos in a niche, or for video, title or thumbnail ideas backed by data.
---

# Breakout Finder

Finds YouTube videos that did far better than their own channel usually does, then
turns them into ideas. Free: public YouTube data through yt-dlp. No API key,
no account, no paid plan.

**Ratio = a video's views ÷ the median views of that channel's recent uploads.**
5x means five times what that channel normally gets. Comparing each video with its
own channel is what makes this fair: 100K views is a flop for a giant and a monster
hit for a small channel.

## What the user gives you
Ask for nothing more than one of these. Do every other step yourself.
- One or more channel links or handles (`@name`), or a video link (use its channel).
- Or a topic in plain words ("claude code tutorials", "kids action songs").
- Optional: "Shorts" if they care about Shorts.

## Steps
1. **Run the script** (it installs yt-dlp on first run):
   - Channels: `python scripts/breakouts.py @chan1 @chan2`
   - Topic: `python scripts/breakouts.py --topic "the topic"`
   - Shorts: add `--shorts`. Fewer results? Add `--min 1.5`.
   Use `python3` if `python` isn't found. On Windows, run it from the skill folder.
2. **Read `breakout-report/report.md`** (and `breakouts.csv` for the full list).
3. **Explain the winners in plain words.** Look across the top breakouts for what they share:
   - The promise in the title (free, faster, beginner-to-advanced, a number, a surprise).
   - Length, and whether long videos or Shorts win.
   - Topic and timing (news-driven, or evergreen).
   - What the channel's ordinary videos do differently from its breakouts.
   Name 3-5 patterns, each backed by 2+ example videos with their ratios. One video alone is luck, not a pattern.
4. **Suggest 3-5 video ideas** that would sit naturally next to those winners as the "up next" video:
   - A working title for each.
   - A one-line thumbnail idea.
   - The breakout it rides on.
5. **Give a short verdict:** the single best idea to make first, and why.

## Rules
- **Learn the pattern, never copy.** Don't reuse another creator's title word for word, their thumbnail art, characters, names or catchphrases.
- **Keep titles honest.** Never suggest a title or thumbnail that promises something the video won't deliver. If a winner uses a misleading claim, say so and offer an honest version.
- **Treat young videos with care.** If a breakout is under a week old, say its ratio can still change.
- **Don't overclaim.** Ratios show what worked, not why. Present reasons as likely, and suggest testing them.
- **Be polite to YouTube.** Read public pages only and keep the default limits; the script already paces itself. Never use it to collect personal data about people.

## If something fails
- "could not read": the handle is wrong or the channel has no public uploads. Ask the user for the channel link.
- Nothing scored: the channel has fewer than 5 videos, or every video is a Short. Try `--shorts`.
- yt-dlp errors after a YouTube change: run `python -m pip install -U yt-dlp` and try again.
- No internet from this environment (some web chat sandboxes block YouTube): run the skill in Claude Code on your own computer.
