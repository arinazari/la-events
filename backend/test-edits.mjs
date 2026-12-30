/**
 * Node tests for the Worker's pure edit helpers — the YAML self-edit functions that commit a
 * profile's files. Run: `cd backend && npm i && node test-edits.mjs` (needs the `yaml` dep).
 * No network, no Anthropic, no GitHub — just the structured-patch -> YAML round-trips.
 */
import assert from "node:assert";
import { readFileSync } from "node:fs";
import { parse as yamlParse, parseDocument } from "yaml";
import {
  applyDigestPatchDoc, newDigestDoc, applyProfilePatchDoc, applyPatchDoc, buildSystem, profileHash,
  accumulateSSE, foldReaction, foldFeedback, buildTools, textOf,
} from "./concierge-worker.js";

let passed = 0;
const ok = (name) => { console.log("ok  " + name); passed++; };

/* ---- digest FORMAT edits (the new tool) ---- */
{
  const doc = newDigestDoc("Lori");
  const touched = applyDigestPatchDoc(doc, {
    length: "brief", group_by: "neighborhood", max_picks_per_day: 5,
    set_sections: ["dont_miss", "day_by_day"], add_emphasis: ["lead with live music"],
    add_tone: ["drier, less hype"], summary: "tighten it up",
  });
  const out = yamlParse(String(doc));
  assert.equal(out.length, "brief");
  assert.equal(out.group_by, "neighborhood");
  assert.equal(out.max_picks_per_day, 5);
  assert.deepEqual(out.sections, ["dont_miss", "day_by_day"]);
  assert.deepEqual(out.emphasis, ["lead with live music"]);
  assert.deepEqual(out.tone, ["drier, less hype"]);
  assert.ok(touched.length >= 6);
  ok("digest: fresh doc applies every field");
}
{
  const doc = newDigestDoc("X");
  applyDigestPatchDoc(doc, { max_picks_per_day: 8 });
  assert.equal(yamlParse(String(doc)).max_picks_per_day, 8);
  applyDigestPatchDoc(doc, { max_picks_per_day: 0 });          // 0 clears the cap -> null
  assert.equal(yamlParse(String(doc)).max_picks_per_day, null);
  ok("digest: max_picks_per_day 0 clears the cap to null");
}
{
  const doc = newDigestDoc("X");
  applyDigestPatchDoc(doc, { add_emphasis: ["a", "b"] });
  applyDigestPatchDoc(doc, { add_emphasis: ["a", "c"] });       // dedupe
  assert.deepEqual(yamlParse(String(doc)).emphasis, ["a", "b", "c"]);
  applyDigestPatchDoc(doc, { remove_lines: ["b"] });
  assert.deepEqual(yamlParse(String(doc)).emphasis, ["a", "c"]);
  ok("digest: add dedupes, remove_lines drops an entry");
}
{
  const doc = newDigestDoc("X");
  assert.deepEqual(applyDigestPatchDoc(doc, { summary: "no-op" }), []);   // nothing actionable
  assert.deepEqual(applyDigestPatchDoc(doc, { length: "loud" }), []);     // invalid enum ignored
  ok("digest: no-op / invalid values touch nothing");
}
{
  // Editing an EXISTING digest.yaml (the repo's root) preserves its comments + untouched keys.
  const text = readFileSync(new URL("../digest.yaml", import.meta.url), "utf8");
  const doc = parseDocument(text);
  applyDigestPatchDoc(doc, { length: "detailed" });
  const s = String(doc);
  assert.ok(s.includes("#"), "comments survive the round-trip");
  assert.equal(yamlParse(s).length, "detailed");
  // untouched keys survive verbatim — compare against the file's own pre-edit value,
  // not a hardcoded list (the root digest.yaml grows sections over time)
  assert.deepEqual(yamlParse(s).sections, yamlParse(text).sections);
  ok("digest: editing the real root file preserves comments + untouched keys");
}

