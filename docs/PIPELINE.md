# PIPELINE — when each component runs, and how it stays cheap

The orchestration map for la-events: every entry point, what it runs, what it costs, and the gate
that stops it running needlessly. Source of truth for "when does X happen" — it used to live spread
across the routine prompt, five workflows, the Worker, and the dashboard JS.

## The one principle

**The catalog `content_version` is the heartbeat. Every downstream stage compares against it (or a
signature derived from it) and no-ops when its input hasn't changed.** Adds/drops/reschedules AND
price / lineup / door-time / sold-out changes all move it; merely re-seeing an unchanged event does
not. So both the automatic (nightly) and on-demand (button) paths are cheap by construction — work
only happens where something actually changed.

**Per-profile exception (policy 2026-07): for friends' profiles, catalog movement alone does not
trigger the LLM layer.** The deterministic feed re-rank stays nightly for **everyone** — it's free
and keeps every table current (new events in, expired out, cached verdicts folded). But a friend's
**curated layer** — per-profile event-editor verdicts + the narrative digest — refreshes on exactly
two signals: (1) **their own config changed** (taste.yaml / profile.yaml / digest.yaml / feedback
log) since their last enrichment — `scripts/profile_refresh_gate.py` is the nightly decision; or
(2) **they refresh it themselves** ("Update my ranking & digest"). The dashboard keeps the model
honest with two signals keyed to the curated layer's age (the git-baked `self_edit.enriched_at` —
`layerBehind()`; the nightly deterministic rebuild keeps the plain feed-version check reading in
sync, so it can't carry this): a **persistent badge** — a dot on the ☰ settings icon + an "update
available" chip in the digest modal — whenever an LLM pass would fold something in, and a
**refresh-nudge popup** (once/day max, short, with a "How this works" expander) once the layer is
3+ days old or the person is back after 3+ days away. The default (logged-out) feed, the owner,
and the consolidated digest keep the full nightly treatment — they ARE the canonical product.

## Triggers (every entry point)

