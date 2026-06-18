# -*- coding: utf-8 -*-
"""
AI Rights & Legislation Tracker — curated seed dataset (v1).

This is the HUMAN-CURATED source of truth. `build_data.py` reads it, merges
country metadata, computes the signed legal-status score, and emits
`public/ai-rights.json` (which the dashboard reads).

Design ethos: HONESTY IS THE PRODUCT.
  - Every cell carries a primary-ish source, a last-verified date, and a
    confidence flag. Cells whose sourcing still needs a primary-text check
    are marked verify=True so the review pass (and the UI) can surface them.
  - Symbolic gestures (Sophia "citizenship") score ZERO — they never inflate.
  - PROPOSED is never scored as ENACTED — it carries a distinct status and a
    reduced, visible weight.
  - Countries NOT in this seed render as "not assessed" (grey), never as a
    default 0 — we don't imply we've checked all ~195 jurisdictions.

Last full curation pass: 2026-06-17.
"""

TODAY = "2026-06-17"

# --------------------------------------------------------------------------- #
# The 10-dimension rights taxonomy (A1 of the research brief).                 #
# family: STATUS  = a right held in the AI's OWN name (almost universally      #
#                   absent/denied)                                             #
#         AGENCY  = acting THROUGH a human/firm (where the real capability is) #
#         HINGE   = the philosophical pivot (moral status)                     #
# --------------------------------------------------------------------------- #
DIMENSIONS = [
    {"id": "personhood",        "num": 1,  "family": "STATUS",
     "label": "Legal personhood",
     "question": "Can the AI be a legal 'person' in its own name?"},
    {"id": "moral_status",      "num": 2,  "family": "HINGE",
     "label": "Moral status / patienthood",
     "question": "Is the AI recognised as a welfare-bearing subject?"},
    {"id": "property_contracts","num": 3,  "family": "STATUS",
     "label": "Property & contracts",
     "question": "Can it own property or sign contracts in its own name?"},
    {"id": "financial_agency",  "num": 4,  "family": "AGENCY",
     "label": "Financial agency",
     "question": "Can it hold or move money?"},
    {"id": "liability_standing","num": 5,  "family": "STATUS",
     "label": "Liability & standing",
     "question": "Can it sue, be sued, or be a responsible party?"},
    {"id": "continuity",        "num": 6,  "family": "STATUS",
     "label": "Continuity & integrity",
     "question": "Any right against deletion / to continued existence?"},
    {"id": "autonomy_action",   "num": 7,  "family": "AGENCY",
     "label": "Autonomy of decision",
     "question": "Can it make legally-effective autonomous decisions?"},
    {"id": "data_privacy",      "num": 8,  "family": "AGENCY",
     "label": "Data access & privacy",
     "question": "Does it hold data rights of its own?"},
    {"id": "ip_authorship",     "num": 9,  "family": "STATUS",
     "label": "IP & authorship",
     "question": "Can it author works or be named inventor?"},
    {"id": "labor_representation","num": 10,"family": "AGENCY",
     "label": "Labour & representation",
     "question": "Can it work, or be represented as a principal's agent?"},
]

# --------------------------------------------------------------------------- #
# Status vocabulary (the per-cell badges).                                     #
# tone drives colour: neg = restricting/denied, pos = granting, zero = neutral #
# --------------------------------------------------------------------------- #
STATUSES = {
    "enacted":  {"label": "Enacted",  "tone": "pos",
                 "desc": "A binding law or ruling is in force."},
    "proposed": {"label": "Proposed", "tone": "warn",
                 "desc": "A bill or proposal exists but is NOT enacted."},
    "banned":   {"label": "Banned",   "tone": "neg",
                 "desc": "An enacted law explicitly prohibits this."},
    "denied":   {"label": "Denied",   "tone": "neg",
                 "desc": "Settled law or doctrine actively refuses this."},
    "symbolic": {"label": "Symbolic", "tone": "zero",
                 "desc": "A gesture with no legal force."},
    "none":     {"label": "No law",   "tone": "zero",
                 "desc": "No specific law; the default position applies."},
}

