#!/usr/bin/env python3
"""
Uncommon Knowledge — complete audio feed generator.

The public Podbean RSS feed (feed.podbean.com/uncommonknowledgehoover/feed.xml)
only carries the ~100 newest episodes. Podbean's own website, however, publishes
the full audio back-catalogue (episodes from Aug 2011 onward) across paginated
archive pages, each of which embeds a schema.org JSON-LD block per episode
(title, date, description, direct MP3 URL) plus a __INITIAL_STATE__ blob with the
duration.

This script:
  1. downloads the live RSS feed and keeps its ~100 newest <item> blocks verbatim
     (real Podbean GUIDs, show notes, enclosure byte-lengths, episode numbers);
  2. walks every /page/N archive page and harvests the older episodes;
  3. merges the two (live feed wins on overlap) into one reverse-chronological
     RSS 2.0 file containing every episode that has audio.

Episodes before Aug 2011 (#1â€“~140) are video-only on hoover.org / YouTube and
have no audio files, so they cannot appear in an audio podcast feed.

Pure Python 3 standard library â€” no `pip install`.

    python3 gen_uk_feed.py uncommon-knowledge-complete.xml
"""
import sys, re, json, html, time, urllib.request
from xml.sax.saxutils import escape as xesc

FEED_URL = "https://feed.podbean.com/uncommonknowledgehoover/feed.xml"
SITE     = "https://uncommonknowledgehoover.podbean.com"
UA       = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
CHANNEL_IMG = ("https://pbcdn1.podbean.com/imglogo/image-logo/2824837/"
               "UK-Logo-2017-1400x1400px-podbean.jpg")
WD = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
MO = ['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']


def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:                     # noqa
            last = e; time.sleep(1.5 * (i + 1))
    raise last


def slug_of(url):
    return url.rstrip('/').split('/')[-1] if url else None


def rfc822(datestr):
    import datetime
    y, m, d = map(int, datestr.split('-'))
    wd = WD[datetime.date(y, m, d).weekday()]
    off = '-0700' if 4 <= m <= 10 else '-0800'     # rough Pacific; noon => no rollover
    return f"{wd}, {d:02d} {MO[m]} {y} 12:00:00 {off}"


def hms(sec):
    if not sec:
        return None
    sec = int(sec); h, r = divmod(sec, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def clean(t):
    return html.unescape(t or '').strip()


def cdata(t):
    return "<![CDATA[" + (t or '').replace(']]>', ']]]]><![CDATA[>') + "]]>"


def parse_live_feed(xml):
    """Return (header, footer, [item_xml...], {slug: item_xml})."""
    first = xml.find('<item>')
    last = xml.rfind('</item>') + len('</item>')
    header, footer = xml[:first], xml[last:]
    items = re.findall(r'<item>.*?</item>', xml, re.S)
    by_slug = {}
    for it in items:
        m = re.search(r'<link>\s*([^<]+?)\s*</link>', it)
        if m:
            by_slug[slug_of(m.group(1).strip())] = it
    return header, footer, items, by_slug


def harvest_archive():
    """Walk every /page/N; return {slug: {...}} for all archive episodes."""
    eps = {}
    page1 = get(f"{SITE}/page/1/")
    m = re.search(r'listTotalPage\\?"?:\s*(\d+)', page1)
    total = int(m.group(1)) if m else 40
    for n in range(1, total + 1):
        htmlp = page1 if n == 1 else get(f"{SITE}/page/{n}/")
        # JSON-LD: PodcastSeries + PodcastEpisode array
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', htmlp, re.S)
        if not ld:
            continue
        for obj in json.loads(ld.group(1)):
            if obj.get('@type') != 'PodcastEpisode':
                continue
            url = obj.get('url', '')
            sl = slug_of(url)
            if not sl or sl in eps:
                continue
            eps[sl] = {
                'slug': sl,
                'link': (SITE + url) if url.startswith('/') else url,
                'title': obj.get('name', '').strip(),
                'date': obj.get('datePublished', ''),
                'desc': obj.get('description', '').strip(),
                'mp3': obj.get('associatedMedia', {}).get('contentUrl', ''),
                'duration': None,
            }
        # durations from __INITIAL_STATE__ (a JSON string)
        i = htmlp.find('window.__INITIAL_STATE__=')
        if i != -1:
            j = htmlp.index('"', i)
            inner, _ = json.JSONDecoder().raw_decode(htmlp, j)
            state = json.loads(inner)
            stack = [state]
            while stack:
                o = stack.pop()
                if isinstance(o, dict):
                    if 'permalink' in o and isinstance(o.get('duration'), (int, float)):
                        sl = slug_of(o['permalink'])
                        if sl in eps and o['duration'] > 0:
                            eps[sl]['duration'] = int(o['duration'])
                    stack.extend(o.values())
                elif isinstance(o, list):
                    stack.extend(o)
    return eps


def synth_item(e):
    title = clean(e['title'])
    desc = clean(e['desc'])
    link = e['link']
    dur = hms(e.get('duration'))
    inner = '<p>' + desc.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;') + '</p>'
    parts = [
        "    <item>\n",
        f"        <title>{xesc(title)}</title>\n",
        f"        <itunes:title>{xesc(title)}</itunes:title>\n",
        f"        <link>{xesc(link)}</link>\n",
        f"        <pubDate>{rfc822(e['date'])}</pubDate>\n",
        f'        <guid isPermaLink="false">{xesc(link)}</guid>\n',
        f"        <description>{cdata(inner)}</description>\n",
        f"        <content:encoded>{cdata(inner)}</content:encoded>\n",
        f'        <enclosure url="{xesc(e["mp3"])}" length="0" type="audio/mpeg"/>\n',
        f"        <itunes:summary>{xesc(desc)}</itunes:summary>\n",
        "        <itunes:author>Hoover Institution</itunes:author>\n",
        "        <itunes:explicit>false</itunes:explicit>\n",
        "        <itunes:block>No</itunes:block>\n",
        (f"        <itunes:duration>{dur}</itunes:duration>\n" if dur else ""),
        f'        <itunes:image href="{CHANNEL_IMG}"/>\n',
        "        <itunes:episodeType>full</itunes:episodeType>\n",
        "    </item>\n",
    ]
    return "".join(parts)


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "uncommon-knowledge-complete.xml"
    sys.stderr.write("fetching live feed...\n")
    header, footer, live_items, live_by_slug = parse_live_feed(get(FEED_URL))
    sys.stderr.write(f"  {len(live_items)} live items\n")
    sys.stderr.write("harvesting archive pages...\n")
    eps = harvest_archive()
    sys.stderr.write(f"  {len(eps)} archive episodes\n")

    synth = [e for e in sorted(eps.values(), key=lambda e: e['date'], reverse=True)
             if e['slug'] not in live_by_slug and e['date'] and e['mp3']]

    out = [header.rstrip('\n'), "\n\n"]
    for it in live_items:                          # newest, verbatim
        out.append(it if it.endswith('\n') else it + "\n")
    for e in synth:                                # older, synthesized
        out.append(synth_item(e))
    out.append("\n" + footer.lstrip())
    feed = "".join(out)

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(feed)
    total = feed.count('<item>')
    sys.stderr.write(f"wrote {out_path}: {total} episodes "
                     f"({len(live_items)} live + {len(synth)} archived)\n")


if __name__ == "__main__":
    main()
