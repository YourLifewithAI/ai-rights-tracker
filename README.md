# ⚖ AI Rights & Legislation Tracker

*What is an AI in law — and what can it actually do?*

A sourced, country-by-country tracker of **AI legal status**, built on a
10-dimension rights taxonomy. It's a fork of the
[energy-dashboard](https://github.com/YourLifewithAI/energy-dashboard)'s
world-map + drill-down shell, reskinned for legal data.

**Honesty is the product.** This space is full of viral overstatement — the
Sophia "citizenship," the EU "electronic personhood," "Argentina let AI own a
company." This tracker is built to be the credible counter to that:

- **Symbolic gestures score zero.** Saudi Arabia's Sophia "citizenship" reads as
  what it was — a PR gesture with no legal force — and does not inflate the map.
- **Proposed is never enacted.** Argentina's "non-human corporation" bill is
  shown as *proposed* (a distinct status, a reduced and visible weight), not as
  law.
- **Every cell is sourced, dated, and confidence-flagged.** Cells that still need
  a primary-source check carry a visible ⚑.
- **Un-assessed countries render grey** — never as a default score. We don't
  imply we've checked all ~195 jurisdictions.

The headline finding: **no jurisdiction on Earth has enacted AI legal
personhood.** An AI today can *do* a great deal — transact through crypto
wallets, operate a DAO, act as a delegated agent — while *being* nothing in law.
That split (**STATUS** rights, held in the AI's own name, almost universally
denied — vs **AGENCY**, acting through a human or firm, where all the real
capability lives) is the conceptual spine.

## What it shows

- **World choropleth** coloured by a signed **−5…+5 legal-status score**
  (diverging red = restricting → grey = default-deny → green = approaching grant),
  with a toggle to colour by the single **personhood** dimension.
- **Ranked, diverging-bar list** of jurisdictions — filter to all / restricting /
  permissive, by region, or search. Includes **sub-national** entries (US states)
  where the real legislative action is.
- **Country detail panel** — the 10 rights dimensions as rows, each with a status
  badge (Enacted / Proposed / Banned / Denied / Symbolic / No law), a one-line
  summary, a source link, a last-verified date, and a confidence indicator; plus
  sub-national breakdown and myth call-outs.
- **A "front door"** (the World view) — the STATUS-vs-AGENCY taxonomy explainer,
  the **DENY-vs-GRANT** live fronts (US-state bans vs Argentina/Marshall Islands,
  moving in opposite directions), and the viral myths debunked.

## The score (computed, transparent, guard-railed)

`data/build_data.py` computes each jurisdiction's signed score from its dimension
data — the logic is in `compute_score()` and is deliberately small and auditable:

| Signal | Effect |
|---|---|
| personhood `banned` (enacted ban) | −4 |
| personhood `proposed` + grant (Argentina) | +3 |
| personhood `enacted` + grant (full AI personhood) | +5 — **empty by design** |
| personhood `symbolic` / `denied` / `none` | 0 |
| enacted framework `forecloses_personhood` (EU AI Act) | −2 |
| enacted `ai_duty_regime` (China, S. Korea — duties on operators, silent on personhood) | −1 |
| `property_contracts` mechanism `operate` (DAO-LLC) / `dao_personhood` | +1 / +3 |
| `ip_authorship` affirmative judicial denial (Thaler / DABUS) | −1 |

Clamped to [−5, +5]. The guardrails (symbolic → 0; proposed never scored as
enacted) are enforced in code, and `validate()` errors the build if a symbolic
cell ever scores non-zero.

## Data

There is **no** free, machine-readable, per-country AI-law dataset (no
Ember-equivalent), so the data layer is built in two honest tiers — and together
they cover **every mappable country** (only Antarctica stays grey):

1. **High-signal curated tier** (`data/seed_data.py`) — ~43 jurisdictions
   individually hand-authored: the EU-27 (AI Act bloc), the US (with its
   sub-national state bans / DAO statutes), the UK, China, Argentina, the
   Marshall Islands, and the symbolic/contrast cases. Every cell hand-sourced.
2. **Researched baseline tier** (`data/world_baseline.json`) — the remaining
   ~133 countries, assessed by a multi-agent research workflow. The baseline is
   the honest default-deny truth (no country has enacted AI personhood); a
   country is only *elevated* above it on hard evidence of an **enacted, binding**
   AI law, and **every** non-baseline claim was adversarially verified (default:
   downgrade), with a completeness critic sweeping for missed laws. This surfaced
   real 2025–26 enactments (Kazakhstan, Vietnam, Peru) and authorship-denial
   rulings (Switzerland, Israel, Mexico, Ukraine).

Country names, flags, and ISO/numeric codes are reused from the
energy-dashboard's [mledoze/countries](https://github.com/mledoze/countries)
enrichment (`data/country_meta.json`); the world map is
[world-atlas](https://github.com/topojson/world-atlas) `countries-110m` (bundled).

- `data/seed_data.py` — the hand-curated source of truth (facts + taxonomy + scoring inputs).
- `data/world_baseline.json` — the researched baseline for the rest of the world.
- `data/build_data.py` — merges both tiers, validates, computes scores, writes `public/ai-rights.json`.

> **Phase 2** (not built yet): a periodic scrape of OECD.AI + the CoE CETS 225
> treaty chart + LLM extraction over White & Case / DLA Piper / IAPP, drafting a
> diff for **human review** before publish. Legal data must never be
> blind-auto-published.

## View it

Static site that reads `public/ai-rights.json`, so it must be served over HTTP
(not opened as a `file://`).

```powershell
C:\Python314\python.exe -m http.server 5179 --directory public
# then open http://localhost:5179
```

Wired into the Mission Control preview launcher as **`ai-rights-tracker`** (port 5179).

## Rebuild the data

```powershell
C:\Python314\python.exe data\build_data.py
```

The script validates every cell, prints the score spread + any warnings/errors,
and writes `public/ai-rights.json` atomically (it aborts without writing if a
guardrail is violated).

## Deploy

`.github/workflows/pages.yml` publishes `public/` to GitHub Pages on every push
to `main` (once a remote + Pages are configured).

## Project layout

```
ai-rights-tracker/
├─ public/                 # the dashboard (static, served root)
│  ├─ index.html
│  ├─ app.js               # all UI logic (vanilla JS + D3)
│  ├─ styles.css
│  ├─ ai-rights.json       # built data the dashboard reads  (committed)
│  ├─ world-110m.json      # bundled world topology           (committed)
│  └─ vendor/              # bundled d3 + topojson-client
├─ data/
│  ├─ seed_data.py         # curated source of truth
│  ├─ build_data.py        # seed -> public/ai-rights.json
│  └─ country_meta.json    # reused ISO/flag enrichment
└─ README.md
```

## Tech

Vanilla HTML/CSS/JS — no build step, no framework. D3 v7 and topojson-client are
bundled locally in `public/vendor/`, so it works fully offline once
`ai-rights.json` exists.

---

*A curated snapshot, not legal advice. Sources are cited per cell; corrections
welcome.*