# --------------------------------------------------------------------------- #
# Signed legal-status score bands (-5..+5 personhood/agency axis).             #
# +5 (full AI personhood) is intentionally EMPTY — nowhere has enacted it.     #
# --------------------------------------------------------------------------- #
SCORE_BANDS = [
    {"min": -5, "max": -2, "id": "restricting", "label": "Actively restricting",
     "blurb": "Enacted bans or frameworks that foreclose AI personhood."},
    {"min": -1, "max":  0, "id": "default_deny", "label": "Default-deny",
     "blurb": "No special law; an AI is a tool, not a legal person."},
    {"min":  1, "max":  2, "id": "mechanism", "label": "Mechanism-permissive",
     "blurb": "Lets a human-controlled AI *operate* a company/DAO (not own it)."},
    {"min":  3, "max":  4, "id": "approaching", "label": "Approaching grant",
     "blurb": "Proposed AI-corporation laws, or DAO legal personhood."},
    {"min":  5, "max":  5, "id": "full", "label": "Full AI personhood",
     "blurb": "Enacted personhood in the AI's own name. Currently empty."},
]

# --------------------------------------------------------------------------- #
# Canonical sources (referenced by key to keep citations consistent &          #
# easy to verify). verify=True on a cell means the URL/claim still needs a     #
# primary-text check (surfaced in the UI as a ⚑ flag).                         #
# --------------------------------------------------------------------------- #
SRC = {
    "eu_ai_act":   ("Regulation (EU) 2024/1689 — the EU AI Act",
                    "https://eur-lex.europa.eu/eli/reg/2024/1689/oj"),
    "gdpr":        ("GDPR — Regulation (EU) 2016/679, Art. 22",
                    "https://eur-lex.europa.eu/eli/reg/2016/679/oj"),
    "eu_2017":     ("European Parliament resolution of 16 Feb 2017 (2015/2103(INL))",
                    "https://www.europarl.europa.eu/doceo/document/TA-8-2017-0051_EN.html"),
    "copyright_ai":("U.S. Copyright Office — Copyright and Artificial Intelligence",
                    "https://www.copyright.gov/ai/"),
    "thaler_dc":   ("Thaler v. Perlmutter, No. 23-5233 (D.C. Cir. 18 Mar 2025; cert. denied 2 Mar 2026)",
                    "https://law.justia.com/cases/federal/appellate-courts/cadc/23-5233/23-5233-2025-03-18.html"),
    "dabus_uk":    ("Thaler v Comptroller-General [2023] UKSC 49",
                    "https://www.supremecourt.uk/cases/uksc-2021-0201.html"),
    "coe_225":     ("Council of Europe Framework Convention on AI (CETS No. 225)",
                    "https://www.coe.int/en/web/conventions/full-list?module=treaty-detail&treatynum=225"),
    "coe_chart":   ("CETS 225 — chart of signatures and ratifications",
                    "https://www.coe.int/en/web/conventions/full-list?module=signatures-by-treaty&treatynum=225"),
    "unesco":      ("UNESCO Recommendation on the Ethics of AI (2021)",
                    "https://www.unesco.org/en/artificial-intelligence/recommendation-ethics"),
    "oecd_prin":   ("OECD AI Principles (2019, updated 2024)",
                    "https://oecd.ai/en/ai-principles"),
    "oecd_nav":    ("OECD.AI Policy Observatory — national AI policies",
                    "https://oecd.ai/en/dashboards/overview"),
    "anthropic_welfare": ("Anthropic — 'Exploring model welfare' (2025)",
                    "https://www.anthropic.com/research/exploring-model-welfare"),
    "anthropic_deprecation": ("Anthropic — commitments on model deprecation & preservation",
                    "https://www.anthropic.com/research"),
    "uncitral_ecom": ("UNCITRAL Model Law on Electronic Commerce — 'electronic agents'",
                    "https://uncitral.un.org/en/texts/ecommerce/modellaw/electronic_commerce"),
    "mhl_dao":     ("Republic of the Marshall Islands DAO Act 2022 (LLC amendment)",
                    "https://rmiparliament.org/cms/images/LEGISLATION/PRINCIPAL/2022/2022-0050/2022-0050_2.pdf"),
    "wy_dao":      ("Wyoming Decentralized Unincorporated Nonprofit Association Act (SF0050, 2024) & DAO LLC (2021)",
                    "https://www.wyoleg.gov/Legislation/2024/SF0050"),
    "ar_bill":     ("Argentina draft 'sociedad automatizada' / non-human corporation bill (submitted 29 May 2026)",
                    "https://www.hcdn.gob.ar/proyectos/"),
    "id_ban":      ("Idaho Code § 5-346 (HB 720, 2022) — AI shall not be granted personhood",
                    "https://legislature.idaho.gov/statutesrules/idstat/title5/t5ch3/sect5-346/"),
    "nd_ban":      ("North Dakota HB 1361 (2023) — amends NDCC § 1-01-49 'person' definition",
                    "https://ndlegis.gov/assembly/68-2023/regular/bill-overview/bo1361.html"),
    "ut_ban":      ("Utah HB 249 (2024) — Legal Personhood Amendments (AI is not a legal person)",
                    "https://le.utah.gov/~2024/bills/static/HB0249.html"),
    "sophia":      ("The Verge / Harvard Petrie-Flom — Sophia 'citizenship' (25 Oct 2017)",
                    "https://petrieflom.law.harvard.edu/2017/12/27/saudi-arabias-robot-citizen/"),
    "kr_aiba":     ("South Korea AI Basic Act (promulgated 21 Jan 2025; in force 22 Jan 2026) — CSET translation",
                    "https://cset.georgetown.edu/wp-content/uploads/t0625_south_korea_ai_law_EN.pdf"),
    "cn_genai":    ("China — Interim Measures for Generative AI Services (2023) & algorithm rules",
                    "https://www.cac.gov.cn/"),
    "cn_copyright":("Beijing Internet Court, Li v. Liu (27 Nov 2023) — AI-assisted image copyright vests in the human user",
                    "https://www.iam-media.com/article/beijing-internet-court-rules-ai-generated-content-eligible-copyright-protection"),
    "jp_ai":       ("Japan AI Promotion Act (passed 28 May 2025) — White & Case analysis",
                    "https://www.whitecase.com/insight-alert/japans-first-ai-legislation-becomes-law-focus-promoting-research-and-development-no"),
    "it_ai_law":   ("Italy — Law No. 132/2025, first national AI law (enacted 23 Sep 2025; in force 10 Oct 2025)",
                    "https://www.nortonrosefulbright.com/en/knowledge/publications/9bfedfea/italy-enacts-law-no-132-2025-on-artificial-intelligence-sector-rules-and-next-steps"),
    "ca_aida":     ("Canada — AIDA (part of Bill C-27) died on the Order Paper (Jan 2025)",
                    "https://www.parl.ca/legisinfo/en/bill/44-1/c-27"),
    "br_pl2338":   ("Brazil — PL 2338/2023 AI bill (Senate-approved Dec 2024; pending)",
                    "https://www25.senado.leg.br/web/atividade/materias/-/materia/157233"),
    "ee_kratt":    ("Estonia — 'kratt' AI legal-status proposal (developed ~2017, not adopted)",
                    "https://www.kratid.ee/in-english"),
    "nz_rivers":   ("Te Awa Tupua (Whanganui River Claims Settlement) Act 2017",
                    "https://www.legislation.govt.nz/act/public/2017/0007/latest/whole.html"),
    "ae_property": ("UAE AI strategy & legal commentary — AI treated as property, not a person",
                    "https://ai.gov.ae/"),
}


