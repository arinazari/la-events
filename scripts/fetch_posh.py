#!/usr/bin/env python3
"""Fetch LA events from Posh (posh.vip) via its web tRPC API.

This replicates the browser's explore request:

    GET https://posh.vip/api/web/v2/trpc/events.fetchMarketplaceEvents?input=<json>

`input` mirrors the explore filters: sort (Trending), when (Today|This Week|This Month|
Right Now), location preset (Los Angeles + lat/long), limit, clientTimezone. Posh marketplace
surfaces a lot of warehouse/afterhours/party events with TBA "revealed after approval"
locations — squarely on-profile — plus the promoter (groupName/groupUrl) on every event.

AUTH: none needed. Verified 2026-12-30: the call answers anonymously with the full LA feed. It
only rejects a BAD token — sending an expired JWT returns "Error authenticating." while sending
none succeeds, so a lapsed POSH_TOKEN alone was enough to keep Posh dark. We therefore ask
anonymously first and touch POSH_TOKEN (optional) in just two cases: Posh starts requiring
login again, or Cloudflare challenges us and we need the relay below. The token is a session
JWT (x-jwt-token header on a logged-in posh.vip explore request), ~30-day-lived, no refresh.
Any failure degrades to an empty result AND exits non-zero, so run_digest files Posh under
`failed` with the reason; it never blocks the digest.

NOT-AUTH: posh.vip sits behind Cloudflare, which at times issues a *managed challenge* (HTTP 403
+ `cf-mitigated: challenge`, "Just a moment..." interstitial) to datacenter egress — the cloud
sessions the daily routine runs in, and GitHub Actions. That 403 never reaches Posh's auth
layer, so it says nothing about the token. It was once reported as "POSH_TOKEN expired", which
sent Ari chasing a token that was already valid (2026-07-16 → 07-24). Challenge detection
therefore runs BEFORE the 401/403 auth branch and gets its own footer line.

RELAY: when the direct request is challenged and POSH_TOKEN is set, this retries once through
the concierge Worker's /posh route (backend/concierge-worker.js): Worker subrequests egress from Cloudflare's own
network, which the bot wall treats differently than datacenter IPs. The relay authenticates by
requiring this same POSH_TOKEN (it must equal the Worker's POSH_TOKEN secret), so no extra
secret exists anywhere — but a re-captured token must update the Worker copy too
(`npx wrangler secret put POSH_TOKEN`); a drifted copy surfaces as its own "sync the Worker
secret" footer line, never as token expiry. Override the relay URL with POSH_PROXY_URL;
set POSH_PROXY_URL="" to disable the fallback entirely.

Note on the token's claims, since they mislead: Posh mints `iat` in SECONDS but `exp` in
MILLISECONDS. Read literally by any standard verifier `exp` lands in ~year 58592, i.e. it never
expires — do not "normalize" it to a date and conclude the token lapsed. The meaningful field
is the custom `expires` (ms, ~30d after `issued`).

Usage:
    python fetch_posh.py --days 10 [--when "This Month"] [--sort Trending] [-o events_posh.json]
"""

import argparse
import json
import os
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import images  # noqa: E402  (Posh already carries a flyer URL — just clean it)

try:
    from zoneinfo import ZoneInfo
    LA = ZoneInfo("America/Los_Angeles")
except Exception:  # pragma: no cover
    LA = timezone(timedelta(hours=-7))

BASE = "https://posh.vip/api/web/v2/trpc/events.fetchMarketplaceEvents"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
TBA_HINTS = ("revealed", "after approval", "tba", "secret", "upon rsvp")
# The Worker relay (see RELAY in the docstring). Hardcoding the owner's workers.dev URL matches
# this repo's convention (wrangler.toml [vars] does the same); POSH_PROXY_URL overrides, "" disables.
PROXY_DEFAULT = "https://la-events-concierge.arinazari.workers.dev/posh"


def buyable(t):
    """A tier someone can actually get now — not sold out, closed, hidden or disabled."""
    return (not any(t.get(k) for k in ("priceHidden", "closed", "isHidden", "disabled"))
            and t.get("isAvailable") is not False)


