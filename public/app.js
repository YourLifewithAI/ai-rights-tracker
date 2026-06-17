/* AI Rights & Legislation Tracker — app logic
 * Reads ai-rights.json (built by data/build_data.py) and renders:
 *   - a world choropleth coloured by the signed −5…+5 legal-status score
 *     (diverging red→grey→green) or by the single personhood dimension
 *   - a ranked, diverging-bar list (filter: all / restricting / permissive,
 *     region, search), including sub-national entries (e.g. US states)
 *   - a detail panel: per-jurisdiction 10-dimension grid (each cell sourced +
 *     dated + confidence-flagged), myth call-outs, and sub-national breakdown
 *   - a World "front door": the STATUS-vs-AGENCY taxonomy explainer, the myth
 *     debunks, and the DENY-vs-GRANT live fronts
 *
 * Honesty guardrails (enforced upstream in the scoring code, surfaced here):
 *   symbolic gestures read 0; PROPOSED never shows as ENACTED; every cell shows
 *   its source, last-verified date and confidence; ⚑ marks cells still needing
 *   a primary-source check; un-assessed countries render grey, never as 0.
 */
"use strict";

const state = {
  mapColor: "score",     // "score" | "personhood"
  filter: "all",         // "all" | "restricting" | "permissive"
  region: "all",
  search: "",
  selected: "WORLD",     // iso3 (country or sub-national id) or "WORLD"
};

let DATA = null;
let JURIS = [];                 // country-level entities
let SUBS = [];                  // flattened sub-national entities
let ALL = [];                   // JURIS + SUBS (ranked list source)
let WORLD110 = null;
let DIMENSIONS = [];
let STATUSES = {};
let BANDS = [];
const BY_ISO3 = {};             // iso3 / sub id -> entity
const BY_NUM = {};              // parseInt(ccn3) -> country (map join)

const $ = (sel) => document.querySelector(sel);
const tooltip = () => document.getElementById("tooltip");

/* ----------------------------- helpers --------------------------------- */
function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
function signed(n) { return (n > 0 ? "+" : (n < 0 ? "−" : "±")) + Math.abs(n); }
function confDots(level) {
  const n = { high: 3, medium: 2, low: 1 }[level] || 2;
  let html = `<span class="conf conf-${esc(level)}" title="${esc(level)} confidence">`;
  for (let i = 1; i <= 3; i++) html += `<i class="${i <= n ? "on" : ""}"></i>`;
  return html + "</span>";
}
function statusBadge(st) {
  const s = STATUSES[st] || { label: st, tone: "zero" };
  return `<span class="badge tone-${esc(s.tone)}" title="${esc(s.desc || "")}">${esc(s.label)}</span>`;
}
function familyChip(fam) {
  const cls = fam === "STATUS" ? "fam-status" : fam === "AGENCY" ? "fam-agency" : "fam-hinge";
  return `<span class="fam ${cls}" title="${fam === "STATUS"
    ? "A right held in the AI's own name — almost universally absent/denied"
    : fam === "AGENCY" ? "Acting through a human or firm — where the real capability lives"
    : "The philosophical pivot: moral status / patienthood"}">${esc(fam)}</span>`;
}

/* diverging colour for a score in [-5,5]; null/undefined -> not assessed. */
const SCORE_INTERP = (typeof d3 !== "undefined")
  ? d3.interpolateRgbBasis(["#b23047", "#e0556c", "#5b6677", "#3f9d57", "#1f7d3a"])
  : null;
function scoreColor(score) {
  if (score == null || SCORE_INTERP == null) return "#1b2334";
  const t = (Math.max(-5, Math.min(5, score)) + 5) / 10; // -5..5 -> 0..1
  return SCORE_INTERP(t);
}
/* personhood-dimension colour (categorical, by status). */
const PERSONHOOD_COLOR = {
  banned: "#b23047", denied: "#d4574a", none: "#5b6677",
  symbolic: "#6b7c98", proposed: "#3f9d57", enacted: "#1f7d3a",
};
function personhoodColor(j) {
  const c = j && j.dimensions && j.dimensions.personhood;
  if (!c) return "#1b2334";
  return PERSONHOOD_COLOR[c.status] || "#5b6677";
}