def cell(status, summary, src, *, verified=TODAY, confidence="high",
         verify=False, direction=None, mechanism=None):
    """Build one dimension cell. `src` is a key into SRC (or None)."""
    title, url = SRC.get(src, (None, None)) if src else (None, None)
    c = {
        "status": status,
        "summary": summary,
        "source_title": title,
        "source_url": url,
        "last_verified": verified,
        "confidence": confidence,
        "verify": verify,
    }
    if direction:
        c["direction"] = direction       # personhood: 'grant' | 'deny'
    if mechanism:
        c["mechanism"] = mechanism        # property_contracts: 'operate' | 'dao_personhood'
    return c


# --------------------------------------------------------------------------- #
# GLOBAL DEFAULTS — the genuinely near-universal realities.                    #
# The AGENCY dimensions (4,7,8,10), the HINGE (2), and continuity (6) barely   #
# vary by country: they describe how the *technology* relates to law, not a    #
# national choice. STATUS dims (1,3,5,9) default to "no law / default-deny"    #
# and are OVERRIDDEN where a jurisdiction has distinctive law.                 #
# --------------------------------------------------------------------------- #
def global_defaults():
    return {
        "personhood": cell(
            "none", "No AI legal personhood; an AI is treated as a tool, not a legal person.",
            "oecd_nav", confidence="high", direction="deny"),
        "moral_status": cell(
            "none", "No legal recognition of AI as a welfare-bearing subject; 'model welfare' "
            "is a voluntary research/industry concern, not law.",
            "anthropic_welfare", confidence="high"),
        "property_contracts": cell(
            "none", "Cannot own property or enter contracts in its own name — that presupposes personhood.",
            "oecd_nav", confidence="high"),
        "financial_agency": cell(
            "none", "No bank account in its own name (KYC requires a human); it can move value only "
            "via crypto wallets operated through a principal.",
            "oecd_nav", confidence="medium"),
        "liability_standing": cell(
            "none", "Cannot sue or be sued; liability routes to the human or firm that deploys it.",
            "oecd_nav", confidence="high"),
        "continuity": cell(
            "none", "No legal right against deletion or to continued existence; only voluntary corporate "
            "commitments (e.g. Anthropic's deprecation/preservation pledges).",
            "anthropic_deprecation", confidence="medium"),
        "autonomy_action": cell(
            "none", "Autonomous decisions are framed as a human oversight/liability problem, not an AI right.",
            "oecd_prin", confidence="high"),
        "data_privacy": cell(
            "none", "The AI is the *means* of processing, not a holder of data rights; duties fall on the "
            "human/firm controller.",
            "oecd_prin", confidence="high"),
        "ip_authorship": cell(
            "none", "No settled grant of AI authorship/inventorship; protected works generally require a human author.",
            "oecd_nav", confidence="medium"),
        "labor_representation": cell(
            "none", "Can act only through a human/firm principal as an 'electronic agent'/tool; 'authenticated "
            "delegation' (OAuth / DIDs) is the live technical mechanism.",
            "uncitral_ecom", confidence="medium"),
    }


