# Discover proposals — 2026-12-15 (nothing below applied to sources.yaml; awaiting approval)

Auto-applied (allowed): Eventbrite `--scan-catalog` added 5 organizers — Zero Lounge, MUZIQUE,
Pham & Fam Radio Hour, Casa de Onda, MAW_Events. (2 EB links had no organizer in JSON-LD.)

Rotation this week: theater / dance / classical / new-music / un-registered film series +
seasonal one-offs; house/techno/disco outside the eastside/DTLA core (Long Beach, South Bay,
Westside, Valley, Pasadena) + queer nightlife; Shotgun/Tixr re-test; regional catalog gap-mine.
Scouts had WebFetch/WebSearch only. "Fetcher-verified" = run from the session with the repo's own fetcher.

**Headline:** one clean structured add, The Frida Cinema, which `fetch_filmbot.py` already
handles. The electronic lane came up empty for the second week running. Everything dated outside
the core is already carried by RA, 19hz, DICE or Eventbrite. The only real hole is still Shotgun (429) and Tixr (403).

## Proposed additions

| # | Source | Category | Method | Sample (verified) | Catalog overlap | Rec |
|---|---|---|---|---|---|---|
| 1 | The Frida Cinema (Santa Ana, OC) | film | filmbot `https://www.thefridacinema.org` | **Fetcher-verified:** `fetch_filmbot.py --site https://www.thefridacinema.org --days 30` → 116 showtimes. Minotaur, Barton Fink, Bitter Christmas 12/15; Rocky Horror + The Room 12/18; Mulholland Drive 12/28–31 | 0 | **Add (p2)**, provided the OC geo scope is OK |
| 2 | Colburn School (Zipper / Thayer / Ambassador) | classical / new music / dance | webfetch `https://www.colburnschool.edu/events/` | ~30 public rows 12/16 → 2/21: LACO 1/9, Camerata Pacifica 1/14, Dance Camera West opener 1/16, CMS of Lincoln Center 1/20, Jonathan Biss Beethoven 2/16–21. ICS exists but is unfiltered history since 2020 (unusable) | 0 | Add (p2) |
| 3 | Boston Court Pasadena | theater / NT Live screenings | webfetch `https://bostoncourtpasadena.org/` | NT Live The Misanthrope 12/15–1/17, Les Liaisons Dangereuses 12/16–1/23, All My Sons 12/20–1/23, Fleabag encore 1/9–14 | 0 | Add (p3) |
| 4 | Pasadena Playhouse | theater | ics `https://www.pasadenaplayhouse.org/shows_events/?ical=1` | Valid Tribe ICS, but it exposes only the current month (2 VEVENTs). `&tribe-bar-date=2027-01-01` → Dead as a Dodo 2/3–5 | 0 | Optional (p3); needs month-stepping |
| 5 | LA Master Chorale | classical | webfetch `https://www.lamasterchorale.org/concerts-events/` | Messiah Sing-Along 12/20 (Disney Hall), Whitacre 1/31, Sondheim 3/19 | Disney Hall via TM | Optional (p3) |
| 6 | Odyssey Theatre, LA Ballet | theater / dance | webfetch | Each has one or two items in the window (Dance at the Odyssey 1/16–2/27; Nutcracker 12/11–27) | 0 | Skip as sources; hand-capture |

Paste-ready YAML:

```yaml
  - name: The Frida Cinema (Santa Ana)
    category: film
    method: filmbot
    url: https://www.thefridacinema.org
    priority: 2
    status: candidate
    notes: >
      OC rep/cult/horror cinema (35 W 4th St, Santa Ana). Nightjar/Filmbot stack (same as Vidiots),
      theater_id 344. Fetcher-verified 2026-12-15: fetch_filmbot.py --site <url> --days 30 → 116
      showtimes. Outside LA County — confirm the geo filter keeps it (Segerstrom/Circle OC are in scope).

  - name: Colburn School (Zipper / Thayer Hall)
    category: live_music
    method: webfetch
    url: https://www.colburnschool.edu/events/
    priority: 2
    status: candidate
    notes: >
      DTLA conservatory: LACO, Camerata Pacifica, CMS of Lincoln Center, Dance Camera West, Biss
      Beethoven series. Server-rendered list, ~30 dated rows through 2/2027; page is long (read with
      offset for later months). /calendar/?ical=1 is unfiltered history since 2020 — don't use.
      Filter student recitals, Performance Forum, Academy showcases, Early Childhood, galas.

  - name: Boston Court Pasadena (NT Live + theater)
    category: theater
    method: webfetch
    url: https://bostoncourtpasadena.org/
    priority: 3
    status: candidate
    notes: >
      NT Live screenings (run ranges) + small season + family/music one-offs. OvationTix venue 112;
      no JSON-LD/ICS. www.bostoncourt.org 301s here.
```

(YAML for #4/#5 is in the scout report. Ask and I'll regenerate it.)

## Seasonal one-offs worth hand capture (no recurring source)

LA Ballet Nutcracker 12/11–27 · Master Chorale Messiah Sing-Along 12/20 (Disney Hall) · Ricardo
Montalban "Holiday Hideout" rooftop films 12/18, 12/23 · Gardena Cinema It's a Wonderful Life 80th
12/18–22 · Cinematheque Los Feliz Brewster McCloud 35mm 12/26 (the Cinematheque source is flaky, so check the row landed).

## Human calls

- **Frida = OC.** It is the cleanest add this pass, but it sits outside LA County. Yes or no on the geo scope.
- **Shotgun:** still 429 from here (Tixr 403). Auto mode also blocked a direct shell re-probe this
  run. The LA Raver webfetch upgrade (11/24) remains the practical catch-all. If someone can open
  shotgun.live organizer pages from a normal browser and they carry Event JSON-LD, a DICE-style
  `fetch_shotgun.py` with a slug list is worth building (start: Secret Service LBC, Paradisco).
- **Secret Service LBC** (Long Beach house/disco, Shotgun-only): 19hz already carries its 1/1
  Kassi Rooftop Venice day party. Could be a promoter boost in taste.yaml, not a source.

## Checked, nothing to add

Electronic / regional: The Bungalow SM (no calendar), Alex's Bar LB (empty Shopify page; RA has
its open decks), Senator Jones, Out x Out circuit page (client-rendered), Club O / Love Long Beach /
SHADES LA / The Bridge (already carried), and Pasadena/Glendale/Burbank/NoHo, which have no house/techno rooms with their own calendar.
Regional gap-mine: Hamburger Mary's LB/WeHo (drag brunch, off-taste); Deep End Live Redondo (~3
rows, unchecked); no region venue with 3+ electronic rows lacking an RA/19hz carrier. Akbar is still
unapplied from 10/13.
Performance: LA Opera (no dates/feed on the listing page), The Wallis (empty), Echo / Fountain / Jacaranda /
Rogue Machine / Antaeus (no 2027 dates found), Old Town Music Hall (JS-only), Highland Theatre
(template page), BroadwayWorld LA (served NYC data).
Unreachable (not judged): Hollywood Fringe, LACO, LA Stage Alliance (403/503), Be Kind Video, Downtown Independent (503).

## Backlog

Still unapplied: 11/03, 11/10, 11/17, 12/01 and 12/08 batches plus `source-candidates.md`. That includes the
Hollywood Forever ICS, DICE slugs (Los Globos, El Cid, High Tide, Kiss Kiss Bang Bang), The LA
Raver upgrade, CAP UCLA, REDCAT, the Blue Note TM `venueId` fetcher gap, the Tulum geo leak and the ma.to decision.
`last_discovery` is still 2026-10-06; set it to 2026-12-15 on approval.