/* ----------------------------- init ------------------------------------ */
async function init() {
  try {
    DATA = await fetch("ai-rights.json").then((r) => {
      if (!r.ok) throw new Error("ai-rights.json " + r.status);
      return r.json();
    });
  } catch (err) {
    document.body.innerHTML =
      '<div style="padding:40px;color:#e6edf6;font-family:sans-serif">' +
      "<h2>Could not load ai-rights.json</h2><p>Run <code>python data/build_data.py</code> " +
      "and serve the <code>public/</code> folder over http.</p><pre>" + esc(String(err)) + "</pre></div>";
    return;
  }

  DIMENSIONS = DATA.meta.dimensions;
  STATUSES = DATA.meta.statuses;
  BANDS = DATA.meta.score_bands;
  JURIS = DATA.jurisdictions;

  SUBS = [];
  JURIS.forEach((j) => {
    BY_ISO3[j.iso3] = j;
    if (j.ccn3) BY_NUM[parseInt(j.ccn3, 10)] = j;
    (j.subnational || []).forEach((s) => {
      const entity = Object.assign({}, s, { isSub: true, mappable: false });
      BY_ISO3[s.id] = entity;
      SUBS.push(entity);
    });
  });
  ALL = JURIS.concat(SUBS);

  try {
    WORLD110 = await fetch("world-110m.json").then((r) => (r.ok ? r.json() : null));
  } catch { WORLD110 = null; }

  buildHeader();
  buildControls();
  buildRegionOptions();
  renderAll();
  window.addEventListener("resize", debounce(renderMap, 200));
}