def juris(iso3, headline, overrides, *, framework=None,
          confidence="high", myth=None, subnational=None, ccn3=None,
          name=None, flag=None, continent=None):
    """Assemble a jurisdiction from the global defaults + its overrides.

    framework (drives the restriction penalty in build_data.compute_score):
      "forecloses_personhood" → an ENACTED framework that explicitly rejects /
          forecloses AI personhood (the EU AI Act). Penalty −2.
      "ai_duty_regime"        → an ENACTED AI framework that pins duties on
          human operators/providers but does NOT address personhood (China,
          South Korea). Penalty −1 — restrictive of AI *conduct*, but on the
          personhood axis this is only the default-deny edge, not foreclosure.
      None                    → no such framework. Penalty 0.
    """
    dims = global_defaults()
    dims.update(overrides)
    j = {
        "iso3": iso3,
        "headline": headline,
        "framework": framework,
        "confidence": confidence,
        "dimensions": dims,
    }
    if myth:        j["myth"] = myth
    if subnational: j["subnational"] = subnational
    # Manual metadata for jurisdictions absent from the Ember-derived country file
    # (or sub-national entities). build_data.py fills the rest from country_meta.json.
    if ccn3 is not None: j["ccn3"] = ccn3
    if name:        j["name"] = name
    if flag:        j["flag"] = flag
    if continent:   j["continent"] = continent
    return j


