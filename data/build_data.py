# -*- coding: utf-8 -*-
"""
build_data.py — compile the curated seed into public/ai-rights.json.

Reads:
  - seed_data.py        (the human-curated facts)
  - data/country_meta.json  (name / iso2 / ccn3 / flag / continent / region,
                             reused from the energy-dashboard's mledoze enrichment)

Writes:
  - public/ai-rights.json   (what the dashboard fetches)

The score is COMPUTED here, transparently, with the honesty guardrails enforced
in code: symbolic -> 0, proposed never scored as enacted.
"""
import io
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import seed_data as S  # noqa: E402

COUNTRY_META_PATH = os.path.join(HERE, "country_meta.json")
OUT_PATH = os.path.join(ROOT, "public", "ai-rights.json")

# Metadata for jurisdictions absent from the Ember-derived country file
# (Marshall Islands isn't in Ember's electricity dataset).
MANUAL_META = {
    "MHL": {"iso3": "MHL", "name": "Marshall Islands", "iso2": "MH",
            "ccn3": "584", "flag": "🇲🇭", "continent": "Oceania",
            "region": "Oceania", "subregion": "Micronesia"},
}

# Sub-national score hints -> signed score (kept tiny & explicit).
SUBNATIONAL_SCORE = {"ban": -4, "operate": 1, "dao_personhood": 3}

# property_contracts mechanism -> score bonus (a human-controlled AI can
# *operate* a vehicle; a DAO-personhood regime is a stronger, "approaching" signal).
MECH_BONUS = {"operate": 1, "dao_personhood": 3}

# Enacted-framework penalty on the personhood axis:
#   forecloses_personhood -> -2  (the framework explicitly rejects AI personhood: EU AI Act)
#   ai_duty_regime        -> -1  (enacted AI rules pin duties on human operators but don't
#                                 address personhood: China, South Korea — default-deny edge)
FRAMEWORK_PENALTY = {"forecloses_personhood": -2, "ai_duty_regime": -1}


# --------------------------------------------------------------------------- #
# Scoring — the signed -5..+5 legal-status axis.                              #
#                                                                             #
#   base (from the personhood dimension):                                     #
#       banned                 -> -4   (enacted statutory ban)                 #
#       proposed + grant       -> +3   (approaching grant, e.g. Argentina)     #
#       enacted  + grant       -> +5   (full AI personhood — empty by design)  #
#       denied / none / symbolic -> 0  (symbolic guardrail: never inflates)    #
#   framework penalty (enacted): forecloses_personhood -2, ai_duty_regime -1   #
#   + mechanism bonus from property_contracts: operate +1, dao_personhood +3   #
#   - 1  if ip_authorship is an affirmative judicial DENIAL (Thaler/DABUS)     #
#   clamped to [-5, +5].                                                       #
# --------------------------------------------------------------------------- #
def compute_score(j):
    dims = j["dimensions"]
    p = dims["personhood"]
    st, dr = p["status"], p.get("direction")

    if st == "banned":
        base = -4
    elif st == "proposed" and dr == "grant":
        base = 3
    elif st == "enacted" and dr == "grant":
        base = 5
    else:                       # denied / none / symbolic
        base = 0

    fw = FRAMEWORK_PENALTY.get(j.get("framework"), 0)
    mech = MECH_BONUS.get((dims.get("property_contracts") or {}).get("mechanism"), 0)
    ip_denied = -1 if (dims.get("ip_authorship") or {}).get("status") == "denied" else 0

    raw = base + fw + mech + ip_denied
    return max(-5, min(5, raw))


def band_for(score):
    for b in S.SCORE_BANDS:
        if b["min"] <= score <= b["max"]:
            return b
    return S.SCORE_BANDS[1]


# --------------------------------------------------------------------------- #
# Baseline world coverage — the curated high-signal seed (seed_data.py) covers #
# the jurisdictions with real signal; data/world_baseline.json (built by the   #
# research workflow) carries the honest default-deny assessment for the rest   #
# of the world's mappable countries. Each baseline country = the universal     #
# global_defaults + its assessed personhood / framework / (rare) IP or DAO     #
# mechanism, every cell sourced + dated + confidence-flagged.                  #
# --------------------------------------------------------------------------- #
WORLD_BASELINE_PATH = os.path.join(HERE, "world_baseline.json")


def _bcell(status, summary, url, title, conf, verify=False, direction=None, mechanism=None):
    c = {"status": status, "summary": summary, "source_title": title, "source_url": url,
         "last_verified": S.TODAY, "confidence": conf, "verify": bool(verify)}
    if direction:
        c["direction"] = direction
    if mechanism:
        c["mechanism"] = mechanism
    return c