function debounce(fn, ms) {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

/* --------------------------- header / footer --------------------------- */
function buildHeader() {
  const m = DATA.meta;
  $("#subtitle").textContent =
    `${m.jurisdiction_count} jurisdictions assessed · sourced + dated · as of ${m.as_of}`;
  const hs = $("#headlineStat");
  $("#hsNum").textContent = m.full_personhood_count;
  hs.hidden = false;

  const srcCount = (m.sources || []).length;
  $("#footer").innerHTML =
    `<b>${esc(m.title)}</b> — ${esc(m.tagline)} · ${esc(m.notes)} ` +
    `<span class="foot-meta">${esc(m.license)} · ${srcCount} sources · built ${esc(m.generated_utc)}</span>`;
}

/* ----------------------------- controls -------------------------------- */
function buildControls() {
  segHandler("#filterToggle", "filter", "filter");
  segHandler("#mapColorToggle", "mapcolor", "mapColor");

  $("#regionSelect").addEventListener("change", (e) => {
    state.region = e.target.value;
    state.selected = "WORLD";
    renderAll();
  });
  $("#searchInput").addEventListener("input", debounce((e) => {
    state.search = e.target.value.trim().toLowerCase();
    renderBars();
    renderMap();
  }, 120));
}

function segHandler(sel, attr, key, render) {
  key = key || attr;
  render = render || renderAll;
  const root = $(sel);
  root.addEventListener("click", (e) => {
    const btn = e.target.closest("button");
    if (!btn) return;
    const val = btn.dataset[attr];
    if (val === undefined || String(state[key]) === val) return;
    state[key] = val;
    root.querySelectorAll("button").forEach((b) => b.classList.toggle("active", b === btn));
    render();
  });
}

function buildRegionOptions() {
  const regions = Array.from(new Set(JURIS.map((c) => c.continent).filter(Boolean))).sort();
  const sel = $("#regionSelect");
  sel.innerHTML =
    '<option value="all">All regions</option>' +
    regions.map((r) => `<option value="${esc(r)}">${esc(r)}</option>`).join("");
}

/* --------------------------- filtering --------------------------------- */
function matchesFilters(c, { includeSubs = true } = {}) {
  if (!includeSubs && c.isSub) return false;
  if (state.filter === "restricting" && !(c.score < 0)) return false;
  if (state.filter === "permissive" && !(c.score > 0)) return false;
  if (state.region !== "all") {
    // sub-nationals inherit their parent's region
    const region = c.isSub ? (BY_ISO3[c.parent_iso3] || {}).continent : c.continent;
    if (region !== state.region) return false;
  }
  if (state.search) {
    const hay = `${c.name} ${c.iso3 || ""} ${c.headline || ""}`.toLowerCase();
    if (!hay.includes(state.search)) return false;
  }
  return true;
}

// Ranked list: countries + sub-nationals, sorted by score asc (restricting first).
function filteredRanked() {
  return ALL.filter((c) => matchesFilters(c))
    .sort((a, b) => (a.score - b.score) || a.name.localeCompare(b.name));
}

// Map focus set: only mappable countries passing the (country-only) filters.
function mapFocusNums() {
  return new Set(
    JURIS.filter((c) => c.ccn3 && matchesFilters(c, { includeSubs: false }))
      .map((c) => parseInt(c.ccn3, 10))
  );
}

/* ----------------------------- render all ------------------------------ */
function renderAll() {
  $("#mapModeLabel").textContent =
    state.mapColor === "score" ? "· signed legal-status score" : "· personhood status";
  $("#scaleKey").style.visibility = state.mapColor === "score" ? "visible" : "hidden";
  renderMap();
  renderBars();
  renderDetail();
}

/* ------------------------------- map ----------------------------------- */
function renderMap() {
  const host = $("#map");
  if (!WORLD110 || typeof topojson === "undefined" || typeof d3 === "undefined") {
    host.innerHTML =
      '<p class="muted" style="padding:20px">World map unavailable (topology not loaded). ' +
      "The ranked list below has every assessed jurisdiction.</p>";
    $("#mapLegend").innerHTML = "";
    return;
  }
  const width = host.clientWidth || 720;
  const height = 360;
  host.innerHTML = "";

  const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${width} ${height}`);
  const features = topojson.feature(WORLD110, WORLD110.objects.countries).features;
  const projection = d3.geoNaturalEarth1().fitSize([width, height - 6], { type: "Sphere" });
  const path = d3.geoPath(projection);

  svg.append("path").attr("class", "sphere").attr("d", path({ type: "Sphere" }));

  const focus = mapFocusNums();
  const filtersActive = state.filter !== "all" || state.region !== "all" || !!state.search;

  svg.append("g").selectAll("path")
    .data(features).join("path")
    .attr("d", path)
    .attr("class", (d) => {
      const c = BY_NUM[parseInt(d.id, 10)];
      const inFocus = !filtersActive || focus.has(parseInt(d.id, 10));
      let cls = "country";
      if (!c) cls += " unassessed";
      else if (!inFocus) cls += " dim";
      if (c && c.iso3 === state.selected) cls += " selected";
      return cls;
    })
    .attr("fill", (d) => {
      const c = BY_NUM[parseInt(d.id, 10)];
      if (!c) return "#1b2334";
      const inFocus = !filtersActive || focus.has(parseInt(d.id, 10));
      if (!inFocus) return "#1b2334";
      return state.mapColor === "score" ? scoreColor(c.score) : personhoodColor(c);
    })
    .on("mousemove", (e, d) => {
      const c = BY_NUM[parseInt(d.id, 10)];
      if (c) showJurisTooltip(e, c);
      else showTooltip(e, `<div class="tt-title">${esc(d.properties.name)}</div><div class="tt-row muted">Not assessed in this seed</div>`);
    })
    .on("mouseleave", hideTooltip)
    .on("click", (e, d) => {
      const c = BY_NUM[parseInt(d.id, 10)];
      if (c) select(c.iso3);
    })
    .append("title")
    .text((d) => {
      const c = BY_NUM[parseInt(d.id, 10)];
      return c ? `${c.name}: ${signed(c.score)} (${c.band_label})`
               : `${d.properties.name}: not assessed`;
    });

  renderMapLegend();
}

function renderMapLegend() {
  const el = $("#mapLegend");
  if (state.mapColor === "score") {
    const stops = d3.range(0, 1.0001, 0.1).map((t) => SCORE_INTERP(t));
    el.innerHTML =
      `<span>−5 restricting</span>` +
      `<div class="grad" style="background:linear-gradient(90deg,${stops.join(",")})"></div>` +
      `<span>+5 personhood</span>` +
      `<span class="legend-sep"><span class="sw-unassessed"></span>Not assessed</span>`;
  } else {
    const order = ["banned", "denied", "none", "symbolic", "proposed", "enacted"];
    el.innerHTML = order.map((st) =>
      `<span class="legend-cat"><span class="sw" style="background:${PERSONHOOD_COLOR[st]}"></span>` +
      `${esc((STATUSES[st] || {}).label || st)}</span>`).join("") +
      `<span class="legend-cat"><span class="sw sw-unassessed"></span>Not assessed</span>`;
  }
}

/* ------------------------------- bars ---------------------------------- */
function renderBars() {
  const list = filteredRanked();
  const host = $("#bars");
  const empty = $("#barsEmpty");
  $("#barsTitle").textContent = state.mapColor === "personhood"
    ? "Jurisdictions ranked (personhood status)"
    : "Jurisdictions ranked by legal status";
  if (!list.length) { host.innerHTML = ""; empty.hidden = false; return; }
  empty.hidden = true;

  host.innerHTML = list.map((c) => {
    // diverging bar: centre = 0; negative grows left (red), positive right (green)
    const mag = Math.min(Math.abs(c.score), 5) / 5 * 50; // % of half-track
    const isNeg = c.score < 0, isZero = c.score === 0;
    const segStyle = isZero
      ? `left:calc(50% - 2px);width:4px;background:#5b6677`
      : isNeg
        ? `right:50%;width:${mag}%;background:${scoreColor(c.score)}`
        : `left:50%;width:${mag}%;background:${scoreColor(c.score)}`;
    const sel = c.iso3 === state.selected || c.id === state.selected ? " selected" : "";
    const key = c.isSub ? c.id : c.iso3;
    const subTag = c.isSub ? `<span class="sub-tag">state</span>` : "";
    const vflag = c.needs_verification || c.verify ? `<span class="vflag" title="A cell still needs a primary-source check">⚑</span>` : "";
    const aria = `${c.name}, score ${signed(c.score)}, ${c.band_label || c.band}`;
    return (
      `<div class="bar-row${sel}" role="button" tabindex="0" data-key="${esc(key)}" aria-label="${esc(aria)}">` +
        `<span class="bar-rank">${c.isSub ? "" : c.rank}</span>` +
        `<span class="bar-flag">${esc(c.isSub ? "🏛️" : (c.flag || "🏳️"))}</span>` +
        `<div class="bar-main">` +
          `<div class="bar-name">${esc(c.name)}${subTag}${vflag}</div>` +
          `<div class="bar-track"><div class="bar-mid"></div>` +
            `<div class="bar-seg" style="${segStyle}"></div></div>` +
        `</div>` +
        `<span class="bar-value tone-${c.score < 0 ? "neg" : c.score > 0 ? "pos" : "zero"}">` +
          `${signed(c.score)}</span>` +
      `</div>`
    );
  }).join("");

  host.querySelectorAll(".bar-row").forEach((row) => {
    const go = () => select(row.dataset.key);
    row.addEventListener("click", go);
    row.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); }
    });
    row.addEventListener("mousemove", (e) => {
      const c = BY_ISO3[row.dataset.key];
      if (c) showJurisTooltip(e, c);
    });
    row.addEventListener("mouseleave", hideTooltip);
  });
}