def min_price(tickets):
    # Only buyable tiers: a gone "free RSVP" tier must not label a $25 party "free".
    prices = [t["price"] for t in (tickets or [])
              if isinstance(t, dict) and buyable(t) and isinstance(t.get("price"), (int, float))]
    if not prices:
        return None
    lo = min(prices)
    return "free" if lo == 0 else f"${lo:g}"


def venue_name(ev):
    v = ev.get("venue") or {}
    name = (v.get("name") or "").strip()
    if name:
        return name
    addr = (v.get("address") or "").strip()
    if not addr or any(h in addr.lower() for h in TBA_HINTS):
        return "TBA (drops after RSVP/approval)"
    return addr


def normalize(ev):
    start = ev.get("startUtc")
    when = None
    if start:
        try:
            when = datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(LA)
        except ValueError:
            when = None
    lineup = []
    for a in (ev.get("lineup") or []):
        if isinstance(a, dict):
            lineup.append(a.get("name") or a.get("title"))
        elif isinstance(a, str):
            lineup.append(a)
    hour = when.hour if when else None
    return {
        "source": "posh",
        "id": f"posh-{ev.get('_id')}",
        "title": ev.get("name"),
        "date": when.date().isoformat() if when else None,
        "start": when.strftime("%H:%M") if when else None,
        "venue": venue_name(ev),
        "lineup": [a for a in lineup if a],
        "price": min_price(ev.get("tickets")),
        "afterhours_flag": hour is not None and (hour >= 22 or hour < 6),
        "promoter": ev.get("groupName"),
        "image": images.clean(ev.get("flyer")),  # Posh event flyer — already in the response, free
        "url": f"https://posh.vip/e/{ev.get('url')}" if ev.get("url") else None,
    }


def fetch(base: str, when: str, sort: str, limit: int, token: str = None):
    """One request attempt against `base` — the real API or the Worker relay, which speaks the
    same protocol (?input= in, raw tRPC body out, x-jwt-token auth). No token = no auth header
    (anonymous). Returns (headers, raw_body).
    Raises Challenged when Cloudflare blocked it at the edge; other HTTPErrors re-raise with the
    already-read body attached as e._body (urlopen bodies are single-read)."""
    payload = {
        "sort": sort,
        "when": when,
        "search": "",
        "location": {"type": "preset", "location": "Los Angeles",
                     "lat": 34.0522, "long": -118.2437},
        "secondaryFilters": [],
        "where": "Los Angeles",
        "limit": limit,
        "clientTimezone": "America/Los_Angeles",
    }
    url = f"{base}?input={urllib.parse.quote(json.dumps(payload))}"
    req = Request(url, headers={
        **({"x-jwt-token": token} if token else {}),
        "content-type": "application/json",
        "accept": "*/*",
        "user-agent": UA,
        "referer": "https://posh.vip/explore",
    })
    try:
        with urlopen(req, timeout=30) as resp:
            headers, body = resp.headers, resp.read().decode("utf-8", "replace")
    except HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        if is_cf_challenge(e.headers, body):
            raise Challenged(f"HTTP {e.code} cf-mitigated={e.headers.get('cf-mitigated')!r} "
                             f"cf-ray={e.headers.get('cf-ray')!r} body={body[:120]!r}") from None
        e._body = body
        raise
    # A challenge can also arrive as 2xx with the interstitial as the body.
    if is_cf_challenge(headers, body):
        raise Challenged(f"challenge body (HTTP 2xx): {body[:120]!r}")
    return headers, body


# Surfaced verbatim in the digest footer's "Coverage gaps" line (run_digest takes the LAST
# stderr line as the failure reason). Keep it concise + actionable — the how-to is in the
# module docstring. Both auth messages only occur if Posh stops answering anonymous requests
# (LOGIN_MSG) or on the token-authenticated relay path (EXPIRED_MSG).
LOGIN_MSG = "Posh now requires login — set a fresh POSH_TOKEN"
EXPIRED_MSG = "POSH_TOKEN expired — re-capture it"
# Posh returns auth failures as 200-with-error-body, not HTTP 401 — an expired/invalid token
# comes back as {"error": {"message": "Error authenticating."}}. Match that (and related
# phrasings) so expiry surfaces the actionable EXPIRED_MSG, not a generic "Posh API error".
_AUTH_HINTS = ("authenticat", "unauth", "jwt", "token", "session", "forbidden", "expired", "log in")