def baseline_to_juris(a):
    """Turn one workflow assessment into a seed-shaped jurisdiction."""
    dims = S.global_defaults()
    conf = a.get("confidence", "low")
    src_url = a.get("source_url")
    src_title = a.get("source_title")
    verify = a.get("verify", False)

    dims["personhood"] = _bcell(
        a.get("personhood_status") or "none",
        a.get("personhood_summary") or "No AI legal personhood; an AI is treated as a tool, not a legal person.",
        src_url, src_title, conf, verify=verify,
        direction=a.get("personhood_direction") or "deny")

    if a.get("ip_status") in ("denied", "enacted"):
        dims["ip_authorship"] = _bcell(
            a["ip_status"], a.get("ip_summary") or dims["ip_authorship"]["summary"],
            a.get("ip_source_url") or src_url, src_title, conf, verify=verify)

    if a.get("property_mechanism") in ("operate", "dao_personhood"):
        dims["property_contracts"] = _bcell(
            "enacted", dims["property_contracts"]["summary"], src_url, src_title, conf,
            verify=verify, mechanism=a["property_mechanism"])

    fw = a.get("framework")
    if fw == "none":
        fw = None
    return {
        "iso3": a["iso3"],
        "headline": a.get("headline") or "No AI legal personhood; default-deny (no AI-specific status law).",
        "framework": fw,
        "confidence": conf,
        "dimensions": dims,
        "_baseline": True,
    }