/* ------------------------------ detail --------------------------------- */
function select(key) {
  state.selected = key;
  renderBars();
  renderMap();
  renderDetail();
  // On narrow screens, jump to the detail panel — but NOT when returning to the
  // World overview (the user wants the top of the page, not the panel).
  if (key !== "WORLD" && window.innerWidth <= 980) {
    $("#detail").scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

function renderDetail() {
  const host = $("#detail");
  if (state.selected === "WORLD") { host.innerHTML = renderWorld(); wireDetail(host); return; }
  const e = BY_ISO3[state.selected];
  if (!e) { state.selected = "WORLD"; return renderDetail(); }
  host.innerHTML = e.isSub ? renderSub(e) : renderCountry(e);
  wireDetail(host);
}

function wireDetail(host) {
  const back = host.querySelector("#backBtn");
  if (back) back.addEventListener("click", () => select("WORLD"));
  host.querySelectorAll("[data-goto]").forEach((el) => {
    const go = () => select(el.dataset.goto);
    el.addEventListener("click", go);
    // Focusable rows (sub-items, front rows) advertise role=button — wire keyboard activation too.
    if (el.tabIndex >= 0) {
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); }
      });
    }
  });
}

function scoreBadge(e) {
  const tone = e.score < 0 ? "neg" : e.score > 0 ? "pos" : "zero";
  return `<div class="score-badge tone-${tone}">` +
    `<span class="sb-num">${signed(e.score)}</span>` +
    `<span class="sb-band">${esc(e.band_label || e.band || "")}</span></div>`;
}