/* ---- existing tools still behave (regression guard for the dispatch refactor) ---- */
{
  const doc = parseDocument("categories:\n  high: [a]\nartists_tracked: [Foo]\n");
  applyPatchDoc(doc, { add_artists: ["Bar"], summary: "track Bar" }, "2026-06-24");
  const out = yamlParse(String(doc));
  assert.ok(out.artists_tracked.includes("Bar"));
  assert.ok((out.feedback || []).some((l) => /track Bar/.test(l)));
  ok("taste: add_artists + feedback trail still works");
}
{
  // The FYI list is its own key: adding creates it (not artists_tracked — no ranking boost),
  // de-dupes case-insensitively, and both remove_fyi_artists and remove_lines can drop entries.
  const doc = parseDocument("categories:\n  high: [a]\nartists_tracked: [Foo]\n");
  applyPatchDoc(doc, { add_fyi_artists: ["Erykah Badu", "Sade"], summary: "fyi" }, "2026-09-27");
  applyPatchDoc(doc, { add_fyi_artists: ["erykah badu", "Jon Batiste"], summary: "fyi" }, "2026-09-27");
  let out = yamlParse(String(doc));
  assert.deepEqual(out.fyi_artists, ["Erykah Badu", "Sade", "Jon Batiste"]);
  assert.deepEqual(out.artists_tracked, ["Foo"]);
  applyPatchDoc(doc, { remove_fyi_artists: ["sade"], summary: "fyi" }, "2026-09-27");
  applyPatchDoc(doc, { remove_lines: ["Jon Batiste"], summary: "fyi" }, "2026-09-27");
  out = yamlParse(String(doc));
  assert.deepEqual(out.fyi_artists, ["Erykah Badu"]);
  ok("taste: fyi_artists add (dedupe) + remove_fyi_artists + remove_lines");
}
{
  const s = buildSystem({ events: [], dining: [], config: { taste: { categories: {}, fyi_artists: ["Erykah Badu"] } } },
                        { canEdit: true, profileName: "Ari" });
  assert.ok(/FYI list[^\n]*Erykah Badu/.test(s), "taste block shows the FYI list");
  assert.ok(/add_fyi_artists/.test(s), "edit persona explains track vs FYI");
  ok("system prompt carries the FYI list + the track-vs-FYI distinction");
}
{
  const doc = parseDocument("home:\n  neighborhood: Silver Lake\n");
  const touched = applyProfilePatchDoc(doc, { home: { neighborhood: "Glendale", coords: [34.14, -118.25] } }, {});
  const out = yamlParse(String(doc));
  assert.equal(out.home.neighborhood, "Glendale");
  assert.deepEqual(out.home.coords, [34.14, -118.25]);
  assert.ok(touched.includes("home"));
  ok("profile: home edit still works");
}

/* ---- system prompt advertises the new capabilities ---- */
{
  const s0 = buildSystem(null);
  assert.ok(/plan_with_friends/.test(s0), "persona mentions plan_with_friends");
  const sEdit = buildSystem({ events: [], dining: [], profile: { name: "Lori" } }, { canEdit: true, profileName: "Lori" });
  assert.ok(/propose_digest_change/.test(sEdit), "edit persona mentions propose_digest_change");
  assert.ok(/TOKEN-COST/.test(sEdit), "edit persona carries the token-cost guardrail");
  ok("system prompt advertises group planning + digest editing + the guardrail");
}

/* ---- hash parity with Python/build_profiles (salt + lowercasing) ---- */
{
  assert.equal(await profileHash("ari", "la-events/v1:"), "1d8a45fa37024d33");
  assert.equal(await profileHash("ARI", "la-events/v1:"), await profileHash("ari", "la-events/v1:"));
  ok("profileHash matches the Python/page hashing");
}

