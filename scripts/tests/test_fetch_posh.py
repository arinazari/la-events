"""Posh fetcher: anonymous-first auth ladder + buyable-tier pricing."""

import io
import json
import sys
from pathlib import Path
from urllib.error import HTTPError

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fetch_posh as P  # noqa: E402

FEED = json.dumps({"result": {"data": {"events": []}}})
AUTH_ERR = json.dumps({"error": {"message": "Error authenticating.", "code": -32001}})


def _stub(monkeypatch, anon, authed=FEED):
    """fetch() stand-in; records (base, token) per call. A value may be a body or an exception."""
    calls = []

    def fake(base, when, sort, limit, token=None):
        calls.append((base, token))
        r = authed if token else anon
        if isinstance(r, Exception):
            raise r
        return {}, r
    monkeypatch.setattr(P, "fetch", fake)
    return calls


def _run(monkeypatch, tmp_path, token):
    monkeypatch.setattr(sys, "argv", ["fetch_posh.py", "-o", str(tmp_path / "o.json")])
    if token:
        monkeypatch.setenv("POSH_TOKEN", token)
    else:
        monkeypatch.delenv("POSH_TOKEN", raising=False)
    return P.main()


@pytest.mark.parametrize("token", [None, "expired.jwt.here"])
def test_anonymous_first_token_never_sent(monkeypatch, tmp_path, token):
    calls = _stub(monkeypatch, anon=FEED, authed=AUTH_ERR)
    assert _run(monkeypatch, tmp_path, token) == 0
    assert calls == [(P.BASE, None)]


@pytest.mark.parametrize("refusal", [AUTH_ERR, HTTPError("u", 401, "no", {}, io.BytesIO())])
def test_token_used_when_login_required(monkeypatch, tmp_path, refusal):
    calls = _stub(monkeypatch, anon=refusal)
    assert _run(monkeypatch, tmp_path, "good") == 0
    assert calls == [(P.BASE, None), (P.BASE, "good")]


@pytest.mark.parametrize("token,msg", [(None, P.LOGIN_MSG), ("old", P.EXPIRED_MSG)])
def test_auth_failure_reason_is_last_stderr_line(monkeypatch, tmp_path, capsys, token, msg):
    _stub(monkeypatch, anon=AUTH_ERR, authed=AUTH_ERR)
    assert _run(monkeypatch, tmp_path, token) == 2
    assert capsys.readouterr().err.strip().splitlines()[-1] == msg


def test_challenge_without_token_skips_relay(monkeypatch, tmp_path, capsys):
    calls = _stub(monkeypatch, anon=P.Challenged("x"))
    assert _run(monkeypatch, tmp_path, None) == 2
    assert calls == [(P.BASE, None)]
    assert capsys.readouterr().err.strip().splitlines()[-1] == P.CHALLENGE_MSG


def test_challenge_with_token_uses_relay(monkeypatch, tmp_path):
    monkeypatch.delenv("POSH_PROXY_URL", raising=False)
    calls = _stub(monkeypatch, anon=P.Challenged("x"))
    assert _run(monkeypatch, tmp_path, "good") == 0
    assert calls == [(P.BASE, None), (P.PROXY_DEFAULT, "good")]


def test_min_price_counts_only_buyable_tiers():
    gone_free = {"price": 0, "isAvailable": False}
    ga = {"price": 25, "isAvailable": True}
    assert P.min_price([gone_free, ga]) == "$25"
    assert P.min_price([{"price": 0, "isAvailable": True}, ga]) == "free"
    assert P.min_price([{"price": 5, "closed": True}, {"price": 9, "isHidden": True}, ga]) == "$25"
    assert P.min_price([gone_free]) is None          # sold out: no price rather than "free"
    assert P.min_price([{"price": 12}]) == "$12"     # flags absent: treated as buyable