function mythCallout(m) {
  if (!m) return "";
  const vt = (m.verdict || "").toLowerCase();
  const tone = vt.includes("true") && !vt.includes("false") ? "pos"
    : (vt.includes("false") || vt.includes("misleading") || vt.includes("overstated")) ? "neg" : "warn";
  return `<div class="myth tone-${tone}">` +
    `<div class="myth-head"><span class="myth-tag">Myth-check</span>` +
    `<span class="myth-verdict">${esc(m.verdict)}</span></div>` +
    `<div class="myth-claim">${esc(m.claim)}</div>` +
    `<div class="myth-truth">${esc(m.truth)}</div></div>`;
}

function dimRow(dim, cell) {
  if (!cell) return "";
  const src = cell.source_url
    ? `<a class="dim-src" href="${esc(cell.source_url)}" target="_blank" rel="noopener" title="${esc(cell.source_title || "source")}">source ↗</a>`
    : `<span class="dim-src muted">no source</span>`;
  const vflag = cell.verify ? `<span class="vflag" title="Needs a primary-source check">⚑</span>` : "";
  return (
    `<div class="dim-row">` +
      `<div class="dim-top">` +
        `<span class="dim-num">${dim.num}</span>` +
        `<span class="dim-label">${esc(dim.label)}</span>` +
        familyChip(dim.family) +
        statusBadge(cell.status) +
      `</div>` +
      `<div class="dim-summary">${esc(cell.summary)}</div>` +
      `<div class="dim-meta">${src}` +
        `<span class="dim-date">verified ${esc(cell.last_verified)}</span>` +
        confDots(cell.confidence) + vflag +
      `</div>` +
    `</div>`
  );
}

function renderCountry(e) {
  const sub = (e.region || e.continent || "") + (e.iso3 ? " · " + e.iso3 : "");
  const head =
    `<div class="detail-head">` +
      `<span class="detail-flag">${esc(e.flag || "🏳️")}</span>` +
      `<div class="detail-title"><h2>${esc(e.name)}</h2><div class="region">${esc(sub)}</div></div>` +
      `<button class="back-btn" id="backBtn">↩ Overview</button>` +
    `</div>`;

  const headline = `<p class="headline">${esc(e.headline)}</p>`;
  const myth = mythCallout(e.myth);

  const dims = `<div class="detail-section-head"><h3>The 10 rights dimensions</h3>` +
    `<span class="muted" style="font-size:11px">STATUS = own name · AGENCY = via a principal</span></div>` +
    `<div class="dim-grid">` +
    DIMENSIONS.map((d) => dimRow(d, e.dimensions[d.id])).join("") +
    `</div>`;

  let subs = "";
  if (e.subnational && e.subnational.length) {
    subs = `<div class="detail-section-head"><h3>Sub-national divergence</h3>` +
      `<span class="muted" style="font-size:11px">click to open</span></div>` +
      `<div class="sub-list">` +
      e.subnational.map((s) => {
        const tone = s.score < 0 ? "neg" : s.score > 0 ? "pos" : "zero";
        const vflag = s.verify ? ` <span class="vflag" title="Needs a primary-source check">⚑</span>` : "";
        return `<div class="sub-item" role="button" tabindex="0" data-goto="${esc(s.id)}">` +
          `<div class="sub-item-head"><span class="sub-name">🏛️ ${esc(s.name)}${vflag}</span>` +
          `<span class="score-pill tone-${tone}">${signed(s.score)}</span></div>` +
          `<div class="sub-item-sum">${esc(s.summary)}</div></div>`;
      }).join("") + `</div>`;
  }

  const foot = sourceFoot(e);
  return head + scoreBadge(e) + headline + myth + dims + subs + foot;
}