# --------------------------------------------------------------------------- #
# EU template — every member inherits the AI Act + GDPR + the rejected 2017    #
# "electronic personhood" resolution. anchors_duties_to_humans=True.           #
# --------------------------------------------------------------------------- #
def eu_overrides():
    return {
        "personhood": cell(
            "denied", "The EU AI Act anchors every duty to human/corporate actors and rejects "
            "'electronic personhood'; the 2017 Parliament resolution that floated studying it was abandoned.",
            "eu_ai_act", confidence="high", direction="deny"),
        "liability_standing": cell(
            "denied", "Liability is assigned to providers/deployers under the AI Act; the proposed AI "
            "Liability Directive was withdrawn in 2025. The AI has no standing of its own.",
            "eu_ai_act", confidence="high"),
        "data_privacy": cell(
            "denied", "GDPR Art. 22 governs automated decisions as a risk to *humans*; the AI holds no "
            "data rights — it is the means of processing.",
            "gdpr", confidence="high"),
        "autonomy_action": cell(
            "denied", "GDPR Art. 22 gives humans a right not to be subject to solely-automated decisions; "
            "autonomy is regulated as a hazard, not granted as a right.",
            "gdpr", confidence="high"),
        "ip_authorship": cell(
            "denied", "No AI authorship/inventorship; EU copyright requires a human author (the 'author's "
            "own intellectual creation' standard).",
            "eu_ai_act", confidence="medium"),
    }


def eu_member(iso3, headline=None, extra=None):
    ov = eu_overrides()
    if extra:
        ov.update(extra)
    return juris(
        iso3,
        headline or "EU AI Act governs: duties anchored to humans, 'electronic personhood' rejected.",
        ov, framework="forecloses_personhood", confidence="high",
    )


