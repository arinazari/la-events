# Discover proposals — 2026-12-22 (nothing below applied to sources.yaml; awaiting approval)

Auto-applied (allowed): Eventbrite `--scan-catalog` added 2 organizers — SiLA, MAX.
(4 EB links had no organizer in JSON-LD.)

Focus this week: platforms rather than more venue sweeps, because the last three electronic-lane
sweeps came back empty. All figures below were measured from the session today.

**Headline:** DICE's city-wide browse page is readable after all, and it lists events our
hand-picked DICE venue list misses. It needs a small fetcher change, so it needs a go-ahead.

## Decide these first (the whole backlog, shortest useful list)

Seven batches are now waiting (10/06 → 12/22). If you only answer one thing, answer this list.

| # | Decision | Why | Re-tested today |
|---|---|---|---|
| A | Add DICE slug `el-cid-ven7` | Silver Lake; biggest one-line win | 30 events, 25 with no title match in the catalog |
| B | Add DICE slugs `los-globos-a6w7`, `high-tide-6nk3` | One line each | 3 of 3 and 3 of 4 with no title match |
| C | Add Hollywood Forever ICS (YAML in the 12/08 doc) | Clean feed, indie/folk bookings | 13 events, 12 with no title match (3 of those are Candlelight filler) |
| D | Add The Frida Cinema, filmbot (YAML in the 12/15 doc) | Rep cinema lane; it is in Santa Ana, so yes/no on OC | 200 showtimes in 30 days, 195 with no title match |
| E | Blue Note LA fix: query TM by `venueId` | Fetcher change | TM has 160 events for `KovZ917AYC-` (+6 B-Side); catalog has 21 |
| F | DICE city browse (below) | Fetcher change | ~33 real gaps in 98 events |

`kiss-kiss-bang-bang-la-w79p` returned **0 events** today (3 in November): downgrade it to
"re-check in January". A–C overlap with F: if F ships, the A and B slugs matter less.

## New this pass

### 1. DICE Los Angeles browse page — recommend, needs a go-ahead

- Endpoint: `https://dice.fm/browse/losangeles-5982e13c613de866017c3e3a`, plus category slices
  (`/music/dj`, `/music/gig`, `/music/party`, `/music/dj/house`, `/techno`, `/disco`).
- `scripts/fetch_dice.py` says the browse page is JS-rendered. That is true of JSON-LD, but the
  static HTML carries a `__NEXT_DATA__` block whose `props.pageProps.events` has id, name, dates,
  venue name + address, price and image. Ticket URL is `https://dice.fm/event/<id>`.
- Seven slices gave **98 unique events**. 56 had no title match in the catalog. Checked by hand,
  about **33** are real gaps; the rest are the same event under another name, season passes, a
  "closed" notice, and nightly Nightshift rows.
- What the gaps look like: DONUTS: A Disco Party 2/13 and 3/13 (El Cid), Ty Segall solo acoustic
  2/20 (Scribble), Guitar Wolf 3/27 (Alex's Bar), Better at Night NYE (Dada Echo Park), Amor pra
  Salvador 12/23 (Zizou). Also plenty of low-taste rows (trivia, karaoke, bar crawls).
- Honest limits: most big house/techno shows on it (Dixon, Sasha & Digweed, Pachanga Boys,
  Vintage Culture) are **already in** via RA/19hz. The value is small rooms, not headliners.
  Each slice returns ~20–30 events; four of seven returned a `nextCursor`, and I did not work out
  how to page with it. Some far-out gaps may just be past the existing fetch windows.
- Suggested shape: keep the venue list, add the browse slices as a second pass in `fetch_dice.py`,
  dedupe on event id, drop titles matching pass / closed / trivia / karaoke / crawl.
- The ROADMAP pauses new fetcher work until Tracks B and A land, so timing is your call.

### 2. Partiful Explore LA — policy decision, not wired

- `https://partiful.com/explore/la` returns 200 with structured events in `__NEXT_DATA__`:
  88 unique, about 19 with a title match in the catalog. (Unmatched ≠ missing; not hand-checked.)
- Samples: Disco Delirio NYE (Tabula Rasa), New Year's Eve Eve (Blue Goose Lounge), ButterHaus 1/10,
  Diamonds & Wood with Fat Tony 1/7 (The Airliner). Mixed with run clubs, mixers and craft nights.
- Catch: robots.txt disallows `ClaudeBot` (under "Disallow training"). A digest run is not
  training, but it is close enough that you should choose. It also means the 11/24 "Partiful:
  rejected" note is out of date: there is a public city page.

### 3. In Sheep's Clothing HiFi — own calendar

- `https://insheepsclothinghifi.com/events/`, method `webfetch`, priority 3. Core taste, tiny volume.
- One upcoming: NYE at Zizou, 12/31 9pm–2am, 2425 Daly St (Lincoln Heights) — already in the catalog. Recent: Hiroshi Yoshimura
  listening 12/16, Larry Heard special 12/8. Replaces the dead DICE slug `in-sheeps-clothing-dn8o`.
- robots.txt: `search=yes, ai-train=no, use=reference`.

```yaml
  - name: In Sheep's Clothing HiFi
    category: electronic
    method: webfetch
    url: https://insheepsclothinghifi.com/events/
    priority: 3
    status: candidate
    notes: >
      Hi-fi / listening-session collective, roving venues (Zizou, 2220 Arts). Server-rendered,
      full dates; upcoming rows sit above "Past Events" — ignore everything below that heading.
      Low volume, high fit. Verified 2026-12-22.
```

## Also worth knowing

- **DICE's robots.txt also disallows `ClaudeBot`** while allowing `*` (`search=yes, ai-train=no,
  use=reference`). We already fetch DICE with a browser User-Agent. Worth settling together with
  the Partiful and ma.to questions as one rule.
- **Sunday Sessions LA** (pending since 10/06): drop it. All six Sundays on its page, 12/27–1/31,
  are already in the catalog.
- **Tulum leak** persists: 4 Eventbrite rows at Ahau Tulum, Mexico (12/28, 12/31, 1/2, 1/5).

## Checked, nothing to add

Luma LA (`https://luma.com/la`): clean Event JSON-LD, 20 events, but workshops, run clubs and tech
mixers — off-taste. EDMTrain: page is a shell without events; not pursued. dublab: JS-only.
Techno Airlines: RA-derived. Time Out January calendar: 10 events, mostly holiday attractions.
Shotgun 429, Tixr 403, Bandsintown 403 — unchanged, not worked around.
No newly opened venue found with a calendar.

## Backlog

`last_discovery` is still 2026-10-06; set it to 2026-12-22 on approval. Longer tail, unchanged:
LA Raver upgrade, CAP UCLA, REDCAT, Akbar, Whammy, Comedy Bureau, Colburn, 500 Days of Natalie,
ma.to (see `source-candidates.md` and the dated docs).