function renderSub(e) {
  const parent = BY_ISO3[e.parent_iso3] || {};
  const head =
    `<div class="detail-head">` +
      `<span class="detail-flag">🏛️</span>` +
      `<div class="detail-title"><h2>${esc(e.name)}</h2>` +
      `<div class="region">${esc((parent.name || "") + " · sub-national")}</div></div>` +
      `<button class="back-btn" id="backBtn">↩ Overview</button>` +
    `</div>`;
  const back = parent.iso3
    ? `<button class="link-btn" data-goto="${esc(parent.iso3)}">← back to ${esc(parent.name)}</button>` : "";
  const src = e.source_url
    ? `<a class="dim-src" href="${esc(e.source_url)}" target="_blank" rel="noopener">${esc(e.source_title || "source")} ↗</a>`
    : "";
  const vflag = e.verify ? `<span class="vflag" title="Needs a primary-source check">⚑</span>` : "";
  return head + scoreBadge(e) +
    `<p class="headline">${esc(e.summary)}</p>` +
    `<div class="dim-meta" style="margin-top:10px">${src}` +
      `<span class="dim-date">verified ${esc(e.last_verified || DATA.meta.as_of)}</span>` +
      confDots(e.confidence) + vflag + `</div>` +
    `<div style="margin-top:16px">${back}</div>`;
}

function sourceFoot(e) {
  const conf = e.rollup_confidence || e.confidence;
  const note = e.needs_verification
    ? `<span class="vflag">⚑</span> Some cells still need a primary-source check.`
    : `All cells sourced.`;
  return `<div class="source-foot">` +
    `Overall confidence ${confDots(conf)} · ${note} ` +
    `<span class="muted">Snapshot as of ${esc(DATA.meta.as_of)} — not legal advice.</span></div>`;
}

