# Project Research Summary

**Project:** ProyectoRedes — Sistema inteligente de detección de amenazas en LAN/WLAN
**Domain:** Academic ML-based Network Intrusion Detection System (NIDS) — CRISP-DM thesis deliverable, solo student, Universidad Distrital (Colombia)
**Researched:** 2026-04-18
**Confidence:** HIGH

## Executive Summary

This is **not** a product; it is a CRISP-DM academic deliverable whose specification is the student's already-submitted IEEE paper (`20202020028_EntregaNo3 (1).pdf`). The research across all four dimensions converges on one conclusion: **treat the paper as a contract**. Every feature committed in Sections IV–VIII of the paper is a non-negotiable table stake; every "professional" feature that is not in the paper (auth, Docker, live capture, React, LSTM, multi-model serving) is scope creep that will cost grade points by consuming time away from things the examiner will actually check.

The recommended implementation is a **single `src/`-layout Python package (`ids/`) with two entry-point processes: FastAPI on port 8000 and Streamlit on port 8501 talking over HTTP**, backed by raw `sqlite3` for alert persistence and offline-trained `.pkl` artifacts produced by CRISP-DM phase-numbered Jupyter notebooks. The stack pins are prescriptive and time-sensitive: `pandas==2.2.3` (NOT 3.0, which released Jan 2026 with breaking string-dtype and CoW changes), `scikit-learn 1.8 + xgboost 3.2 + imbalanced-learn 0.14.1` (with `imblearn.pipeline.Pipeline`, NOT sklearn's, for SMOTE-in-CV correctness), `Keras 3.14 on TensorFlow 2.21` for the autoencoder, and `NFStream 6.6 + Scapy 2.7` for `.pcap` handling (PyShark is stale, CICFlowMeter-Java breaks the `pip install` constraint).

The two highest risks are (1) **data/methodology leakage** — SMOTE or Min-Max fitted before the train/test split, plus leaky identifier features (Flow ID, IPs, ports, timestamps) in CICIDS2017 that produce 99% accuracy numbers that collapse on real traffic — and (2) **paper-vs-code overclaim** — the paper's Objetivos Específicos promise detection of WLAN attacks (deauth 802.11, evil twin, ARP spoofing, lateral VLAN movement) that CICIDS2017 does not contain. Both risks are mitigable and must be mitigated proactively: the pipeline must be built inside `imblearn.Pipeline` from day one, and DOC-02 must carry an explicit "Limitaciones" section that scopes honestly what the CICIDS2017-trained model actually detects. The core academic differentiators — SHAP interpretability and per-segment (LAN vs WLAN) metric breakdown — are also the cheapest high-ROI wins during Fase 5 (Evaluación).

## Key Findings

### Recommended Stack

Stack is fully committed in PROJECT.md; research confirmed the choices and pinned exact versions. Verified live against PyPI on 2026-04-18 (see `STACK.md` for the full compatibility matrix and alternatives).

**Core technologies:**
- **Python 3.11.9** — committed; avoid 3.12+ (lab Windows wheels, tutorial availability)
- **pandas 2.2.3 (hard pin `<3.0`)** — pandas 3.0 (Jan 2026) introduces string-dtype + CoW breaking changes not yet supported by Streamlit, imbalanced-learn, or most tutorials; single most important pin
- **scikit-learn 1.8.0 + xgboost 3.2.0 + imbalanced-learn 0.14.1** — `imblearn.pipeline.Pipeline` (NOT sklearn's) is mandatory for SMOTE inside CV folds
- **Keras 3.14 on TensorFlow 2.21 backend** — autoencoder in ~20 lines; save as `.keras` (NOT `.h5`)
- **NFStream 6.6.0 (primary) + Scapy 2.7.0 (802.11 frames only)** — NFStream is the Python-native CICFlowMeter-compatible replacement; PyShark is stale (2023), CICFlowMeter-Java breaks `pip install`
- **FastAPI 0.136.0 + Uvicorn 0.44.0 + Pydantic 2.9+** — auto-OpenAPI docs at `/docs` IS the academic value-add
- **Streamlit 1.56.0 + Plotly 6.7.0** — dashboard; Plotly over matplotlib for interactivity during sustentación
- **Raw `sqlite3` stdlib (NOT SQLAlchemy)** — 4-5 tables; SQLAlchemy overkill for this scale
- **joblib 1.5.3** — serialize sklearn `Pipeline` (NOT raw pickle)
- **pytest 8.3.5** (NOT 9.x — stick to what online tutorials reference)
- **SHAP 0.51.0** — optional but paper explicitly name-drops it; highest-ROI differentiator

### Expected Features

Features are not product-landscape items; they are lines from paper Sections IV–VIII that the professor will check against the implementation. Scope creep is the enemy; a 100% complete P1 project beats a 70% P1 + SHAP demo.

**Must have (table stakes — direct paper commitments, P1):**
- EDA notebook on CICIDS2017 (distributions, missingness, correlations) — Fase 2
- Preparation pipeline: clean + Min-Max + categorical encoding + SMOTE (on TRAIN only, inside `imblearn.Pipeline`) — Fase 3
- Train Random Forest + XGBoost + Autoencoder with k=5 stratified CV — Fase 4
- 20% held-out test set + Precision/Recall/F1/FPR per model + comparison table + winner selection — Fase 5
- Winner exported to `.pkl` (full pipeline, not just classifier) — MODEL-05
- Own `.pcap` captures from UD lab (deauth + evil twin minimum) — DATA-01 — **highest execution risk, start week 1**
- Feature extractor from `.pcap` → CICIDS2017 schema (`nfstream`) — DATA-02
- FastAPI `/classify` (JSON batch) + `/upload` (multipart .pcap/CSV) endpoints — API-01, API-02
- SQLite alert persistence (timestamp, src, dst, flow_id, predicted_class, risk_level, attack_type, segment) — API-03
- Streamlit dashboard: upload → alert table (color by risk) → 3 visualizations → filters → history — DASH-01/02/03
- 4-level risk classifier (bajo/medio/alto/crítico) — pure function, documented mapping
- README works on Windows lab PC via `pip install -r requirements.txt` + `streamlit run` — DOC-01
- Per-phase CRISP-DM documentation — DOC-02

**Should have (differentiators, P2 — strong sustentación value):**
- **SHAP feature importance** (TreeExplainer on RF/XGBoost) — paper name-drops SHAP, ~4h work, biggest rigor signal
- **Per-segment (LAN vs WLAN) metric breakdown** — *the* chart that proves the paper's core academic contribution
- Confusion matrix + per-attack-class metrics + ROC/AUC per class
- Baseline comparison vs. literature (paper refs [4] Ferreira 94.3%, [8] Moharam 0.99)
- Paired t-test on 5 CV folds — makes winner selection defensible
- Reproducibility: fixed seeds (`42`) + strict `==` pins in `requirements.txt`
- OpenAPI/Swagger screenshot (free with FastAPI)
- Inference latency measurement (mean + p95)

**Defer / reject (anti-features — do NOT build):**
- User auth / multi-tenancy / RBAC — out of scope PROJECT.md
- Live packet capture in browser — paper explicitly says sniffers are external
- Docker / Kubernetes / Kafka / Redis / Celery — explicitly forbidden
- Email/Slack notifications — dashboard alerts satisfy "notificaciones" per paper Sec VI-F
- LSTM / Variational Autoencoder — paper Sec IX frames as future work
- UEBA integration — paper Sec III-C treats as complementary literature
- Multi-model serving — paper commits to ONE winner
- React frontend / Flask backend — PROJECT.md Key Decisions locked
- PostgreSQL / Alembic migrations — SQLite committed
- CI/CD / adversarial robustness / zero-day detection / hyperparameter search at scale

### Architecture Approach

The paper's three layers (captura / procesamiento+IA / presentación) are correct conceptually but under-specified for code. Architecture research refines them into **six code modules + two entry-point processes**, with a single `inference.classify_flows(df)` façade that both the FastAPI endpoint and the notebooks call — this is the key anti-drift control.

**Major components:**
1. **`ids.ingestion` + `ids.features`** — `.pcap`/CSV → pandas DataFrame → CICIDS2017-compatible 80-feature vector (NFStream for flows, Scapy for 802.11 frames)
2. **`ids.preprocess`** — loads trained `preprocess.pkl` at startup; ONLY `.transform()` at inference, never re-fit
3. **`ids.models`** — `registry.load_model("winner")` with `@lru_cache`; wraps `joblib.load` (RF/XGB) and `keras.load_model` (AE)
4. **`ids.risk`** — pure Python rule table `score(label, confidence, attack_type) → {bajo|medio|alto|crítico}`; fully unit-testable
5. **`ids.storage`** — raw `sqlite3` with three tables (`events`, `alerts`, `runs`); WAL journal mode at startup
6. **`ids.inference.classify_flows(df)` — the façade** — orchestrates features → preprocess → model → risk → storage; SINGLE code path for API + notebooks
7. **`ids.api`** — FastAPI routers: `classify.py`, `upload.py`, `events.py`, `metrics.py`; Pydantic schemas
8. **`dashboard/`** — Streamlit multipage (`Resumen`, `Alertas`, `Historial`); talks to API via `httpx`, NEVER imports `ids.inference` directly

**Key architectural decision:** Run FastAPI + Streamlit as **two separate local processes over HTTP on localhost**, launched by `run.py` / `make run`. Mirrors paper Figure 2, lets examiner `curl` the API live, prevents API from becoming dead code. Direct-import rejected; ASGI-mount rejected for Windows stability.

### Critical Pitfalls

Top four grade-tankers out of 20 domain-specific pitfalls:

1. **SMOTE applied before train/test split (data leakage)** — Beginner tutorials show this wrong pattern. If reported F1 on Infiltration/Heartbleed > 0.95, red flag. Prevent by using `imblearn.pipeline.Pipeline` from day one, with SMOTE + StratifiedKFold CV, split 80/20 BEFORE any resampling. Same pattern fixes Min-Max leakage (Pitfall 2).
2. **Training on leaky identifier features** — CICIDS2017 CSVs include `Flow ID`, `Source IP`, `Source Port`, `Destination IP`, `Destination Port`, `Timestamp`. Prevent by dropping these 6 columns explicitly in MODEL-01 with documented rationale; also drop `Fwd Header Length.1` (known CICFlowMeter duplicate bug).
3. **Using raw CICIDS2017 CSVs without addressing documented errors** — UNB's CSVs have 21 miscalculated features, duplicate flows (~5%), Inf/NaN in `Flow Bytes/s`. Prevent by surfacing in MODEL-01 ("Known Dataset Issues"), dropping duplicates/Inf, and pinning Engelen's fixed CICFlowMeter fork (or `nfstream`).
4. **Claiming detection of WLAN attacks while training only on CICIDS2017** — CICIDS2017 has NONE of deauth/evil twin/ARP spoof/VLAN lateral. Prevent with explicit "Limitaciones" section in DOC-02 scoping what the CICIDS2017 model actually detects, and either a separate rules-based detector on own captures OR clearly labeling WLAN output as "heuristic."

Additional high-impact pitfalls: Autoencoder threshold chosen on test (Pitfall 6), missing FPR (7), cross-dataset drop (8), pickle version mismatch (10), SQLite locks under concurrent access (13 — `PRAGMA journal_mode=WAL`).

**Seven paper-vs-code over-promises (PAPER-GAP flags) must be reconciled in DOC-02 before sustentación:** WLAN attack claim, LSTM in objectives, `94.3%` reference, automatic admin notifications, metrics on own captures, RSSI/management-frame features, production validation.

## Implications for Roadmap

Research converges on a **roadmap that mirrors CRISP-DM's 6 phases grouped into execution-friendly chunks aligned with the critical path in `ARCHITECTURE.md`**. Solo student, semester deadline; each phase should produce a visible artifact suitable for sustentación evidence.

### Phase 1: Scaffolding + Fase 1 (Business Understanding) + Data Acquisition Kickoff
**Rationale:** Everything depends on (a) importable `ids` package and (b) dataset access. WLAN captures are the biggest schedule risk — must start week 1.
**Delivers:** `pyproject.toml` + `src/ids/` skeleton + `pip install -e .` working; pinned `requirements.txt`; `Makefile` (`setup/download-data/train/run/test`); Spanish README stub; CICIDS2017 downloaded; first `.pcap` captures scheduled in UD lab; documented risk matrix (bajo/medio/alto/crítico).
**Addresses:** DOC-01, foundational DATA-01
**Avoids:** Pitfall 15 (ad-hoc risk classifier), late-schedule surprises on WLAN captures

### Phase 2: CRISP-DM Fase 2 — Data Understanding (EDA)
**Rationale:** EDA before preparation; surfaces CICIDS2017 bugs + leaky features BEFORE they poison modeling. Scope-honesty check for paper claims happens here.
**Delivers:** `notebooks/01_eda.ipynb` — class distributions, missingness, correlations, duplicate detection, Inf/NaN detection, label normalization; explicit "Dropped Features" section; "Known Dataset Issues" section; 1-2 completed UD lab `.pcap` files (deauth, evil twin).
**Addresses:** MODEL-01, DATA-01 (first captures)
**Avoids:** Pitfalls 3 (leaky features), 4 (CICIDS errors), 17 (label casing), 19 (dtype warnings)

### Phase 3: CRISP-DM Fase 3 — Data Preparation + Feature Extraction
**Rationale:** Most dangerous leakage pitfalls live here. `imblearn.Pipeline` structure must be designed correctly HERE, not retrofitted.
**Delivers:** `notebooks/02_preparation.ipynb` + `src/ids/preprocess/pipeline.py` — train/test 80/20 split BEFORE resampling; `imblearn.pipeline.Pipeline(MinMaxScaler → OneHot → SMOTE)`; `preprocess.pkl` saved; `src/ids/features/flow_extractor.py` with pinned NFStream; schema validation test.
**Uses:** pandas 2.2.3, sklearn 1.8, imbalanced-learn 0.14.1, NFStream 6.6
**Implements:** `ids.preprocess`, `ids.features`, `ids.ingestion`
**Avoids:** Pitfalls 1 (SMOTE leakage), 2 (scaler leakage), 9 (schema mismatch), 11 (OOM via subsampling)

### Phase 4: CRISP-DM Fase 4 — Modeling (RF + XGBoost + Autoencoder)
**Rationale:** Three algorithms with k=5 CV. Autoencoder needs distinct train/val/test split on benign-only — not copy-paste of supervised setup.
**Delivers:** `notebooks/03_training.ipynb` — RF + XGBoost inside `imblearn.Pipeline` with `StratifiedKFold(5)`; Autoencoder on benign-only train with Keras 3 / TF, threshold from validation 95/99th percentile; `data/models/{random_forest,xgboost,autoencoder}.pkl` + `.keras`; bundled `LabelEncoder` + `feature_names` + `sklearn_version`.
**Uses:** sklearn 1.8, xgboost 3.2, Keras 3.14 on TF 2.21, joblib 1.5.3
**Implements:** `ids.models.{random_forest,xgboost_model,autoencoder,registry}`
**Avoids:** Pitfalls 6 (AE threshold leakage), 10 (pickle mismatch — pins set HERE), 14 (LabelEncoder not persisted)

### Phase 5: CRISP-DM Fase 5 — Evaluation + Winner Selection (+ Differentiators)
**Rationale:** Where grade is won or lost. Paper requires Precision/Recall/F1/FPR + "mejor F1 con menor FPR." Differentiators (SHAP, per-segment) earn outsized rigor signal cheap. Cross-dataset evaluation lives here.
**Delivers:** `notebooks/04_evaluation.ipynb` — full metrics table for 3 models; confusion matrices; ROC + PR curves; 20% held-out test evaluation; **SHAP `TreeExplainer` summary + per-class force/waterfall plots**; **per-segment (LAN vs WLAN) metric breakdown** on own captures; paired t-test on 5 CV folds; baseline comparison vs. paper refs [4]/[8]; winner exported as `data/models/winner.pkl`; `docs/model_metrics.md`; `notebooks/05_wlan_captures.ipynb`.
**Uses:** sklearn metrics, SHAP 0.51.0, scipy.stats
**Implements:** Consumes Phase 4 artifacts
**Avoids:** Pitfalls 7 (missing FPR), 8 (cross-dataset drop hidden), 16 (no SHAP). **Forces PAPER-GAP reconciliation** into DOC-02 "Limitaciones" subsection.

### Phase 6: CRISP-DM Fase 6 — Deployment (Inference Façade + API + Storage)
**Rationale:** Only after winner + preprocess.pkl exist. Façade first (tested offline with CSV fixtures), then storage, then API.
**Delivers:** `src/ids/inference.py` (`classify_flows(df)` façade) + unit tests; `src/ids/storage/` with raw sqlite3 + WAL mode + `events`/`alerts`/`runs` tables; `src/ids/api/` with FastAPI + 4 routers (`classify`, `upload`, `events`, `metrics`); Pydantic schemas; model loaded once via `@app.on_event("startup")`; OpenAPI at `/docs`.
**Uses:** FastAPI 0.136 + Uvicorn 0.44 + Pydantic 2.9; raw `sqlite3`; joblib + Keras loaders
**Implements:** `ids.inference`, `ids.storage`, `ids.api`
**Avoids:** Pitfalls 10 (pickle — clean-venv tested), 12 (firewall — bind 127.0.0.1), 13 (SQLite locks — WAL)

### Phase 7: Dashboard (Streamlit Multipage) + Integration
**Rationale:** Consumes the API, so API contract must be settled first. Building last also means mental model of risk table + filters is already validated.
**Delivers:** `dashboard/app.py` + `pages/{Resumen,Alertas,Historial}.py` + `components/{uploader,alert_table,charts}.py` + `api_client.py` (httpx wrapper); color-coded risk column; 3 Plotly visualizations (time series, attack-type bar, risk distribution pie); filters (attack type, LAN/WLAN); history tab querying `/events`; `.streamlit/config.toml` with `maxUploadSize=1024`; downloadable CSV (`st.download_button`).
**Uses:** Streamlit 1.56, Plotly 6.7, httpx
**Implements:** `dashboard/` consumer (script-only)
**Avoids:** Pitfall 18 (upload size), anti-pattern (dashboard importing `ids.inference` — enforced: only `api_client.IDSClient`)

### Phase 8: Polish + Reproducibility + Sustentación Readiness
**Rationale:** Demos fail on small ops issues (firewall, pickle version, missing model.pkl, stale env). Final phase bakes in robustness + sustentación artifacts.
**Delivers:** Full Spanish README (3-command install, tested on clean Windows lab PC); `run.py` launching API + dashboard; `make setup/train/run/test` all working; `.env.example`; `tests/` with feature-extraction-determinism + risk-scorer-branch-coverage + API smoke test; demo fast-path (pre-trained `model.pkl` carried with repo, not re-trained live); pre-recorded demo video backup; DOC-02 complete with "Limitaciones" addressing 7 PAPER-GAPs; sustentación dry-run on lab PC.
**Uses:** pytest 8.3.5, all pinned deps
**Avoids:** Pitfalls 10 (verified clean venv), 12 (Windows firewall), 20 (no cached model)

### Phase Ordering Rationale

- **CRISP-DM is the skeleton.** Paper is methodologically CRISP-DM; deviating invites "why is your implementation phase-ordered differently from your paper?" Phases 2–5 map 1:1 to CRISP-DM Fases 2–5.
- **Leakage prevention is a Phase 3 gate, not a Phase 5 fix.** Putting preparation in Phase 3 with `imblearn.Pipeline` baked in is the single biggest structural defense against Pitfalls 1/2/9. Retrofitting later costs 1–2 days of re-training.
- **WLAN captures kicked off in Phase 1.** Longest real-world lead time (lab access, NIC, ethics); deepest failure mode. Front-loading is insurance.
- **Façade (Phase 6) before API endpoints.** `classify_flows(df)` tested with CSV fixtures offline, gives confidence before HTTP is involved.
- **Dashboard after API (Phase 7).** Building dashboard before API freezes either API-in-Streamlit coupling (anti-pattern) or a re-spec'd API contract. API-first forces Pydantic schemas to be the contract.
- **Phase 8 is reproducibility insurance.** "Works on student's laptop" ≠ "works on examiner's lab PC." Clean-Windows-PC dry-run is the only way to catch Pitfalls 10 + 12 in time.

### Research Flags

Phases needing deeper research during planning (`/gsd:research-phase` recommended):
- **Phase 2 (EDA) + Phase 3 (Data Prep):** CICIDS2017 has 21 documented bugs (Engelen WTMC 2021 / Lanvin CRiSIS 2022) interacting with feature-extractor choice (original CICFlowMeter vs. Engelen fork vs. NFStream). Research tool + version before writing notebook 02.
- **Phase 4 (Autoencoder branch):** Structurally different from RF/XGBoost (benign-only training, validation-set threshold). Dedicated research on threshold methodology + integration into `classify_flows` façade.
- **Phase 5 (SHAP + per-segment metrics):** SHAP on RF/XGB is straightforward (`TreeExplainer`), but per-segment evaluation is novel — research how to tag CICIDS2017 rows vs. own-capture rows with `segment in {LAN, WLAN}` consistently.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Scaffolding):** Fully documented in `ARCHITECTURE.md`.
- **Phase 6 (API) + Phase 7 (Dashboard):** FastAPI + Streamlit via HTTP is canonical.
- **Phase 8 (Polish):** Checklist-driven (reuse `ARCHITECTURE.md` Reproducibility Checklist + `PITFALLS.md` "Looks Done But Isn't").

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Versions verified live against PyPI 2026-04-18; compat gotchas (pandas 3.0, imblearn-vs-sklearn Pipeline, `.h5` vs `.keras`) verified against official release notes |
| Features | HIGH | Grounded in student's IEEE paper (the contract) + PROJECT.md + 2025 peer-reviewed literature; table-stakes vs anti-features clearly delineated |
| Architecture | HIGH | Standard Python `src/`-layout; FastAPI+Streamlit-via-HTTP canonical; inference façade pattern well-established in MLOps |
| Pitfalls | HIGH | Primary sources: Engelen WTMC 2021 + Lanvin CRiSIS 2022 + scikit-learn/imbalanced-learn official "Common Pitfalls"; cross-dataset drop in arXiv 2402.10974 + PMC |

**Overall confidence:** HIGH

### Gaps to Address

- **WLAN captures feasibility:** Research assumes UD lab access + monitor-mode NIC in week 1. If either fails, Phase 1 must escalate (advisor, alternative WLAN dataset, or reduce WLAN scope). Early-checkpoint in Phase 1.
- **Feature extractor version (original CICFlowMeter vs. Engelen fork vs. NFStream):** NFStream recommended for simplicity + active maintenance, but feature names won't be byte-identical to UNB CSV columns. If evaluator demands column-name parity, swap to `cicflowmeter` Python port. Decide explicitly during Phase 3 research pass.
- **Autoencoder as potential winner:** All pitfall guidance (SHAP, risk-scorer confidence mapping) assumes RF or XGBoost wins. If AE wins, Phase 5 SHAP is harder (`KernelExplainer` slow) and Phase 6 risk scoring needs a distinct reconstruction-error→confidence mapping. Pre-define "AE wins" branch in Phase 4 research.
- **Per-segment metric breakdown methodology:** No standard recipe for CICIDS2017 (LAN) + own-capture (WLAN) joint evaluation. Dedicated micro-research in Phase 5 planning.
- **Labeled own-captures for cross-dataset evaluation:** If own captures are unlabeled, cross-dataset metrics may be qualitative only. Decide labeling strategy (manual + tool-assisted) during Phase 1 or 2.

## Sources

### Primary (HIGH confidence)

**Student's committed deliverables:**
- `20202020028_EntregaNo3 (1).pdf` — IEEE paper (Sections IV–VIII)
- `.planning/PROJECT.md`

**Version / compatibility (verified live 2026-04-18):**
- PyPI JSON for scikit-learn 1.8.0, pandas 2.2.3, xgboost 3.2.0, fastapi 0.136.0, streamlit 1.56.0, imbalanced-learn 0.14.1, nfstream 6.6.0, scapy 2.7.0, keras 3.14.0, tensorflow 2.21.0, pydantic, uvicorn, plotly 6.7.0, joblib 1.5.3, shap 0.51.0
- pandas 3.0 breaking changes: https://pandas.pydata.org/community/blog/pandas-3.0.html
- scikit-learn 1.8 release notes: https://scikit-learn.org/stable/whats_new/v1.8.html

**Peer-reviewed primary sources (pitfalls):**
- Engelen et al. WTMC 2021 (IEEE) — canonical CICIDS2017 bugs
- Lanvin et al. CRiSIS 2022 — LYCOS-IDS2017 corrected labels
- Engelen fixed CICFlowMeter fork: https://github.com/GintsEngelen/CICFlowMeter
- scikit-learn "Common Pitfalls": https://scikit-learn.org/stable/common_pitfalls.html
- imbalanced-learn "Common Pitfalls": https://imbalanced-learn.org/stable/common_pitfalls.html
- arXiv 2402.10974 — cross-dataset generalization

**Architecture references (FastAPI + Streamlit pattern):**
- TestDriven.io, NVIDIA Developer Blog, Pybites, mafda/ml_with_fastapi_and_streamlit

### Secondary (MEDIUM confidence)

- Frontiers 2025 — SHAP in IDS systematic review
- PMC9740321 — decision-tree benchmarks on CICIDS2017
- arXiv 2506.19877 — CICIDS2017 best practices
- Udacity 2025 — CRISP-DM 6-phase
- Towards Data Science — SMOTE-in-CV + preprocessing leakage (cross-verified against primary sources)

### Tertiary (LOW confidence)

- PyShark v0.6 (April 2023) — used as "avoid" reference, not a recommendation
- Gradio / Dash — not adopted; Streamlit locked

---
*Research completed: 2026-04-18*
*Ready for roadmap: yes*