/* ---- SSE accumulation (the streaming Anthropic call folds back to one response) ---- */
const sseStream = (text, chunkAt) => new ReadableStream({
  start(c) {
    const enc = new TextEncoder();
    if (chunkAt) { c.enqueue(enc.encode(text.slice(0, chunkAt))); c.enqueue(enc.encode(text.slice(chunkAt))); }
    else c.enqueue(enc.encode(text));
    c.close();
  },
});
const SSE_OK = [
  "event: message_start",
  'data: {"type":"message_start","message":{"model":"claude-sonnet-4-6","usage":{"input_tokens":10}}}',
  "",
  'data: {"type":"content_block_start","index":0,"content_block":{"type":"thinking","thinking":"","signature":""}}',
  'data: {"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":"hm"}}',
  'data: {"type":"content_block_delta","index":0,"delta":{"type":"signature_delta","signature":"SIG"}}',
  'data: {"type":"content_block_stop","index":0}',
  'data: {"type":"content_block_start","index":1,"content_block":{"type":"text","text":""}}',
  'data: {"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"Go see "}}',
  'data: {"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"Kelela."}}',
  'data: {"type":"content_block_stop","index":1}',
  'data: {"type":"content_block_start","index":2,"content_block":{"type":"tool_use","id":"tu_1","name":"propose_taste_change","input":{}}}',
  'data: {"type":"content_block_delta","index":2,"delta":{"type":"input_json_delta","partial_json":"{\\"summary\\":"}}',
  'data: {"type":"content_block_delta","index":2,"delta":{"type":"input_json_delta","partial_json":"\\"more techno\\"}"}}',
  'data: {"type":"content_block_stop","index":2}',
  'data: {"type":"message_delta","delta":{"stop_reason":"tool_use"},"usage":{"output_tokens":5}}',
  'data: {"type":"message_stop"}',
].join("\n") + "\n";
{
  const out = await accumulateSSE(sseStream(SSE_OK));
  assert.equal(out.stop_reason, "tool_use");
  assert.equal(out.model, "claude-sonnet-4-6");
  assert.equal(out.content[0].thinking, "hm");
  assert.equal(out.content[0].signature, "SIG", "thinking signature survives (pause_turn re-send needs it)");
  assert.equal(out.content[1].text, "Go see Kelela.");
  assert.deepEqual(out.content[2].input, { summary: "more techno" }, "tool input JSON reassembled");
  ok("sse: full stream folds back to the non-streaming shape");
}
{
  // Chunk boundary mid-line (network chunks don't respect SSE framing).
  const out = await accumulateSSE(sseStream(SSE_OK, SSE_OK.indexOf("Kelela") + 3));
  assert.equal(out.content[1].text, "Go see Kelela.");
  ok("sse: survives a chunk split mid-line");
}
{
  // A mid-stream error event throws with the API's real reason.
  const errStream = sseStream('data: {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}\n');
  await assert.rejects(() => accumulateSSE(errStream), /Overloaded/);
  ok("sse: mid-stream error event throws with the reason");
}
{
  // A cleanly-closed stream with no message_stop is TRUNCATED — must throw, never be served
  // as a complete reply (or commit a tool patch whose input never finished).
  const cut = SSE_OK.replace('data: {"type":"message_stop"}\n', "");
  await assert.rejects(() => accumulateSSE(sseStream(cut)), /truncated/);
  ok("sse: truncated stream (no message_stop) throws instead of passing as complete");
}
{
  // onEvent tap: the browser-streaming path reads text deltas live off the same accumulation —
  // and a throwing tap must never corrupt the fold (it's wrapped per event).
  const seen = [];
  const out = await accumulateSSE(sseStream(SSE_OK), (ev) => {
    if (ev.type === "content_block_delta" && ev.delta.type === "text_delta") seen.push(ev.delta.text);
    if (ev.type === "message_start") throw new Error("tap failure");
  });
  assert.deepEqual(seen, ["Go see ", "Kelela."], "text deltas tapped in order");
  assert.equal(out.model, "claude-sonnet-4-6", "message_start still folded despite the tap throwing on it");
  assert.equal(out.content[1].text, "Go see Kelela.");
  assert.equal(out.stop_reason, "tool_use");
  ok("sse: onEvent taps text deltas; a throwing tap never corrupts accumulation");
}
{
  // Signature deltas concatenate (must survive byte-exact for the pause_turn/tool-round echo),
  // a delta for an index that never got a start leaves no typeless fragment in content, and an
  // absurd index is ignored rather than creating a giant sparse array.
  const s = [
    'data: {"type":"content_block_start","index":0,"content_block":{"type":"thinking","thinking":"","signature":""}}',
    'data: {"type":"content_block_delta","index":0,"delta":{"type":"signature_delta","signature":"AA"}}',
    'data: {"type":"content_block_delta","index":0,"delta":{"type":"signature_delta","signature":"BB"}}',
    'data: {"type":"content_block_delta","index":7,"delta":{"type":"text_delta","text":"orphan"}}',
    'data: {"type":"content_block_delta","index":1000000000,"delta":{"type":"text_delta","text":"boom"}}',
    'data: {"type":"content_block_start","index":1,"content_block":{"type":"text","text":""}}',
    'data: {"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"hi"}}',
    'data: {"type":"message_delta","delta":{"stop_reason":"end_turn"}}',
    'data: {"type":"message_stop"}',
  ].join("\n") + "\n";
  const out = await accumulateSSE(sseStream(s));
  assert.equal(out.content[0].signature, "AABB");
  assert.deepEqual(out.content.map((b) => b.type), ["thinking", "text"], "orphan/absurd-index fragments dropped");
  assert.equal(out.content[1].text, "hi");
  ok("sse: signature accumulates, orphan + absurd-index fragments are dropped");
}