| Trigger | Fires | Runs | LLM cost | Gate that prevents waste |
|---|---|---|---|---|
| **Daily routine** (`routines/daily-digest-prompt.md`) | scheduled (cron) → commits `main` | fetch → dedupe → score → editor → enrich → render consolidated + weekend look-aheads → build ALL feeds (deterministic) → **taste-change gate** → per-profile LLM pass (REFRESH profiles only) → commit → deploy | editor (delta only), enrich (misses only), consolidated intro, per-profile editor+narrative (taste-gated) | editor=`select_for_verdict`, enrich=`select_for_enrichment` write-once, friends' LLM layer=`profile_refresh_gate` (taste changed since last enrichment — catalog movement doesn't count), subagents pinned Sonnet |
| **Owner "Refresh events DB"** | page → Worker `/refresh-events` → `refresh-events.yml` | deterministic: fetch → catalog → default feed → render consolidated → commit → deploy | **none** | Worker **debounce** (`REFRESH_MIN_MINUTES`, default 15) → 429 if pulled recently |
| **User "Update my ranking & digest"** | page → Worker `/rebuild-profile` → `rebuild-profile.yml` | deterministic feed (commit), then full LLM pass (editor + enrich + narrative) for **one** profile | medium (1 profile, Sonnet) | client enables only when `feedStale ‖ tasteDirty` + busy-lock; LLM step is wall-clock-capped (`timeout-minutes: 10`) and the prompt caps judging at 24 events/click (a drift backlog is the nightly's job), so the receipt lands ≤ ~13 min after the click; deterministic feed lands even if the LLM step is killed |
| **Concierge taste/profile self-edit** | Worker commits YAML → `build-profiles.yml` (path filter) | deterministic re-score of that one feed → commit → deploy | **none** (defers the narrative to Update) | path-filtered to `profiles/**/taste.yaml` + `profiles.yaml`; client marks the profile "dirty" |
| **Spotify connect** | Worker `/spotify/callback` → `dispatchSync` → `spotify-sync.yml` | sync that profile's listening → rebuild its feed → deploy | **none** | per-connect; token never leaves Cloudflare |

On-demand, never scheduled: ad-hoc `/la-events digest`, `night-planner`, `source-scout`/Discover,
flyer capture. They read the live catalog and don't run the nightly machinery.

## The freshness clock — `catalog_meta.json`

`run_digest` writes it after every fetch; `build_dashboard` republishes it beside the feeds.

```jsonc
{
  "version":         "…",   // identity hash (venue|date|title) — "is this a different SET of events"
  "content_version": "…",   // identity + price|start|lineup|status — "did anything the user sees move"
  "count":           2081,
  "fetched_at":      "…Z",  // UTC; the dashboard's "last data pull" + the refresh-debounce clock
  "added":           5,     // this run's delta — drives the digest line + dashboard "what changed"
  "updated":         2,
  "changes":         [ { "title": …, "fields": ["price","start"] }, … ]   // bounded sample
}
```

Who reads it:
- **Dashboard staleness badge** — `isFeedStale()` compares the feed's `catalog_content_version` to
  the live `content_version`; different → "Update my ranking & digest" lights. (Falls back to the
  identity version for a feed built before content_version existed — reads stale once, self-heals.)
- **Refresh completion poll** — keys off `fetched_at` advancing (a refresh always republishes it),
  not the version (which wouldn't move on a no-change refresh — that was the spinning-button bug).
- **Update completion poll** — keys off `dashboard/rebuilt.<hash>.json`, the per-profile receipt
  `rebuild-profile.yml` stamps on **every** run, with the digest's content signature as a fallback
  (and to pick the toast wording). Digest content alone doesn't move on a nothing-new-to-judge
  rebuild — the Update-button variant of the same spinning-button trap.
- **"What changed" readout** — `added`/`updated`/`changes`, tap to itemize.
- **Digest freshness line** — `render_digest` prints "Updated <when> · N new · M updated" or
  "Checked <when> · no new or changed events", and badges events 🆕 new / ↻ updated inline.

Per-event stamps (`first_seen`, `updated_at`, `changed_fields`) are written by
`pipeline.diff_catalog` and persisted on the catalog record.

## The self-edit reflected signal — "did my taste change land yet?"

Separate from the *catalog* clock above: when the concierge edits a profile's
`taste.yaml`/`profile.yaml` (a commit), the dashboard shows a **diff** of the change and
whether it's **reflected** in that profile's latest *data enrichment* (its committed
event-editor verdicts + narrative digest). Both are derived from git **at build time** by
`build_profiles.py` and baked into each feed's `profile.self_edit.{taste,profile}` block —
no backend; the static page just renders it.

```jsonc
"self_edit": { "taste": {
  "history":   [ { "date": "2026-06-23", "summary": "track Peggy Gou" } ],  // non-automated commits only
  "diff":      "…unified diff…",      // pending changes (enrich→HEAD), else the latest applied change
  "diff_kind": "pending|applied|none",
  "reflected": true,                  // file identical between last enrichment commit and HEAD (content-based)
  "enriched_at": "2026-06-23"
}, "profile": { … } }
```

- **reflected** is content-based (`git diff <last-enrichment-commit>..HEAD -- <file>` is empty),
  so an edit-then-revert correctly reads as reflected. `enrich_paths` per profile =
  `digests/<hash>/latest.md` + `data/verdicts/<hash>.json` — the per-profile narrative + verdicts that
  **only the full LLM pass writes**; their last-commit *is* "the most recent enrichment". Same bar for
  everyone, **owner included**: we deliberately do NOT count the consolidated `digests/latest.md`,
  because a cheap deterministic Refresh re-renders it without re-running the LLM, which would flip the
  owner green before the AI reprocessed their taste. The page treats `reflected === false` as the
  authoritative **taste-dirty** state that
  lights "Update my ranking & digest" (the localStorage flag is just the optimistic pre-CI bridge).
- **Timing.** A concierge edit → `build-profiles.yml` re-ranks the feed → it bakes **pending**.
  Clicking **Update** (`rebuild-profile.yml`) runs the LLM pass, commits the enrichment, then
  rebuilds the feed once more in the same commit so it bakes **reflected** immediately — ranking and
  enrichment are one step from the user's view. Nightly is eventually-correct (a same-day edit reads
  pending until the next Update or the following night). Needs `fetch-depth: 0` on those workflows
  (a shallow clone has no diff); degrades to no-badge when history is unavailable.

## Per-stage run conditions & no-op behavior

| Stage | Runs | No-ops when | Cost tier |
|---|---|---|---|
| fetch + dedupe + expire + score (`run_digest`) | every routine run / refresh | — (always; deterministic, cheap). Merge is **freshest-wins** for price/time/lineup/status, so in-place updates land. Also each run: `recurring.yaml` markets materialize into dated rows (idempotent), and out-of-market rows (profile `pipeline.out_of_market`) drop unless radar-worthy (festival / tracked artist / arena venue) | none |
| artist-link resolver (`lib/artist_links`, inside `run_digest`) | every fetch run (creds-gated) | every current lineup/scene-graph artist already in `data/artist_links.json` (misses re-check after 45d); no `SPOTIFY_CLIENT_ID/SECRET` → SKIP | none (Spotify API, ≤250 lookups/run, converges) |
| resale price check (`check_prices.py --auto` → `data/ticket_prices.json`) | routine step 7, before the feed build | one Gametime query per unique featured act (`--top` 60 cap; starred events always in); free/film/market lanes and judged skips never queried; past entries pruned by date | none (open Gametime API + optional SeatGeek key; ~60 reqs, throttled) |
| **event-editor** (Tier 1 verdicts, default profile) | routine + per-user rebuild | event already judged at this score AND editor-input version unchanged (`select_for_verdict`) | Sonnet, delta only |
| **event-editor** (per-friend verdicts) | routine (gate-REFRESH profiles only) + per-user rebuild | `profile_refresh_gate` says SKIP — that profile's taste/profile/prefs/feedback unchanged since its last enrichment | Sonnet, taste-gated |
| **scene-researcher** (Tier 1 full enrichment, top-100 head) | routine + per-user rebuild | event already full-tier in `enrichment.json` (write-once; a blurb-tier event in the head is *re-selected* to upgrade) | Sonnet, misses + upgrades only |
| **blurb-writer** (Tier 2 cheap enrichment, band below head) | routine | event already has a cache record (`select_for_blurb`) | Haiku, gaps only, no web |
| consolidated voice pass (Tier-3: intro + Don't-miss whys + Around-town gloss, routine step 5b) | every routine run | — (cheap; the slate/sections are deterministic scaffold, the pass fills marked slots only) | small |
| **per-profile narrative** | routine (gate-REFRESH profiles) + per-user rebuild | `profile_refresh_gate` says SKIP (nightly), i.e. taste unchanged — picks moving with the catalog no longer regenerates it | gated; one narrative per *taste-changed* profile |
| `build_dashboard` / `build_profiles` | end of routine (ALL feeds, nightly) / on edit / per-user rebuild | — (deterministic, free; folds each profile's *cached* verdicts — fresh ones only arrive via the gate or an Update) | none |
| `build_radar` (front-page rails + digest radar/Around-town inputs) | routine step 5, refresh/rebuild workflows, **and build_dashboard itself** | `build_dashboard` self-heals: it rebuilds `data/radar.json` + `data/around_town.json` (gitignored runtime artifacts) whenever they're missing or stale — built for another day, or older than `data/catalog.json` — so an ad-hoc feed rebuild in a fresh clone can't ship empty rails (bit us 2026-08-01) | none (deterministic, no network) |
| renderers (`render_digest`) | every routine run | — (deterministic) | none |

## Cost ledger — where tokens go, and the bound on each

1. **Nightly editor** — only new or score-drifted (Δ ≥ 2 — `editor.DRIFT_MIN`; ±1 ripples from a reaction or small policy tweak keep the cached verdict) events are judged, plus any event the person explicitly reacted to since its last judge (the tap's feedback row carries `event_key`; `feedback.stamp_reacted` → `editor._stale` re-judges that ONE event regardless of drift); cached + committed per profile. Sonnet. The OWNER's store is `data/verdicts/default.json` — `merge_verdicts` resolves the owner's feed hash to it (`editor.resolve_store_hash`), and their dashboard taps land in the root `data/feedback.jsonl`.
   The editor record now carries a read-only `scene` block — the **taste-neutral** factual subset of
   the shared enrichment cache (`editor._record` → `enrich.scene_facts`: type/subgenres/label_orbit/
   setting/sounds_like/description + artist bios; **never** curator_note/energy, which are taste-voiced)
   — so the judge reads verified facts about unfamiliar lineups instead of re-deriving / re-searching
   them. Enrichment stays one shared write-once cache; only the per-profile `affinity` + `taste.yaml`
   personalize the verdict. A bump to `editor.EDITOR_INPUT_VERSION` (now 2, for the `scene` block)
   forces a **one-time re-judge** of every prior verdict (they were judged blind); steady-state is
   unchanged after that one pass.
2. **Nightly enrichment (two tiers)** — *full* (scene-researcher, top-100 head): write-once on
   event-id + artist; recurring artists researched once; Sonnet. *blurb* (blurb-writer, the bounded
   band below the head): one description line, write-once, for events with no cache record (events
   carrying source `detail` still get a clean line; raw detail is the display fallback for un-blurbed
   events); Haiku, no web. Both amortize to the daily delta.
3. **Per-profile LLM passes (friends)** — the editor verdicts + narrative run nightly only for
   profiles whose OWN config changed since their last enrichment (`profile_refresh_gate`); catalog
   movement doesn't count. On a night with no taste edits this is **0 LLM calls** across all
   friends; it scales with *edited* profiles, not all profiles. (The deterministic feed rebuild
   stays nightly for everyone — free — so tables never go stale, only the curated layer waits.)
   Everyone still has the on-demand Update, and the dashboard nudges them after 3 days.
4. **Consolidated voice pass** (Tier-3, routine step 5b) — small, every run: the intro slot,
   the Don't-miss whys (prefilled deterministically from verdicts/curator notes; the pass
   rewrites for voice), an optional Around-town gloss. Fills marked slots only — never
   selection (the body is deterministic slate). The pass also writes "The Take" — a
   ONE-sentence teaser in the digest's invisible `<!-- take: -->` slot, distinct from the
   intro; the feed build (step 7, after this pass) lifts it + the doc's date into
   `front_page.take = {text, date}`, and the dashboard's concierge chat opens with it as
   display chrome only (never sent to the model — the retired `opener` field).
5. **Owner refresh** — **no LLM**, and debounced so a rapid re-click doesn't re-sweep sources.
   Known tradeoff: its best-effort re-render of `digests/latest.md` replaces the morning's
   Tier-3 voice layer with a fresh deterministic scaffold (whys stay prefilled; the slot
   markers are stripped by the page's renderer) — data freshness wins intra-day; the nightly
   voice pass restores the prose. The feed rebuild runs AFTER the re-render, so
   `front_page.take` honestly goes null with it (never yesterday's teaser, with yesterday's
   date, presented over today's refreshed data) until the nightly pass refills the slot.
6. **Per-user rebuild** — Sonnet, on the repo's `ANTHROPIC_API_KEY` (BYOK does NOT apply to CI —
   a browser-held key is never forwarded into a GitHub Actions run); gated client-side to
   actionable-only; the deterministic feed commits first so a timed-out LLM step still leaves the
   ranking fresh.
7. **BYOK concierge chat** — the friend's own key/spend; may opt into Opus per request.

## On-demand vs automatic — quick guide

- **Happens automatically (nightly):** full fetch, deterministic re-rank of EVERY feed (default +
  all profiles — tables stay current), shared enrichment, the consolidated digest + weekend
  look-aheads — plus the per-profile LLM pass (verdicts + narrative) for any friend whose
  taste/profile/prefs/feedback changed since their last enrichment (the gate). Unchanged friends'
  verdicts + digests are left as-committed.
- **Owner clicks Refresh:** intra-day catalog refresh for everyone (deterministic; others then see
  their feed flagged stale and self-update). Debounced.
- **User clicks Update:** that one person's full LLM re-rank + digest, against the latest catalog —
  the way their curated layer (verdicts + digest) catches up with the moving catalog.
- **User edits taste/profile via concierge:** that one feed re-scores in ~1–2 min (deterministic);
  the same edit opens the nightly gate, so the full LLM pass lands the following night even if they
  never click Update.
- **User connects Spotify:** that one feed re-ranks to their listening.
- **User goes quiet:** only the free nightly re-rank runs for them. Once their curated layer is 3+
  days old (or they return after 3+ days), the dashboard's refresh-nudge popup explains the model
  and offers the Update — at most once per day.

## Knobs

| Knob | Where | Default | Effect |
|---|---|---|---|
| `REFRESH_MIN_MINUTES` | Worker env | 15 | refresh debounce window |
| `model` input | `rebuild-profile.yml` / Worker `body.model` (BYOK) | `sonnet` | escalate a rebuild / chat to Opus when it matters |
| `event-editor` / `scene-researcher` `model:` | agent frontmatter | `sonnet` | nightly subagent tier |
| `blurb-writer` `model:` | agent frontmatter | `haiku` | cheap-tier description writer (no web tools) |
| `why-writer` / `source-scout` `model:` | agent frontmatter | `sonnet` | pinned so neither silently inherits an Opus session |
| `effort:` | agent frontmatter | `event-editor` medium · `why-writer` low · others inherit | per-agent reasoning depth (thinking = output tokens) |
| `ANTHROPIC_MODEL` / `EFFORT` / `ADVISOR_MODEL` | Worker `wrangler.toml` | `claude-sonnet-5-6` / `medium` / `claude-opus-5-6` | concierge chat cost/quality dial — one setup for every chat (no page-side model switch); the advisor (the newest Opus) is capped at 1 consult per call, prompt-cached, and skipped when the executor is Opus |
| `--top` | `run_digest` | 100 | full-enrichment head size (scene-researcher) |
| `--blurb-window` / `--blurb-top` | `run_digest` | 35d / 0 | blurb (cheap-tier) pool span (the real bound) + optional safety cap (0 = off, cover the whole window) |
| `refresh_days` | `select_for_verdict` / `select_for_enrichment` | `None` (write-once) | optional periodic re-judge / re-research |
| `--top-n` | `digest_gate` | 25 | how many picks define a digest's signature |
| `--top` / `--days` | `check_prices` | 60 / 21 | unique acts per nightly resale sweep + its window |
| `NUDGE_AFTER_DAYS` | `dashboard/index.html` | 3 | curated-layer age (or days away) before the refresh-nudge popup offers a signed-in profile the Update |

## File map

- `scripts/run_digest.py` — the deterministic core; writes `catalog_meta.json` + the delta.
- `scripts/lib/catalog_meta.py` — `version` / `content_version` / delta.
- `scripts/lib/pipeline.py` — `content_index` + `diff_catalog` (the change set + per-event stamps).
- `scripts/lib/dedupe.py` — `merge` (freshest-wins volatile fields).
- `scripts/lib/editor.py` / `enrich.py` — the delta/write-once selection that bounds LLM cost.
- `scripts/render_digest.py` — the freshness line + 🆕/↻ markers.
- `scripts/digest_gate.py` — per-profile digest signature + honest freshness stamp.
- `scripts/profile_refresh_gate.py` — the nightly taste-change gate: REFRESH/SKIP/OWNER per profile
  (config changed since last enrichment, from git — same bar as the reflected badge).
- `scripts/build_profiles.py` — per-profile feeds + the `profile.self_edit` diff/reflected block (from git).
- `scripts/check_prices.py` + `scripts/lib/prices.py` — the cheapest-ticket pass (Gametime/SeatGeek +
  `--record` for browser finds) → `data/ticket_prices.json` → each card's `price_check` block.
- `backend/concierge-worker.js` — `/refresh-events` (debounced) + `/rebuild-profile` + BYOK model +
  `/prices` (the card's live Gametime re-check relay).
- `.github/workflows/{refresh-events,rebuild-profile,build-profiles,spotify-sync,deploy-dashboard}.yml`.
- `dashboard/index.html` — staleness badge, "what changed" readout, refresh/update buttons, taste/profile diff modal, the 3-day refresh-nudge popup + per-profile visit stamps, the persistent update dot (☰) + digest-modal chip.
- `routines/daily-digest-prompt.md` — the nightly orchestration.
