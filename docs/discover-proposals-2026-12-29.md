# Discover proposals — 2026-12-29 (nothing below applied to sources.yaml; awaiting approval)

Auto-applied (allowed): Eventbrite `--scan-catalog` added 3 organizers — Stereo Punks, Mystic Museum,
ConstantKilljoy. (SiLA and MAX were found again; they are already in open PR #141, so left out here.)

**Headline:** American Cinematheque (Aero, Egyptian, Los Feliz) has a public JSON API after all. We
have **0** of its screenings in the catalog; the API lists **95** upcoming. It needs a small new fetcher.

## 1. American Cinematheque — fix an existing priority-1 source (recommend first)

- `sources.yaml` says "No wp-json … needs a true headless render". Out of date: `nj/v1` is absent,
  but the standard WordPress API works. `/now-showing/` itself is still JS-rendered.
- Endpoint: `https://www.americancinematheque.com/wp-json/wp/v2/event?per_page=100&orderby=date&order=desc&_fields=id,link,title,event_location,event_format,acf`
  (200, ~670 KB, ~2 s). robots.txt allows everything.
- Per event: `acf.event_hero.dates` ("THU DEC 31, 2026"), `.times` ("7:30 PM"), `.pricing`,
  `.sold_out`, `.image_url`; `acf.event_details` has director and year; `event_format` is the print
  (74 = 35mm, 79 = 70mm, 334/80 = nitrate); `event_location` is the theater (54 Aero, 55 Egyptian,
  102 Los Feliz, 181 Directors Village).
- Fetcher notes: posts sort by publish date, not screening date. The first 3 pages held 85, 5 and 3
  upcoming slugs, plus 2 with no date in the slug, so read `event_hero.dates`, not the slug. A few
  older posts may sit past page 3. I checked the field layout on one event, not all of them.
- By theater: 59 Los Feliz, 20 Egyptian, 15 Aero, 1 California Science Center (among the 95 listed).

Missing from the digest right now:

| When | Film | Where |
|---|---|---|
| Wed 12/30, 7:30 PM | 2001: A Space Odyssey, 70mm (again Sat 1/2, 7 PM) | Aero |
| Wed 12/30 | Punch-Drunk Love | Los Feliz |
| Thu 12/31, 7:30 PM | Boogie Nights, 70mm | Aero |
| Fri 1/1, 7:30 PM | Phantom Thread, 70mm | Aero |
| Fri 1/1 | Sorcerer | Egyptian |
| Sat 1/2 | The Insider | Egyptian |
| Sat 1/9 | Ray Gunn, 70mm | Aero |
| Sat 1/16 | Wings of Desire | Egyptian |

## 2. LA Unfolded — new weekly editorial signal (recommend)

- `https://launfolded.substack.com/feed`: valid RSS, weekly, 20 items, latest 12/26. Four of the five
  newest issues are full text (12/10 is a stub). robots.txt does not block the feed.
- The most structured LA newsletter seen so far: each item has date, time, venue, street address, price
  and a direct ticket link. Its nightlife section fits: Lee Burridge, Green Velvet, Eli & Fur, TOKiMONSTA.
- Current issue: 33 dated items, 16 already in the catalog. The rest are 4 Cinematheque screenings,
  one hotel NYE party, and mostly sports, pop-ups and holiday attractions. So: a ranking signal that
  also shows what we miss, not an event source.
- Some links carry its affiliate/discount code (`aff=launfolded`); strip those.

```yaml
  - name: LA Unfolded (Weekend Ideas)
    category: editorial
    method: rss
    url: https://launfolded.substack.com/feed
    priority: 2
    status: candidate
    notes: >
      Weekly Substack, mostly full text. Each item: date/time, venue + address, price, ticket link.
      Signal only — ignore sports, pop-ups and attractions; strip aff= params. Verified 2026-12-29.
```

## Decision list (carried from PR #141, re-tested today)

| # | Decision | Today |
|---|---|---|
| 0 | American Cinematheque fetcher (above) | 95 upcoming, 0 in catalog |
| A | DICE slug `el-cid-ven7` | 30 events, 22 with no title match (about half are weekly Hot Dog Sunday / Poom Poom Tuesday) |
| B | DICE slugs `los-globos-a6w7`, `high-tide-6nk3` | 2 and 4 events; 2 and 2 with no title match |
| C | Hollywood Forever ICS (YAML in the 12/08 doc) | 13 events, 0 rows for the venue in the catalog |
| D | The Frida Cinema, Santa Ana (YAML in the 12/15 doc) | 197 showtimes in 30 days; yes/no on Orange County |
| E | Blue Note LA: query TM by `venueId` | still 19 catalog rows; TM side not re-tested (160 on 12/22) |
| F | DICE city browse pass | not re-tested; see PR #141 |

`kiss-kiss-bang-bang-la-w79p`: 0 events again. Drop it.

## Status changes to confirm

- **UCLA Film & TV Archive** (`candidate`, webfetch): the page loads with no events, and robots.txt
  disallows `ClaudeBot` and `anthropic-ai`, so I did not go further. Suggest `manual`. The winter
  program is free: Argentine 35mm series 1/23–2/7, *Moonrise* + *Time of the Heathen* 1/30,
  Packard series 2/19–3/19 (*Double Indemnity*, *Shanghai Express*, *Cleopatra*).
- **The Stowaway** (`manual`): The Infatuation says Kung Fu Kitty, a hi-fi lounge, now occupies
  the space. Suggest `dead`. No calendar found for Kung Fu Kitty.
- **LP Vinyl Bar**: last night is 12/31 (already in the catalog); looking for a new space. Drop the
  11/03 proposal.
- **Tulum leak**: 3 rows at Ahau Tulum, Mexico remain (12/31, 1/2, 1/5).

## Checked, nothing to add

Newsletters: Lomargs' List (names only, partly paywalled, R&B/hip-hop lean), L.A. Roam (dining and
wellness, paywalled), Preoccupied LA (book events, paywalled), Tuned In by altangeles (good DIY show list, but silent
since March), Los Audio (audio industry).
Venues: Human Resources LA (working ICS, 1 event, a residency; re-check in spring), MOCA (tours and
member events), Coaxial (archive only), Flappers (readable, but comedy is low taste), Bar Memento (no calendar).
Not judged, unreachable from here: Gardena Cinema, UCB LA, AMPLYFI, The Paramount, Sid the Cat's own
site (429; DICE already covers it), Screen Slate (403). Shotgun still 429.

## Backlog

Batches from 10/06 to 12/22 are still waiting. `last_discovery` is still 2026-10-06; set it to
2026-12-29 on approval.