# Cloudflare bot challenge — an EGRESS problem, not a credential one. Deliberately worded so
# nobody re-captures a working token off the back of it (see the NOT-AUTH note in the docstring).
CHALLENGE_MSG = ("posh blocked by Cloudflare (bot challenge on this runner's IP — "
                 "NOT a token problem; token untouched)")
# Both routes challenged: direct AND through the Worker relay. Egress is fully walled off —
# the remaining options are running the fetch from a residential IP or accepting the gap.
RELAY_CHALLENGED_MSG = ("posh blocked by Cloudflare on BOTH routes (direct + Worker relay) — "
                        "not a token problem")
# The relay refused OUR token: its POSH_TOKEN secret is stale/unset. Actionable, and distinct
# from Posh itself rejecting the session.
RELAY_SECRET_MSG = ("posh Worker relay refused POSH_TOKEN — sync the Worker copy: "
                    "npx wrangler secret put POSH_TOKEN")
# A deployed relay stamps x-posh-relay on EVERY response (upstream/auth-mismatch/disabled/
# fetch-error). An error without that marker means the live Worker predates the route — the
# old build's chat proxy answers /posh with its own 405/401.
RELAY_MISSING_MSG = ("posh Worker relay not deployed (route missing on the live Worker) — "
                     "cd backend && npx wrangler deploy")


class Challenged(Exception):
    """Cloudflare blocked the request at the edge — it never reached Posh (see NOT-AUTH)."""
# The interstitial's stable markers. `cf-mitigated: challenge` is the authoritative signal;
# the body strings cover edges that render the page without setting the header.
_CHALLENGE_HINTS = ("just a moment", "__cf_chl", "cf-browser-verification", "cf_chl_opt",
                    "attention required", "enable javascript and cookies")


def is_auth_error(raw: str) -> bool:
    """True for Posh's 200-with-error-body auth rejection (see _AUTH_HINTS)."""
    try:
        err = json.loads(raw).get("error")
    except (ValueError, AttributeError):
        return False
    return bool(err) and any(k in (err.get("message") or "").lower() for k in _AUTH_HINTS)


def fetch_direct(when: str, sort: str, limit: int, token: str = None):
    """Direct request: anonymous first, then with POSH_TOKEN only if Posh demands a login."""
    try:
        headers, raw = fetch(BASE, when, sort, limit)
    except HTTPError as e:
        if e.code not in (401, 403) or not token:
            raise
    else:
        if not (token and is_auth_error(raw)):
            return headers, raw
    print("  posh: anonymous request refused -> retrying with POSH_TOKEN", file=sys.stderr)
    return fetch(BASE, when, sort, limit, token)


def is_cf_challenge(headers, body: str) -> bool:
    """True when Cloudflare challenged us at the edge (so the request never reached Posh)."""
    try:
        if (headers.get("cf-mitigated") or "").strip().lower() == "challenge":
            return True
    except AttributeError:  # headers may be None on some error paths
        pass
    return any(h in (body or "").lower() for h in _CHALLENGE_HINTS)