/* ---- stars: the pure reaction/feedback folds (POST /react) ---- */
{
  const rec = { ts: "2026-07-21", profile: "abc12345", name: "Lori", event_key: "aaaabbbbcccc", kind: "star", title: "X" };
  let r = foldReaction("", rec);
  assert.ok(r.changed && r.text.endsWith("\n"));
  assert.equal(JSON.parse(r.text.trim()).kind, "star");
  assert.equal(foldReaction(r.text, rec).changed, false);          // idempotent: same state -> no append
  const un = { ...rec, kind: "unstar" };
  r = foldReaction(r.text, un);
  assert.ok(r.changed);
  r = foldReaction(r.text, rec);                                    // flip back appends again (last-wins log)
  assert.ok(r.changed && r.text.trim().split("\n").length === 3);
  assert.ok(foldReaction(r.text, { ...rec, profile: "def45678" }).changed);   // another profile is independent
  const glued = foldReaction('{"profile":"zz","event_key":"aaaabbbbcccc","kind":"star"}', un);
  assert.ok(glued.text.includes("}\n{"));                          // missing trailing newline never merges lines
  ok("react: foldReaction is last-wins + idempotent per (profile, event)");
}
{
  const frec = { ts: "2026-07-21", kind: "loved", artists: ["Antal"], event_key: "aaaabbbbcccc" };
  let f = foldFeedback("", frec);
  assert.ok(f.changed);
  assert.equal(foldFeedback(f.text, frec).changed, false);         // append-once per (event, kind) — flapping can't stack
  assert.ok(foldFeedback(f.text, { ...frec, kind: "hide" }).changed);   // a different kind still lands
  assert.equal(foldFeedback("not json\n" + f.text, frec).changed, false);  // junk lines tolerated
  ok("react: foldFeedback appends once per (event, kind)");
}

/* ---- chat tool list: advisor rules ---- */
{
  const names = (tools) => tools.map((t) => t.name);
  const sonnet = buildTools({ advisorModel: "claude-opus-5-6", execModel: "claude-sonnet-5-6", canEdit: false });
  const adv = sonnet.find((t) => t.name === "advisor");
  assert.ok(adv, "Sonnet executor gets the Opus advisor");
  assert.equal(adv.model, "claude-opus-5-6");
  assert.equal(adv.max_uses, 1);                                    // one consult per API call
  assert.deepEqual(adv.caching, { type: "ephemeral" });             // advisor prompt cached
  assert.deepEqual(names(sonnet), ["advisor", "plan_with_friends"]);
  const opus = buildTools({ advisorModel: "claude-opus-5-6", execModel: "claude-opus-5-6", canEdit: true });
  assert.ok(!names(opus).includes("advisor"), "Opus executor never consults itself");
  assert.equal(opus.length, 4);                                     // plan + taste/profile/digest edits
  const off = buildTools({ advisorModel: "", execModel: "claude-sonnet-5-6", canEdit: false });
  assert.deepEqual(names(off), ["plan_with_friends"]);             // ADVISOR_MODEL="" disables it
  ok("tools: advisor capped + cached, skipped for an Opus executor or when disabled");
}

/* ---- reply text: a refusal never leaks a fragment ---- */
{
  const content = [{ type: "thinking", thinking: "" }, { type: "text", text: "Go to" }];
  assert.equal(textOf({ stop_reason: "end_turn", content }), "Go to");
  assert.match(textOf({ stop_reason: "refusal", content }), /declined/);
  assert.match(textOf({ stop_reason: "refusal", content: [] }), /declined/);
  ok("reply: refusal yields an honest line, not a fragment");
}

console.log(`\nall ${passed} worker edit tests passed`);
