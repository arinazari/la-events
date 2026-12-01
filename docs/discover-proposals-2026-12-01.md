# Discover proposals — 2026-12-01 (nothing below applied to sources.yaml; awaiting approval)

Auto-applied (allowed): Eventbrite `--scan-catalog` added 5 organizers — Hump Events, Soundwave,
Midnight Projects, Techno Racer, Rawrie digital.
Fix shipped with it: `--scan-catalog` was crashing (`'str' object has no attribute 'get'`) because
65 catalog link entries are bare URL strings, not `{url: …}` dicts (mostly 19hz-merged rows, first
seen 7/10 → 11/28). The scanner now tolerates both. The strings themselves are still in the
catalog — whichever merge path writes them is a separate, unfixed question.

Rotation this week: hi-fi / listening bars, venues opened in 2026, markets / daytime, beer & food,
catalog gap-mine. Scouts had WebFetch/WebSearch only; rows marked "curl-verified" were re-fetched
from the session.

**Headline:** a thin pass. Two small adds, and one find that is a policy decision rather than a
source: **ma.to**.

## Decision needed — ma.to (structured path into the IG-only gap, with two catches)

ma.to is an LA small-venue aggregator. Curl-verified today:
- `https://ma.to/venue/<slug>` returns 200 with an `ItemList` JSON-LD of event URLs; each
  `https://ma.to/event/<slug>` carries clean `schema.org/Event` JSON-LD (name, description,
  `startDate` with offset, venue `Place`). `fetch_jsonld.py` would nearly work as-is.
- It has pages for venues we treat as manual / no-feed:
  `generalleesla` (1 event: Last Sade Night 12/3), `akbarsilverlake` (8: Beginners 35mm 12/1,
  30th-anniversary NYE…), `insheepsclothinghifi` (4: Larry Heard listening session 12/8),
  `uncleolliespenthouse` (12, through 1/24). `thesemitropic` exists but lists 0.
  No page under the slugs tried for 1642, Gold Line, Bar Franca, Harvard & Stone, Palomino.

Catches — why this is not proposed as an ADD:
1. **Its data is derived from Instagram.** Event images sit under an `instagram/post-image/` path.
   We would not be touching IG, but we would be consuming someone else's IG scrape. Whether that
   is inside the "never scrape Instagram" rule is your call.
2. **robots.txt carries `Content-Signal: search=yes, ai-input=no, ai-train=no`.** Crawling is
   allowed (`Allow: /`), but the site asks not to be used as AI input, which is what a digest run
   does with it. I stopped probing there and wired nothing.

If you want it anyway, the shape is a curated `venues:` slug list (the DICE design), p2.

## Proposed additions

| # | Source | Category | Method | Sample (verified) | Rec |
|---|---|---|---|---|---|
| 1 | 500 Days of Natalie | editorial (markets / pop-ups / block parties) | rss `https://500daysofnatalie.substack.com/feed` | Curl 200; issues 10/29, 11/6, 11/13, 11/20, 11/25, full text. 11/25 issue: We Met on York market 11/28 (Highland Park), Weinersgiving 11/29 (Arts District Brewing). Day-grouped; venues inconsistent; links are IG posts (not followed) | **Add** (p2) as signal + one-off market gap-filler |
| 2 | LA Brewers Guild calendar | beer_food | ics `https://www.labrewersguild.org/events/list/?ical=1` | Curl 200, 30 VEVENTs 12/1 → 2/2/2027, proper `America/Los_Angeles` TZID. 23 of 30 are weekly trivia / cornhole. Real rows: Lil' Holiday Market 12/12 (Ambitious Ales, Long Beach), free comedy 12/2 (Common Space) | Optional (p3). First working beer feed, but needs a title filter and the 30-event cap means date-stepping. Low yield |
| 3 | Uncle Ollie's Penthouse (DTLA, 414 Boyd St) | electronic / DJ bar | only calendar found is its ma.to page | Holiday House Party 12/2, Sugar & Spice 12/11 (goth/darkwave/electro-pop DJs, $5), Sunday residencies 1/3–1/24. Not house-forward | Hold — depends on the ma.to decision; taste fit is mixed |
| 4 | BLK Events LA (carried from 11/10) | editorial | rss `https://blackeventsla.substack.com/feed` | Valid, latest roundup 11/24–11/29. Partial taste fit | Optional (p3), unchanged |

Paste-ready YAML for #1:

```yaml
  - name: 500 Days of Natalie (weekly LA events)
    category: editorial
    method: rss
    url: https://500daysofnatalie.substack.com/feed
    priority: 2
    status: candidate
    notes: >
      Substack, full text, weekly (Wed–Fri). Day-grouped markets / block parties / pop-ups.
      Signal + gap-filler for one-off markets (write back as source: editorial). Venues are
      inconsistent and item links are Instagram posts — never fetch those. Verified 2026-12-01.
```

## Status changes on known entries

- **Bar Franca**: reopened as a hi-fi room (funk / disco / house / Balearic, Thu–Sun, with Sunday
  Sessions and Midnight Lovers takeovers) per the scout's search — core taste. Its own calendar is
  still stale (newest 12/2024), so `manual` stands. Midnight Projects, harvested today, may be the
  same crew as Midnight Lovers — not confirmed.
- **DTLA Proud holiday night market (12/6)**: dtlaproud.com now redirects to a domain-for-sale
  page. Treat the 11/24 one-off note as unconfirmed.
- **Shotgun**: still HTTP 429 from this environment (re-tested today). Gap unchanged.
- **Rose Bowl Flea**: 12/13 confirmed, matches `recurring.yaml`.

## Checked, nothing to add

Gap-mine: every upcoming venue with 5+ catalog rows is already carried by TM / RA / 19hz /
Goldenvoice / Eventbrite / Posh. No unregistered recurring venue.
Rejected: Pinky's (closed), Detour (RA only), Mayan (TM), L.A. TACO RSS and LA Magazine (no dated
events), GAYOT, thecraftmap (404), Brewbound Live (trade).
No calendar found: Palomino (Highland Park), ANIMAL LA (Arts District) — likely IG-only, handles
unconfirmed, so no manual row drafted.
Unverified (blocked from here): LA Weekly feed (403), Vintage Land (503), A Current Affair and
Long Beach Antique Market (hosts not reachable from this environment's network policy).
No food pop-up calendar exists that we could find; that lane stays editorial-only.

## Backlog

Still unapplied: the 11/03, 11/10, 11/17 batches, and `source-candidates.md` (11/24 and earlier —
including the verified DICE slugs for Los Globos / El Cid / High Tide / Kiss Kiss Bang Bang, The LA
Raver upgrade, and the Blue Note `venueId` fetcher gap, 109 events missing). `last_discovery` is
still 2026-10-06; set it to 2026-12-01 on approval.