def degrade(out_path: str, footer_msg: str, detail: str = "") -> int:
    """Write an empty result and exit non-zero so run_digest files Posh under `failed`
    (→ digest footer flag). The LAST stderr line becomes the footer reason, so `footer_msg`
    is printed last and kept concise; `detail` (printed first) is for the run log only.
    Non-zero never blocks the digest — fetch_all catches each fetcher's failure per-source."""
    json.dump([], open(out_path, "w"))
    if detail:
        print(f"  posh detail: {detail}", file=sys.stderr)
    print(footer_msg, file=sys.stderr)
    return 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--when", default="This Month",
                    choices=["Today", "This Week", "This Month", "Right Now"])
    ap.add_argument("--sort", default="Trending")
    ap.add_argument("--days", type=int, default=10, help="post-filter window from today (LA)")
    ap.add_argument("--limit", type=int, default=150)
    ap.add_argument("-o", "--out", default="events_posh.json")
    args = ap.parse_args()

    token = os.environ.get("POSH_TOKEN")  # optional — see AUTH
    auth_msg = EXPIRED_MSG if token else LOGIN_MSG
    proxy = os.environ.get("POSH_PROXY_URL", PROXY_DEFAULT).strip()
    used_relay = False
    try:
        try:
            headers, raw = fetch_direct(args.when, args.sort, args.limit, token)
        except Challenged as direct:
            # Cloudflare blocked the direct request. Challenge detection runs BEFORE the 401/403
            # auth branch below — the challenge IS a 403, and reading it as auth is exactly the
            # bug that burned two pointless token re-captures (see NOT-AUTH). Retry through the
            # Worker relay (see RELAY), whose Cloudflare-network egress the bot wall may accept.
            if not proxy or not token:  # the relay authenticates callers by POSH_TOKEN
                return degrade(args.out, CHALLENGE_MSG, detail=f"direct: {direct}")
            print("  posh: direct fetch challenged by Cloudflare -> retrying via Worker relay",
                  file=sys.stderr)
            used_relay = True
            try:
                headers, raw = fetch(proxy, args.when, args.sort, args.limit, token)
            except Challenged as relay:
                return degrade(args.out, RELAY_CHALLENGED_MSG,
                               detail=f"direct: {direct} | relay: {relay}")
    except HTTPError as e:
        body = getattr(e, "_body", "")
        relay_state = (e.headers.get("x-posh-relay") or "") if e.headers else ""
        if relay_state in ("auth-mismatch", "disabled"):  # the RELAY refused us, not Posh
            return degrade(args.out, RELAY_SECRET_MSG, detail=f"relay {e.code}: {body[:160]}")
        if used_relay and not relay_state:  # relay error without the marker = pre-route build
            return degrade(args.out, RELAY_MISSING_MSG,
                           detail=f"relay HTTP {e.code} without x-posh-relay marker: {body[:160]}")
        if e.code in (401, 403):
            return degrade(args.out, auth_msg, detail=f"auth {e.code}: {body[:200]}")
        return degrade(args.out, f"Posh fetch failed: HTTP {e.code}", detail=body[:200])
    except Exception as e:  # noqa: BLE001  — network/parse/etc: a coverage gap, not a block
        return degrade(args.out, f"Posh fetch failed: {str(e).splitlines()[0][:120]}")

    try:
        data = json.loads(raw)
    except ValueError:
        return degrade(args.out, "Posh returned non-JSON (see run log for the body)",
                       detail=f"unparseable: {raw[:200]!r}")

    if isinstance(data, dict) and data.get("error"):
        msg = (data["error"].get("message") or "").strip()
        if is_auth_error(raw):  # auth error returned 200-with-body
            return degrade(args.out, auth_msg, detail=f"tRPC error: {msg[:160]}")
        return degrade(args.out, f"Posh API error: {msg[:120]}")

    events = data.get("result", {}).get("data", {}).get("events", [])
    lo = datetime.now(LA).date()
    hi = lo + timedelta(days=args.days)
    out, seen = [], set()
    for ev in events:
        n = normalize(ev)
        if not n["date"]:
            continue
        d = datetime.strptime(n["date"], "%Y-%m-%d").date()
        if not (lo <= d <= hi) or n["id"] in seen:
            continue
        seen.add(n["id"])
        out.append(n)

    out.sort(key=lambda e: (e["date"], e["start"] or ""))
    json.dump(out, open(args.out, "w"), indent=2)
    ah = sum(1 for e in out if e["afterhours_flag"])
    print(f"Wrote {len(out)} Posh events ({ah} afterhours) -> {args.out} "
          f"[{args.when}/{args.sort}, {len(events)} fetched]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
