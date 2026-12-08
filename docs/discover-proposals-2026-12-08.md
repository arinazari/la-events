# Discover proposals — 2026-12-08 (nothing below applied to sources.yaml; awaiting approval)

Auto-applied (allowed): Eventbrite `--scan-catalog` added 3 organizers — **Cielo du Sol**
(Cielo Farms, Malibu day parties: Kolombo 2/21, Carl Craig 3/14, Roger Sanchez 4/11),
TraintoTehran, Councilmember Adrin Nazarian (see flags).

Rotation this week: open-air / rooftop / hi-fi electronic, small live + DIY + art-space rooms,
under-covered ticketing platforms, catalog gap-mine. Scouts had WebFetch/WebSearch only; rows
marked "curl-verified" were re-fetched from the session.

**Headline:** one real add (Hollywood Forever's ICS feed). The electronic lane came back empty —
every dated club / rooftop / day-party event found is already carried by RA, 19hz, DICE,
Eventbrite or TM. More sweeps of that lane won't pay until Shotgun or Tixr is reachable.

## Proposed additions

| # | Source | Category | Method | Sample (verified) | Catalog overlap | Rec |
|---|---|---|---|---|---|---|
| 1 | Hollywood Forever (Masonic Lodge / Fairbanks Lawn) | live_music | ics `https://hollywoodforever.com/?post_type=tribe_events&ical=1&eventDisplay=list` | Curl-verified: 200 `text/calendar`, 15 VEVENTs, `TZID=America/Los_Angeles`. WHY? 12/9, Criminal live 12/12–13, How Long Gone 1/23, Jamie Duffy 2/20, Jean-Michel Blais 5/5, King Gizzard 8/5–6 (lawn) | 0 rows for the venue | **Add** (p2) |
| 2 | Silverlake Lounge | live_music | manual (IG-only; thesilverlakelounge.com has no calendar) | — | 2 rows via RA/19hz | Optional (p3) |
| 3 | Plastics Dept. @ Perfect Circuit (Burbank) | electronic (synth sessions) | unverified — own site 403s | Bitwig session 12/16 per Songkick | 0 | Hold |

Paste-ready YAML for #1:

```yaml
  - name: Hollywood Forever (Masonic Lodge / Fairbanks Lawn)
    category: live_music
    method: ics
    url: https://hollywoodforever.com/?post_type=tribe_events&ical=1&eventDisplay=list
    priority: 2
    status: candidate
    notes: >
      WordPress Tribe ICS, curl-verified 2026-12-08: 15 VEVENTs, TZID=America/Los_Angeles.
      Masonic Lodge (5970 Santa Monica Blvd) indie / folk / live-podcast bookings plus Fairbanks
      Lawn concerts. Tickets via TicketWeb. Filter "CANDLELIGHT" rows (low taste; one has
      LOCATION "CA"). Tribe caps at 30 events/request — add &tribe-bar-date= stepping if the
      feed grows. Cinespia is a separate row.
```

## Flags on existing data

- **Out-of-area leak:** 4 Eventbrite rows at "Ahau Tulum" (Mexico; 12/28, 12/31, 1/2, 1/5) are in
  the catalog — a curated organizer also runs Tulum parties. `fetch_eventbrite.py` needs a geo
  filter, or that organizer should go. Not changed.
- **TM venue mapping:** "The Rescues w/ Garrison Starr" 12/10 sits in the catalog under
  Troubadour (TM); the venue's own ICS says Masonic Lodge. Same family as the Blue Note hole.
- **Blue Note LA** is still missing: 1 catalog row against ~109 on TM by `venueId` (11/24 finding,
  fetcher change, still needs a go-ahead).
- **Councilmember Adrin Nazarian** organizer was auto-harvested from one community event (NoHo
  Let It Snow 12/12). The harvest rule allows it; it is off-taste — say if you want it removed.
- **Venue-name variants not merging:** "Exchange LA" / "Exchange (Los Angeles)", "1720" /
  "1720 (Los Angeles)", "Academy LA" / "Academy La (Los Angeles)" / "Academy Nightclub",
  "Boardner's by La Belle" ×2, "Pantages Theatre" / "Hollywood Pantages Theatre". Possible
  dedupe misses.
- 40 catalog rows still carry bare-string links (was 65 on 12/1); the writer is still unidentified.
- **See Tickets row:** `seetickets.us` now redirects to `eventim.us`, which 403'd the scout.
  Not re-tested from the shell — check the Troubadour/Largo row still fetches.
- **Shotgun / Tixr:** both HTTP 403 from here today (Shotgun was 429). Gap unchanged.

## Checked, nothing to add

Gap-mine: every upcoming venue with 4+ rows is already carried by a structured source.
Closed / gone: Hotel Cafe (reopens 2027 at Lumina on Sunset; new site has a Tribe ICS at
`new.hotelcafe.com/events/list/?ical=1`, currently empty — re-check then), The Escondite, Machine Project.
No calendar of their own: Lemon Grove Sounds at The Aster (Partiful RSVPs, no dated rows), LP Vinyl
Bar, Johnny's Hi-Fi (ma.to only), The Goldfish (empty Squarespace), Harmony Room, Vacation Vinyl,
Black Rabbit Rose, Viper Room, Scribble, The Woodbridge, dublab (JS-only).
Low yield: Clockshop (3 events), Besant Lodge, Zouk LA (off-taste).
Platforms: Opendate, Venuepilot, Prekindle, Etix, Withfriends expose no public LA feed we could find.
Unreachable from this environment (not judged): hihatla.com, humanresources.la, origamivinyl.com,
bootlegtheater.org, verdugobar.com, kulakswoodshed.com, echoparkfilmcenter.org, ra.co pages.

## Backlog

Still unapplied: the 11/03, 11/10, 11/17, 12/01 batches and `source-candidates.md` (11/24 and
earlier) — including the verified DICE slugs (Los Globos, El Cid, High Tide, Kiss Kiss Bang Bang),
The LA Raver upgrade, CAP UCLA, the Blue Note fetcher gap, and the ma.to policy decision.
`last_discovery` is still 2026-10-06; set it to 2026-12-08 on approval.
