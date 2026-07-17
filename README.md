# Uncommon Knowledge — the complete audio back-catalogue in one subscription

The official Podbean feed
(`feed.podbean.com/uncommonknowledgehoover/feed.xml`) only carries the ~100
newest episodes. A podcast subscription is just one feed URL, and there's no
"add these older episodes to my subscription" button — so the way to get
"official feed + full backfill, one subscription" is a single **complete** feed:

- **newest ~100 episodes = the official Podbean feed, verbatim** — real GUIDs,
  full show notes, chapters, enclosure byte-lengths, episode numbers;
- **everything older = harvested from Podbean's own archive pages** (the same
  MP3s Podbean serves, just not exposed in the truncated RSS);
- merged and de-duplicated by episode, newest-first.

You subscribe to the one file and see **all 323 episodes with audio
(Aug 2011 → present)** — no duplicates.

## Why 323 and not 463?

Podbean numbers each episode by its place in the *whole* series history, and the
newest is **#463** — which is where the "463 episodes" figure comes from. But
Podbean (the audio host) only goes back to **August 2011**. The earlier episodes
(**#1–~140, 1997 → mid-2011**) were the TV era and early web era: they survive
only as **video** on hoover.org / YouTube and were **never published as audio
files**, so they can't exist in an audio podcast feed. Every episode that has an
MP3 is in this feed.

| File | What it is |
|------|------------|
| **`uncommon-knowledge-complete.xml`** | **The feed.** All 323 audio episodes, newest-first. |
| `gen_uk_feed.py` | Generator — pure Python 3 stdlib, no `pip install`. |
| `update.sh` | Regenerate and push when something changed (run weekly). |

## Use it in a podcast app (AntennaPod, Overcast, Pocket Casts, …)

Apps subscribe by **URL**, not by local file, so the feed has to be reachable
over https. This repo serves it at a raw GitHub URL:

```
https://raw.githubusercontent.com/gbr476/uncommon-knowledge-feed/main/uncommon-knowledge-complete.xml
```

1. Your app → **Add Podcast → Add by RSS URL** → paste that URL.
2. It shows all 323 episodes. If you already subscribed to the official
   Uncommon Knowledge feed, **unsubscribe from it** so you're left with this one.
3. To pull old episodes down, open one and download, or set your app's episode
   cache to *Unlimited* (by default most apps only auto-download the newest).

The MP3s stream directly from Podbean; this feed only supplies the episode list
and links.

## Keeping it current

A generated file is a **snapshot** — it doesn't grow on its own. Re-run the
generator to pick up new episodes and re-serve the file:

```
python3 gen_uk_feed.py uncommon-knowledge-complete.xml
```

`./update.sh` does that and pushes only if the XML actually changed — drop it in
a weekly cron / systemd-timer to stay in step with the official feed.

## Notes

- Older (backfilled) items use `length="0"` on the enclosure — Podbean's archive
  pages don't expose the byte size, and every podcast app fetches the real size
  on download, so this is cosmetic. The newest ~100 items keep their real
  byte-lengths from the official feed.
- Durations for the backfilled items come from Podbean's own per-episode data.
- This is a personal archival mirror of a public podcast's own metadata and
  Podbean-hosted audio; no audio is copied or re-hosted here.