/* ------- World "front door": taxonomy explainer + myths + fronts -------- */
function renderWorld() {
  const m = DATA.meta;

  const insight = `<div class="world-insight"><h2>What is an AI in law?</h2>` +
    `<p>${esc(m.headline_insight)}</p></div>`;

  const stat = `<div class="world-stat"><div class="ws-num">${m.full_personhood_count}` +
    `<span class="ws-of"> / ${m.jurisdiction_count}</span></div>` +
    `<div class="ws-lab">jurisdictions have enacted AI legal personhood</div>` +
    `<div class="ws-sub">${m.restricting_count} actively restricting · ` +
    `${m.permissive_count} mechanism-permissive or approaching · +5 is empty by design</div></div>`;

  // STATUS vs AGENCY taxonomy columns
  const byFam = (fam) => DIMENSIONS.filter((d) => d.family === fam);
  // No leading numbers here: the columns group by family, so the canonical 1–10
  // taxonomy order splits into a non-sequential set (1,3,5,6,9 / 4,7,8,10) that
  // reads as if items are missing. The labels stand on their own; the numbered
  // 1→10 view lives in the per-country dimension grid.
  const col = (title, fam, blurb) =>
    `<div class="tax-col tax-${fam.toLowerCase()}"><h4>${esc(title)}</h4>` +
    `<p class="tax-blurb">${esc(blurb)}</p><ul>` +
    byFam(fam).map((d) => `<li><b>${esc(d.label)}</b><span>${esc(d.question)}</span></li>`).join("") +
    `</ul></div>`;
  const taxonomy = `<div class="detail-section-head"><h3>What rights would an AI need to "live"?</h3></div>` +
    `<div class="tax-wrap">` +
    col("STATUS — rights in its own name", "STATUS", "Almost universally absent or denied. You can't hold these without being a legal person.") +
    col("AGENCY — acting through a principal", "AGENCY", "Where all the real capability lives — mechanism-driven, not rights-driven.") +
    `</div>` +
    `<div class="tax-hinge">${familyChip("HINGE")} <b>${esc(byFam("HINGE")[0] ? byFam("HINGE")[0].label : "Moral status")}</b> — ` +
    `the philosophical pivot the "model welfare" movement pushes on; not a sentience claim.</div>`;

  // DENY vs GRANT live fronts
  const restricting = JURIS.filter((j) => j.score < 0).sort((a, b) => a.score - b.score);
  const permissive = JURIS.filter((j) => j.score > 0).sort((a, b) => b.score - a.score);
  const subBans = SUBS.filter((s) => s.score < 0);
  const frontRow = (j) => `<div class="front-row" role="button" tabindex="0" data-goto="${esc(j.iso3 || j.id)}">` +
    `<span>${esc(j.flag || "🏛️")} ${esc(j.name)}</span><span class="score-pill tone-${j.score < 0 ? "neg" : "pos"}">${signed(j.score)}</span></div>`;
  const fronts = `<div class="detail-section-head"><h3>Two live fronts, moving in opposite directions</h3></div>` +
    `<div class="fronts">` +
      `<div class="front front-deny"><div class="front-h">DENY personhood</div>` +
        restricting.slice(0, 6).map(frontRow).join("") +
        subBans.map(frontRow).join("") +
      `</div>` +
      `<div class="front front-grant"><div class="front-h">GRANT / approach status</div>` +
        (permissive.length ? permissive.map(frontRow).join("")
          : `<div class="front-row muted">Nothing enacted — only proposals & DAO mechanisms.</div>`) +
        SUBS.filter((s) => s.score > 0).map(frontRow).join("") +
      `</div>` +
    `</div>`;

  // Myth debunks (dedupe by claim)
  const seen = new Set();
  const myths = JURIS.map((j) => j.myth).filter((mm) => {
    if (!mm || seen.has(mm.claim)) return false; seen.add(mm.claim); return true;
  });
  const mythBlock = myths.length
    ? `<div class="detail-section-head"><h3>Viral myths, debunked</h3></div>` + myths.map(mythCallout).join("")
    : "";

  return insight + stat + taxonomy + fronts + mythBlock +
    `<div class="source-foot">${m.jurisdiction_count} jurisdictions · ${(m.sources || []).length} sources · ` +
    `every cell sourced + dated + confidence-flagged. <span class="muted">Curated snapshot — not legal advice.</span></div>`;
}

/* ----------------------------- tooltip --------------------------------- */
function showJurisTooltip(e, c) {
  const tone = c.score < 0 ? "neg" : c.score > 0 ? "pos" : "zero";
  let html = `<div class="tt-title">${esc(c.flag || "🏛️")} ${esc(c.name)}</div>` +
    `<div class="tt-row"><span>Status score</span><b class="tone-${tone}">${signed(c.score)} · ${esc(c.band_label || c.band)}</b></div>`;
  if (!c.isSub) {
    const p = c.dimensions && c.dimensions.personhood;
    if (p) html += `<div class="tt-row"><span>Personhood</span><b>${esc((STATUSES[p.status] || {}).label || p.status)}</b></div>`;
  }
  if (c.needs_verification || c.verify) html += `<div class="tt-row muted">⚑ some cells need verification</div>`;
  showTooltip(e, html);
}
function showTooltip(e, html) {
  const tt = tooltip();
  tt.innerHTML = html;
  tt.hidden = false;
  const pad = 14;
  let x = e.clientX + pad, y = e.clientY + pad;
  const rect = tt.getBoundingClientRect();
  if (x + rect.width > window.innerWidth) x = e.clientX - rect.width - pad;
  if (y + rect.height > window.innerHeight) y = e.clientY - rect.height - pad;
  tt.style.left = x + "px";
  tt.style.top = y + "px";
}
function hideTooltip() { tooltip().hidden = true; }

document.addEventListener("DOMContentLoaded", init);