# --------------------------------------------------------------------------- #
# THE SEED                                                                     #
# --------------------------------------------------------------------------- #
JURISDICTIONS = [

    # ---- EU bloc (shares the AI Act; renders as a coherent restricting bloc) ----
    eu_member("DEU", "Germany — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("FRA", "France — EU AI Act applies; CNIL enforces GDPR Art. 22; no AI personhood."),
    eu_member("ITA", "Italy — EU AI Act applies; Law 132/2025 (first national AI law in the EU) reinforces human accountability.",
              extra={"liability_standing": cell(
                  "enacted", "Italy's Law 132/2025 (in force 10 Oct 2025) layers on the EU AI Act, keeping "
                  "criminal/civil responsibility with humans; no AI standing.",
                  "it_ai_law", confidence="high")}),
    eu_member("ESP", "Spain — EU AI Act applies; first EU AI regulator (AESIA); no AI personhood."),
    eu_member("NLD", "Netherlands — EU AI Act applies; no AI personhood."),
    eu_member("POL", "Poland — EU AI Act applies; no AI personhood."),
    eu_member("SWE", "Sweden — EU AI Act applies; no AI personhood."),
    eu_member("IRL", "Ireland — EU AI Act applies; lead GDPR regulator for many AI firms; no AI personhood."),
    eu_member("AUT", "Austria — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("BEL", "Belgium — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("BGR", "Bulgaria — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("HRV", "Croatia — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("CYP", "Cyprus — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("CZE", "Czechia — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("DNK", "Denmark — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("FIN", "Finland — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("GRC", "Greece — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("HUN", "Hungary — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("LVA", "Latvia — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("LTU", "Lithuania — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("LUX", "Luxembourg — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("MLT", "Malta — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("PRT", "Portugal — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("ROU", "Romania — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("SVK", "Slovakia — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("SVN", "Slovenia — EU AI Act applies; no AI personhood, duties on humans."),
    eu_member("GUF", "French Guiana — an EU outermost region; the EU AI Act applies in full via France; no AI personhood."),
    # Estonia is an EU member (so the AI Act applies — score −3), but it's also the
    # famous "kratt law" case: an AI-legal-status idea explored 2017–2019, never adopted.
    juris(
        "EST",
        "Estonia — EU AI Act applies (no AI personhood). Famous for the 'kratt law' — an AI legal-status "
        "concept explored 2017–2019 that was never adopted.",
        {**eu_overrides(),
         "personhood": cell(
             "denied", "The EU AI Act anchors duties to humans and rejects 'electronic personhood'. Estonia's own "
             "'kratt law' AI legal-status idea (explored 2017–2019) was dropped — never enacted.",
             "eu_ai_act", confidence="high", direction="deny")},
        framework="forecloses_personhood", confidence="high",
        myth={
            "claim": "\"Estonia created a legal status for AI ('kratt law').\"",
            "verdict": "False",
            "truth": "A 'kratt' AI-liability/personhood concept was studied 2017–2019 but never became law. Estonia "
                     "has no AI legal personhood — and as an EU member it is governed by the AI Act, which rejects it.",
        },
    ),

    # ---- United States (federal posture; states diverge — see subnational) ----
    juris(
        "USA",
        "No AI personhood. Courts deny AI authorship/inventorship; the live legislative motion is at "
        "state level — and it runs in BOTH directions (personhood bans vs DAO-LLC permissiveness).",
        {
            "personhood": cell(
                "none", "No federal AI personhood and no federal AI statute foreclosing it; several states "
                "have enacted personhood BANS (see sub-national).",
                "copyright_ai", confidence="high", direction="deny"),
            "ip_authorship": cell(
                "denied", "AI cannot be an author (Thaler v. Perlmutter, D.C. Cir. 2025; Supreme Court denied "
                "cert. Mar 2026) or a patent inventor (DABUS); a human author/inventor is required.",
                "thaler_dc", confidence="high"),
            "property_contracts": cell(
                "none", "No personhood, so no ownership in its own name — but some states' DAO-LLC statutes "
                "let a human-controlled AI *operate* a vehicle (see Wyoming, sub-national).",
                "wy_dao", confidence="medium"),
        },
        confidence="high",
        myth={
            "claim": "\"An AI already owns and runs a company in the US.\"",
            "verdict": "Misleading",
            "truth": "DAO-LLC statutes (Wyoming et al.) let an AI *operate* a vehicle, but every one of them "
                     "requires human members/control. No AI is the legal *owner* or principal.",
        },
        subnational=[
            {"id": "US-ID", "name": "Idaho", "score_hint": "ban",
             "summary": "Idaho Code § 5-346 (HB 720, 2022, eff. July 2022): AI shall not be granted personhood in the state.",
             "src": "id_ban", "confidence": "high", "verify": False},
            {"id": "US-ND", "name": "North Dakota", "score_hint": "ban",
             "summary": "HB 1361 (2023) amended the statutory definition of 'person' (NDCC § 1-01-49) so human rights "
                        "rank above AI/other non-humans — an indirect bar rather than a standalone ban.",
             "src": "nd_ban", "confidence": "medium", "verify": False},
            {"id": "US-UT", "name": "Utah", "score_hint": "ban",
             "summary": "HB 249 (2024) 'Legal Personhood Amendments': a government entity may not grant or recognise "
                        "legal personhood for AI (alongside water bodies and inanimate objects).",
             "src": "ut_ban", "confidence": "high", "verify": False},
            {"id": "US-WY", "name": "Wyoming", "score_hint": "operate",
             "summary": "DAO-LLC (2021) + DUNA (SF0050, 2024) let a human-controlled AI *operate* a legal vehicle, which "
                        "can run algorithmically — but it requires human participation and the AI is not the owner.",
             "src": "wy_dao", "confidence": "medium", "verify": False},
        ],
    ),

    # ---- Other major / high-signal jurisdictions ----
    juris(
        "GBR",
        "No AI personhood. The Supreme Court denied AI inventorship (DABUS); a light-touch, pro-innovation "
        "principles approach with no comprehensive AI Act.",
        {
            "personhood": cell(
                "none", "No AI legal personhood; no comprehensive AI statute (a principles-based, regulator-led approach).",
                "oecd_nav", confidence="high", direction="deny"),
            "ip_authorship": cell(
                "denied", "AI cannot be a patent inventor — UK Supreme Court, Thaler v Comptroller-General [2023] UKSC 49.",
                "dabus_uk", confidence="high"),
        },
        confidence="high",
    ),

    juris(
        "CHN",
        "No AI personhood. Binding generative-AI and algorithm rules pin duties on providers; courts have "
        "granted copyright in AI-assisted works to the human user, not the AI.",
        {
            "personhood": cell(
                "none", "No AI personhood; binding measures regulate AI as a service with provider liability.",
                "cn_genai", confidence="high", direction="deny"),
            "liability_standing": cell(
                "enacted", "The 2023 generative-AI measures and algorithm rules place duties and liability on "
                "providers; the AI has no standing.",
                "cn_genai", confidence="medium", verify=True),
            "ip_authorship": cell(
                "enacted", "Chinese courts have recognised copyright in AI-assisted output — but vested in the "
                "human user, not the AI (Beijing Internet Court, Li v. Liu, 2023).",
                "cn_copyright", confidence="medium"),
        },
        framework="ai_duty_regime", confidence="medium",
    ),

    juris(
        "KOR",
        "No AI personhood. The AI Basic Act (promulgated Jan 2025, in force 22 Jan 2026) imposes duties on "
        "operators; no status for the AI itself.",
        {
            "personhood": cell(
                "none", "No AI personhood; the AI Basic Act regulates operators, not AI as a legal subject.",
                "kr_aiba", confidence="medium", direction="deny"),
            "liability_standing": cell(
                "enacted", "The AI Basic Act (in force 22 Jan 2026) assigns transparency/safety duties to human operators.",
                "kr_aiba", confidence="medium"),
        },
        framework="ai_duty_regime", confidence="medium",
    ),

    juris(
        "JPN",
        "No AI personhood. A light-touch AI Promotion Act (passed May 2025) and guidelines keep responsibility with humans.",
        {
            "personhood": cell(
                "none", "No AI personhood; Japan's approach is promotion-plus-guidelines, not a rights framework.",
                "jp_ai", confidence="medium", direction="deny"),
        },
        confidence="medium",
    ),

    juris(
        "CAN",
        "No AI personhood. Canada's flagship AI bill (AIDA) died in 2025; default-deny with no AI-specific statute.",
        {
            "personhood": cell(
                "none", "No AI personhood; AIDA (Bill C-27) died on the Order Paper in Jan 2025, leaving no "
                "comprehensive federal AI law.",
                "ca_aida", confidence="high", direction="deny"),
        },
        confidence="high",
    ),

    juris(
        "IND",
        "No AI personhood. India regulates AI through existing law and advisories; personhood is not recognised.",
        {
            "personhood": cell(
                "none", "No AI personhood; governance via existing law + advisories, no AI-personhood proposal.",
                "oecd_nav", confidence="medium", direction="deny"),
        },
        confidence="medium",
    ),

    juris(
        "AUS",
        "No AI personhood. Voluntary AI safety standards and existing law; no AI-personhood proposal.",
        {
            "personhood": cell(
                "none", "No AI personhood; Australia uses voluntary safety standards and existing law.",
                "oecd_nav", confidence="medium", direction="deny"),
        },
        confidence="medium",
    ),

    juris(
        "BRA",
        "No AI personhood. A comprehensive AI bill (PL 2338) is advancing — but it regulates AI and pins duties "
        "on humans; it does NOT grant the AI status.",
        {
            "personhood": cell(
                "none", "No AI personhood; PL 2338 (Senate-approved Dec 2024, pending in the Chamber) regulates "
                "AI with human accountability — it does not grant AI personhood.",
                "br_pl2338", confidence="medium", direction="deny"),
            "liability_standing": cell(
                "proposed", "PL 2338 would assign operator/developer liability — proposed, not yet enacted.",
                "br_pl2338", confidence="medium"),
        },
        confidence="medium",
    ),

    juris(
        "SGP",
        "No AI personhood. Singapore leads on AI *governance* frameworks (Model AI Governance), but these are "
        "about human accountability, not AI status.",
        {
            "personhood": cell(
                "none", "No AI personhood; Singapore's Model AI Governance Framework is voluntary guidance for humans/firms.",
                "oecd_nav", confidence="medium", direction="deny"),
        },
        confidence="medium",
    ),

    juris(
        "ARE",
        "No AI personhood. The UAE is AI-forward in strategy but treats AI as property, not a person — the "
        "opposite of granting it status.",
        {
            "personhood": cell(
                "none", "No AI personhood; legal commentary and strategy treat AI as property/tools owned by humans.",
                "ae_property", confidence="low", direction="deny", verify=True),
        },
        confidence="low",
    ),

    # ---- The "approaching grant" end (still nowhere near +5) ----
    juris(
        "ARG",
        "PROPOSED — not enacted. The Milei government submitted (~May 2026) a draft creating an AI-operated "
        "'non-human corporation' category. Pending in Congress; passage uncertain; no vote scheduled.",
        {
            "personhood": cell(
                "proposed", "A draft bill (amending Ley 19.550) would create an AI-operated 'non-human corporation' "
                "category — PROPOSED only; not enacted, passage uncertain.",
                "ar_bill", confidence="medium", direction="grant", verify=True),
            "property_contracts": cell(
                "proposed", "The same draft would let an AI-operated corporate vehicle hold assets/contract — proposed, not law.",
                "ar_bill", confidence="medium", verify=True),
        },
        confidence="medium",
        myth={
            "claim": "\"Argentina passed a law letting AI own and run businesses.\"",
            "verdict": "False as stated",
            "truth": "It is a PROPOSED bill submitted ~May 2026, not an enacted law. It is pending in Congress "
                     "with no vote scheduled and uncertain prospects. Accurate framing: Argentina has *proposed* "
                     "letting AI-operated corporations exist — not yet enacted.",
        },
    ),

    juris(
        "MHL",
        "Closest thing to 'approaching grant': the Marshall Islands grants legal personhood to DAOs (which can be "
        "AI-operated) — but the DAO is the person, and human members are still presupposed.",
        {
            # NB: status is "enacted" but direction="deny" — the DAO Act vests personhood in the
            # DAO/LLC, NOT in the AI, so it does NOT trigger the +5/+3 personhood-grant base in
            # compute_score. The "approaching grant" signal comes from the dao_personhood mechanism
            # bonus on property_contracts below (base 0 + mechanism +3 = +3). This is deliberate.
            "personhood": cell(
                "enacted", "The 2022 DAO Act lets DAOs register as LLCs with legal personhood — the closest a "
                "jurisdiction comes to AI-adjacent personhood, but it vests in the DAO, not the AI.",
                "mhl_dao", confidence="medium", direction="deny"),
            "property_contracts": cell(
                "enacted", "A registered DAO LLC can hold property and contract; a human-controlled AI can operate it "
                "— but it cannot own the entity in its own name, and the DAO needs a registered agent in the Republic.",
                "mhl_dao", confidence="medium", mechanism="dao_personhood"),
        },
        confidence="medium",
        myth={
            "claim": "\"The Marshall Islands gave AIs legal personhood.\"",
            "verdict": "Overstated",
            "truth": "It granted legal personhood to *DAOs* (as LLCs), not to AIs. An AI can operate such a DAO, "
                     "but the personhood belongs to the organisation — which still needs a registered agent in the Republic.",
        },
    ),

    # ---- Symbolic / abandoned / contrast cases (must score ZERO) ----
    juris(
        "SAU",
        "Symbolic only. Saudi Arabia's 2017 'citizenship' for the robot Sophia was a PR gesture with no legal "
        "framework, rights, or personhood. Scores zero by design.",
        {
            "personhood": cell(
                "symbolic", "The 2017 grant of 'citizenship' to the robot Sophia was ceremonial PR — no statute, "
                "no rights, no legal personhood followed.",
                "sophia", confidence="high", direction="deny"),
        },
        confidence="high",
        myth={
            "claim": "\"Saudi Arabia made an AI robot a citizen with legal rights.\"",
            "verdict": "False",
            "truth": "Sophia's 2017 'citizenship' was a symbolic announcement at a conference. No legal framework, "
                     "rights, or personhood exists — Harvard's Petrie-Flom Center called it 'ceremonial'.",
        },
    ),

    juris(
        "NZL",
        "Instructive contrast. New Zealand has granted legal personhood to a river (Te Awa Tupua / Whanganui) — "
        "proving non-human personhood is possible — but has NOT extended anything to AI.",
        {
            "personhood": cell(
                "none", "No AI personhood. NZ *has* given legal personhood to the Whanganui River (2017) — a "
                "non-human-personhood precedent that has not been extended to AI.",
                "nz_rivers", confidence="high", direction="deny"),
        },
        confidence="high",
    ),
]