def load_all_jurisdictions():
    """High-signal seed first; then baseline-world entries for any iso3 not seeded."""
    seed_iso = {j["iso3"] for j in S.JURISDICTIONS}
    out = list(S.JURISDICTIONS)
    n_baseline = 0
    if os.path.exists(WORLD_BASELINE_PATH):
        with io.open(WORLD_BASELINE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        for a in data:
            if not a.get("iso3") or a["iso3"] in seed_iso:
                continue
            seed_iso.add(a["iso3"])
            out.append(baseline_to_juris(a))
            n_baseline += 1
    return out, n_baseline


# --------------------------------------------------------------------------- #
# Validation                                                                   #
# --------------------------------------------------------------------------- #
DIM_IDS = [d["id"] for d in S.DIMENSIONS]


def validate(j, meta_lookup, errors, warnings):
    iso3 = j["iso3"]
    # every dimension present, with a valid status
    for did in DIM_IDS:
        c = j["dimensions"].get(did)
        if c is None:
            errors.append(f"{iso3}: missing dimension '{did}'")
            continue
        if c["status"] not in S.STATUSES:
            errors.append(f"{iso3}: dim '{did}' has unknown status '{c['status']}'")
        if not c.get("summary"):
            errors.append(f"{iso3}: dim '{did}' has no summary")
        # a sourced project: every cell should carry a source. verify cells are
        # allowed to be rough, but we still surface a missing source (never suppress).
        if not c.get("source_url"):
            tag = " (verify cell — needs a primary source)" if c.get("verify") else ""
            warnings.append(f"{iso3}: dim '{did}' has no source_url{tag}")
    # metadata resolvable?
    if iso3 not in meta_lookup and iso3 not in MANUAL_META and not j.get("ccn3"):
        warnings.append(f"{iso3}: no country metadata found (won't render on map)")
    # personhood guardrail sanity
    p = j["dimensions"]["personhood"]
    if p["status"] == "symbolic" and compute_score(j) != 0:
        errors.append(f"{iso3}: symbolic personhood must score 0 (guardrail violated)")


# --------------------------------------------------------------------------- #
# Build                                                                        #
# --------------------------------------------------------------------------- #
def build():
    with io.open(COUNTRY_META_PATH, "r", encoding="utf-8") as f:
        country_meta = json.load(f)

    errors, warnings = [], []
    out_jurisdictions = []

    all_juris, n_baseline = load_all_jurisdictions()
    for j in all_juris:
        validate(j, country_meta, errors, warnings)

        iso3 = j["iso3"]
        meta = dict(country_meta.get(iso3) or MANUAL_META.get(iso3) or {})
        # seed-level manual overrides (name/flag/ccn3/continent) win
        for k in ("name", "flag", "ccn3", "continent"):
            if j.get(k) is not None:
                meta[k] = j[k]

        score = compute_score(j)
        band = band_for(score)

        # min-confidence rollup across cells (honest "weakest link")
        order = {"high": 3, "medium": 2, "low": 1}
        cell_conf = [c.get("confidence", "high") for c in j["dimensions"].values()]
        roll = min(cell_conf, key=lambda x: order.get(x, 2)) if cell_conf else "medium"
        any_verify = any(c.get("verify") for c in j["dimensions"].values())

        # sub-national children (e.g. US states)
        subs = []
        for s in j.get("subnational", []):
            ss = SUBNATIONAL_SCORE.get(s["score_hint"], 0)
            title, url = S.SRC.get(s.get("src"), (None, None))
            subs.append({
                "id": s["id"], "name": s["name"], "parent_iso3": iso3,
                "score": ss, "band": band_for(ss)["id"], "band_label": band_for(ss)["label"],
                "summary": s["summary"],
                "source_title": title, "source_url": url,
                "confidence": s.get("confidence", "medium"),
                "verify": s.get("verify", False),
            })

        out = {
            "iso3": iso3,
            "name": meta.get("name", iso3),
            "iso2": meta.get("iso2"),
            "ccn3": meta.get("ccn3"),
            "flag": meta.get("flag", "🏳️"),
            "continent": meta.get("continent"),
            "region": meta.get("region"),
            "mappable": bool(meta.get("ccn3")),
            "score": score,
            "band": band["id"],
            "band_label": band["label"],
            "headline": j["headline"],
            "confidence": j.get("confidence", roll),
            "rollup_confidence": roll,
            "needs_verification": any_verify,
            "framework": j.get("framework"),
            "dimensions": j["dimensions"],
        }
        if j.get("myth"):
            out["myth"] = j["myth"]
        if subs:
            out["subnational"] = subs
        out_jurisdictions.append(out)

    # rank by score ascending (most-restrictive first), then name
    out_jurisdictions.sort(key=lambda x: (x["score"], x["name"]))
    for i, j in enumerate(out_jurisdictions, 1):
        j["rank"] = i

    mappable = [j for j in out_jurisdictions if j["mappable"]]
    restricting = [j for j in out_jurisdictions if j["score"] < 0]
    permissive = [j for j in out_jurisdictions if j["score"] > 0]
    full_personhood = [j for j in out_jurisdictions if j["score"] >= 5]

    meta_block = {
        "title": "AI Rights & Legislation Tracker",
        "tagline": "What is an AI in law — and what can it actually do?",
        "as_of": S.TODAY,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "jurisdiction_count": len(out_jurisdictions),
        "mappable_count": len(mappable),
        "restricting_count": len(restricting),
        "permissive_count": len(permissive),
        "full_personhood_count": len(full_personhood),
        "dimensions": S.DIMENSIONS,
        "statuses": S.STATUSES,
        "score_bands": S.SCORE_BANDS,
        "sources": [{"key": k, "title": t, "url": u} for k, (t, u) in sorted(S.SRC.items())],
        "headline_insight": (
            "No jurisdiction on Earth has enacted AI legal personhood. An AI today can *do* a great "
            "deal — transact through crypto wallets, operate a DAO, act as a delegated agent — while "
            "*being* nothing in law. STATUS rights (held in the AI's own name) are near-universally "
            "absent or denied; AGENCY (acting through a human or firm) is where all the real capability lives."
        ),
        "notes": (
            f"Full-map coverage: {len(out_jurisdictions) - n_baseline} hand-curated high-signal jurisdictions plus "
            f"{n_baseline} researched via an AI workflow (every non-baseline claim adversarially verified). Every "
            "cell is sourced + dated + confidence-flagged. Symbolic gestures score 0; proposed is never scored as "
            "enacted; +5 (full AI personhood) is empty by design. Cells marked ⚑ still need a primary-source check. "
            "Only un-mappable areas (Antarctica) render grey. A curated snapshot, not legal advice."
        ),
        "baseline_count": n_baseline,
        "curated_count": len(out_jurisdictions) - n_baseline,
        "license": "Data CC BY 4.0 · sources cited per cell",
    }

    payload = {"meta": meta_block, "jurisdictions": out_jurisdictions}

    # report
    print(f"Jurisdictions: {len(out_jurisdictions)}  (mappable {len(mappable)}; "
          f"{len(out_jurisdictions) - n_baseline} curated + {n_baseline} baseline-world)")
    print(f"  restricting (<0): {len(restricting)}   permissive (>0): {len(permissive)}   "
          f"full personhood (+5): {len(full_personhood)}")
    # score histogram
    hist = {}
    for j in out_jurisdictions:
        hist[j["score"]] = hist.get(j["score"], 0) + 1
    print("  score histogram: " + "  ".join(
        f"{s:+d}:{hist[s]}" for s in sorted(hist)))
    # list only the non-zero (interesting) jurisdictions
    print("  non-zero jurisdictions:")
    for j in out_jurisdictions:
        if j["score"] == 0 and not j.get("subnational"):
            continue
        flag = " (needs-verify)" if j["needs_verification"] else ""
        sub = f"  [+{len(j['subnational'])} sub]" if j.get("subnational") else ""
        print(f"    {j['score']:+d}  {j['name']:<22} {j['band_label']}{sub}{flag}")

    if warnings:
        print(f"\n{len(warnings)} warning(s):")
        for w in warnings:
            print("  [warn] " + w)
    if errors:
        print(f"\n{len(errors)} ERROR(s):")
        for e in errors:
            print("  [ERR] " + e)
        print("\nAborted — fix errors before writing.")
        return 1

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    tmp = OUT_PATH + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(f"\nWrote {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(build())
