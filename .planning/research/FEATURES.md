# Feature Research

**Domain:** Academic ML-based Network Intrusion Detection System (LAN/WLAN) — CRISP-DM thesis deliverable
**Researched:** 2026-04-18
**Confidence:** HIGH (grounded in the student's own IEEE paper + CRISP-DM standard practice; verified against 2025 peer-reviewed literature on CICIDS2017 and SHAP-based IDS)

---

## Executive Framing

This is **not** a product feature landscape in the commercial sense. The "user" is a professor (Octavio José Salcedo Parra) grading a CRISP-DM thesis against an IEEE paper the student already committed to. Every "feature" must answer: *does this earn points at sustentación, or is it scope creep?*

The paper (`20202020028_EntregaNo3 (1).pdf`, Sections IV–VIII) already committed to:

1. A ML application that detects threats in LAN/WLAN via traffic behavior analysis (Sec IV — Objetivo General)
2. Three specific objectives (Sec V): baseline modeling, ML model with RF/XGBoost/Autoencoder/LSTM, and dashboard with 4-level risk classification + automatic notifications
3. CRISP-DM 6-phase methodology (Sec VI)
4. Three-layer architecture (Sec VII): capture, processing/AI, presentation
5. Three expected deliverables (Sec VIII): trained model + metrics, detection application, monitoring dashboard

**Implication:** Table stakes are *literally what the paper committed to*. Differentiators are what exceeds those commitments and shows rigor. Anti-features are anything the paper did NOT promise — those are scope creep masquerading as "professionalism."

---

## Feature Landscape

### Table Stakes (Paper Committed — Missing Any = Failing Grade)

Features the professor will explicitly check against the paper. Missing these means the sustentación fails the "does the implementation match the proposal?" test.

| Feature | Why Expected | Complexity | CRISP-DM Phase | Notes |
|---------|--------------|------------|----------------|-------|
| **EDA notebook on CICIDS2017** | Paper Sec VI-B explicitly commits to analysis of class distributions, missing values, relevant features | LOW | Phase 2 (Data Understanding) | Jupyter/Colab; include class imbalance histograms, correlation heatmap, null analysis per column. Must be re-runnable end-to-end. |
| **Cleaning pipeline** | Paper Sec VI-C commits to "limpieza de registros incompletos" | LOW | Phase 3 (Data Preparation) | Drop/impute NaN, infinite values (CICIDS2017 has `Flow Bytes/s = inf`), deduplicate. |
| **Min-Max normalization** | Paper Sec VI-C explicitly names Min-Max | LOW | Phase 3 | `sklearn.preprocessing.MinMaxScaler`; fit on train only (no leakage). |
| **Categorical encoding (protocols, TCP flags)** | Paper Sec VI-C explicitly names these | LOW | Phase 3 | One-hot for protocol; TCP flags already numeric in CICIDS2017. |
| **SMOTE class balancing** | Paper Sec VI-C explicitly commits to SMOTE | LOW | Phase 3 | `imbalanced-learn`; fit on TRAIN split only (common mistake: leakage). |
| **Flow-level feature extraction** | Paper Sec VI-C + Sec VII commit to volume, protocols, src/dst, temporal patterns | MEDIUM | Phase 3 | For own .pcap captures — use CICFlowMeter (Java) or `nfstream` (Python) to match CICIDS2017's 80-feature space. |
| **Train Random Forest** | Paper Sec VI-D explicitly lists it | LOW | Phase 4 (Modeling) | `sklearn.ensemble.RandomForestClassifier`. Cite [4] Ferreira's 94.3% as baseline reference. |
| **Train XGBoost** | Paper Sec VI-D explicitly lists it | LOW | Phase 4 | `xgboost`; cite [2] Almuhanna for generalization argument. |
| **Train Autoencoder** | Paper Sec VI-D explicitly lists it as "alternativa no supervisada" | MEDIUM | Phase 4 | Keras/TensorFlow; reconstruction-error threshold for anomaly flag. Train on BENIGN only. |
| **k=5 cross-validation** | Paper Sec VI-D explicitly commits to it | LOW | Phase 4 | `sklearn.model_selection.StratifiedKFold(n_splits=5)`. |
| **20% held-out test set** | Paper Sec VI-E explicitly commits to it | LOW | Phase 5 (Evaluation) | Separate from CV folds; never touched until final eval. |
| **Precision, Recall, F1, FPR metrics** | Paper Sec VI-E explicitly names these four | LOW | Phase 5 | `sklearn.metrics` + manual FPR = FP/(FP+TN). Report per-class AND macro/weighted. |
| **Model comparison table** | Paper Sec VI-E: "seleccionará el modelo con mejor F1-score y menor FPR" | LOW | Phase 5 | 3-row table: RF vs XGBoost vs Autoencoder on the 4 metrics. Document the winner selection. |
| **Export winner to .pkl** | PROJECT.md MODEL-05; implicit in paper Sec VI-F "modelo seleccionado se integrará" | LOW | Phase 6 (Deployment) | `joblib.dump` the full pipeline (scaler + encoder + classifier) as one artifact. |
| **FastAPI REST endpoint — classify flows** | PROJECT.md API-01; paper Sec VII "API REST expone los resultados" | LOW | Phase 6 | POST accepting a list of flows (JSON), returning label + confidence + risk. |
| **FastAPI endpoint — upload .pcap/CSV** | PROJECT.md API-02; paper's batch-first architecture | MEDIUM | Phase 6 | Accept multipart upload, run feature extraction, classify, return alert list. |
| **SQLite alert persistence** | PROJECT.md API-03; paper Tabla I: "SQLite (logs de eventos y alertas)" | LOW | Phase 6 | Columns: timestamp, src, dst, flow_id, predicted_class, risk_level, attack_type, segment (LAN/WLAN). |
| **Streamlit dashboard — upload + alert table** | PROJECT.md DASH-01; paper Sec VI-F and VIII | LOW | Phase 6 | File uploader, dataframe display with colored risk column. |
| **Risk classifier: 4 levels (bajo/medio/alto/crítico)** | Paper Sec V (third specific objective) explicitly names these 4 levels | LOW | Phase 6 | Rule: e.g., `confidence < 0.6 → bajo`, DoS+high conf → crítico. Document the mapping. |
| **Dashboard visualizations — attack counts, time series, risk distribution** | PROJECT.md DASH-02; paper Sec VI-F commits to visualización | LOW | Phase 6 | `streamlit.bar_chart` + plotly. 3 views minimum. |
| **Filter by attack type + LAN/WLAN segment** | PROJECT.md DASH-03; paper Sec VI-F: "filtrar por tipo de ataque o segmento de red" | LOW | Phase 6 | Streamlit selectbox/multiselect bound to DataFrame filter. |
| **Event history navigable from SQLite** | PROJECT.md DASH-03; paper Sec VI-F: "consultar el historial de eventos" | LOW | Phase 6 | Dashboard tab that lists past alerts from DB with date filter. |
| **README with install/run instructions** | PROJECT.md DOC-01; any academic project needs this | LOW | Phase 6 | `pip install -r requirements.txt` + `streamlit run app.py` — must work on Windows lab PC. |
| **Documentation of metrics + decisions + limitations** | PROJECT.md DOC-02; CRISP-DM Phase 5/6 deliverables | LOW | Phases 5, 6 | One markdown doc mapping each CRISP-DM phase to evidence. |
| **Own .pcap captures for WLAN attacks (deauth + evil twin)** | PROJECT.md DATA-01; paper Sec III-D + Sec VI-B: CICIDS2017 gap-filling is *the* academic contribution | HIGH | Phase 2 | Must be done in UD lab with Cisco 2900 + Catalyst 2960. `aireplay-ng --deauth` for deauth; `airbase-ng` for evil twin. Requires monitor-mode capable NIC. |
| **Feature extractor from own .pcap → CICIDS2017 schema** | PROJECT.md DATA-02; without this, own captures are unusable by the trained model | MEDIUM | Phase 3 | `nfstream` or CICFlowMeter. Must produce the same 80 columns as CICIDS2017 training data. |

### Differentiators (Paper Hinted At or Implied — Strongly Boost Rigor)

Features the paper mentioned in passing, or that align with standard academic rigor for CRISP-DM ML theses. Not strictly required for passing, but dramatically strengthen the sustentación.

| Feature | Value Proposition | Complexity | CRISP-DM Phase | Notes |
|---------|-------------------|------------|----------------|-------|
| **SHAP feature importance per attack class** | Paper Sec I explicitly cites SHAP [4], Sec III-B endorses interpretability; PROJECT.md Context: "ayuda a sustentación académica" | MEDIUM | Phase 5 | `shap.TreeExplainer` for RF/XGBoost. Global summary plot + per-instance waterfall in the notebook. Huge sustentación win. |
| **Confusion matrix per model (normalized + absolute)** | Standard Phase 5 deliverable in any CRISP-DM ML project; makes FPR verifiable | LOW | Phase 5 | `sklearn.metrics.ConfusionMatrixDisplay`; include in both notebook and dashboard. |
| **ROC curve + AUC per class** | Publication-grade evaluation; [arxiv 2506.19877] identifies AUC as best-practice for CICIDS2017 | LOW | Phase 5 | `sklearn.metrics.roc_auc_score(multi_class='ovr')`. |
| **Per-attack-class metrics (not just macro)** | CICIDS2017 is heavily imbalanced; macro F1 hides weakness on rare attacks (e.g., Heartbleed) | LOW | Phase 5 | `classification_report(..., output_dict=True)` → table per class. |
| **Statistical comparison of 3 algorithms (paired t-test on CV folds)** | CRISP-DM Phase 5 best practice; shows the "mejor modelo" choice is not arbitrary | MEDIUM | Phase 5 | `scipy.stats.ttest_rel` on F1 scores across 5 folds. Report p-values. |
| **Feature importance visualization (native, not SHAP)** | Complements SHAP; RF and XGBoost give it for free | LOW | Phase 5 | `model.feature_importances_` bar chart. Top-20 features. |
| **Reproducibility — fixed seeds, requirements.txt pinned** | arxiv 2506.19877 explicitly names reproducibility (saved seeds, pinned deps) as CICIDS2017 evaluation best practice | LOW | Phase 3, 4, 6 | `np.random.seed(42)`, `torch.manual_seed(42)`, `random.seed(42)`, pinned `requirements.txt` with `==` not `~=`. |
| **Downloadable alert report (CSV/PDF)** | Paper Sec V: "genere notificaciones automáticas" — downloadable report satisfies this without building email infra | LOW | Phase 6 | `st.download_button` → CSV. PDF via `reportlab` is optional nice-to-have. |
| **Per-phase CRISP-DM documentation (not just final doc)** | The methodology IS the academic contribution; explicit phase-by-phase write-up shows methodological rigor | LOW | All phases | One subsection in README per CRISP-DM phase + pointers to evidence (notebook cells, code files). |
| **Baseline comparison vs. literature** | Paper cites [4] Ferreira 94.3% RF and [8] Moharam 0.99 XGBoost; showing YOUR numbers next to theirs contextualizes results | LOW | Phase 5 | One table: model, your F1, literature F1, citation. Even if yours is lower, acknowledging this shows scientific honesty. |
| **Unit tests for preprocessing pipeline** | Not strictly academic but shows engineering rigor; easy points | LOW | Phase 3, 6 | `pytest` — 3–5 tests: "scaler inverts correctly", "SMOTE increases minority count", "pipeline handles missing column". |
| **Inference latency measurement** | [Moharam 2025] and [Osman 2025] report inference timing; shows deployment-consciousness | LOW | Phase 5 | `time.perf_counter` around 1000 predictions. Report mean/p95 ms per flow. |
| **Per-segment (LAN vs WLAN) metric breakdown** | The paper's core contribution is filling the LAN/WLAN gap — metrics MUST be broken down by segment to prove the contribution | MEDIUM | Phase 5 | Tag each test sample with segment, compute F1 separately. This is *the* chart the professor wants to see. |
| **Error analysis — inspect misclassifications** | Standard Phase 5 activity; show the student understands WHY the model fails | MEDIUM | Phase 5 | Notebook cell: sample 10 false positives + 10 false negatives, describe patterns, propose mitigations. |
| **OpenAPI/Swagger doc auto-generated** | Free with FastAPI; PROJECT.md Key Decision cites "documentación automática" as FastAPI rationale | LOW | Phase 6 | Literally just runs at `/docs`. Screenshot it in README. |
| **Logging of model version + timestamp in every alert** | Basic MLOps hygiene; trivial to add; shows systems-thinking | LOW | Phase 6 | Add `model_version` column to SQLite alerts table; read from a `VERSION` file. |

### Anti-Features (Commonly Requested, Actively Harmful to Scope)

Features that LOOK professional but pull effort away from what earns the grade. The student is solo, has a semester deadline, and has already written the paper — *do not build these*.

| Feature | Why Requested (Surface Appeal) | Why Problematic | Alternative |
|---------|--------------------------------|-----------------|-------------|
| **User authentication / login** | "Real IDS has auth" | Explicitly out of scope in PROJECT.md; adds 2–3 days of work; professor doesn't care; paper never mentions user management | Single-user local app. State in README: "local demo, no auth; multi-user deferred as future work." |
| **Multi-tenancy / multiple admin accounts** | "Enterprise IDS" | Same as above, worse: requires RBAC model, DB schema changes, session management | Single SQLite file per run. |
| **Real-time streaming (live pcap tail, WebSocket push)** | "Real IDS monitors in real-time" | Paper Sec VII explicitly separates capture (external sniffers) from processing; PROJECT.md Out of Scope #1; Kafka/Redis explicitly forbidden; batch upload matches the paper | Batch upload model. If professor asks why not real-time: cite paper Sec VII (sniffers externos → .pcap → pipeline) — this is faithful to the written architecture. |
| **Docker / containerization** | "Professional deployment" | PROJECT.md Constraints explicitly forbids Docker; lab PCs may not have Docker; `pip install` is the committed path | `requirements.txt` with pinned versions + `venv` instructions in README. |
| **Kubernetes / cloud deployment (AWS, GCP)** | "Scalable" | Out of scope; no academic value; costs money; lab is on-prem | Local execution. Mention in "Future Work" if professor asks. |
| **Email / Slack / Telegram notifications** | Paper Sec V mentions "notificaciones automáticas" — student may think this implies push | PROJECT.md Out of Scope #7; paper's "notificaciones" is satisfied by dashboard alerts + 4-level risk coloring + downloadable report | Dashboard alert table + exportable CSV. Clarify in README that "notificaciones" = in-app alerts (consistent with paper's Sec VI-F which only talks about visualization). |
| **Live packet capture in browser** | "One-click demo" | Requires root/admin, monitor mode NIC in browser (impossible); PROJECT.md Out of Scope #1; paper explicitly uses external sniffers | Pre-record .pcap files for demo; ship 2–3 sample .pcap in repo (small, anonymized). |
| **LSTM / Variational Autoencoder** | Paper Sec V lists LSTM in specific objectives | Paper Sec IX explicitly defers LSTM + VAE to "trabajo futuro"; only RF + XGBoost + basic autoencoder are committed | Stick to the 3 committed algorithms. Explicitly frame LSTM as future work (matches paper verbatim). |
| **UEBA integration (user behavior analytics)** | Paper Sec III-C discusses UEBA | Paper Sec III-C positions UEBA as *complementary perspective from literature*, NOT as deliverable; PROJECT.md Out of Scope #6 | Mention in "Limitations / Future Work" section. |
| **Multi-model serving (choose algorithm from API)** | "Flexible" | PROJECT.md explicitly forbids this (Out of Scope #8); paper commits to "se seleccionará el modelo con mejor F1" — ONE model in production | Single winner model exported to .pkl. The 3-way comparison lives in the notebook only. |
| **React frontend** | Paper Tabla I listed "React o Streamlit" as options | PROJECT.md Key Decision: Streamlit chosen; rebuilding in React = 1–2 weeks of wasted effort | Streamlit. Already decided. |
| **Flask backend (instead of FastAPI)** | Paper Tabla I listed "Flask/FastAPI" | PROJECT.md Key Decision: FastAPI chosen for OpenAPI + Pydantic + async | FastAPI. Already decided. Consistent with paper (which listed both). |
| **PostgreSQL / production DB** | "Real apps use Postgres" | SQLite is committed in paper Tabla I; PostgreSQL = extra service, extra config, zero academic value | SQLite. Already decided. |
| **Scalability / load testing (locust, k6)** | "Professional project has perf tests" | No academic value; paper Sec IX lists "producción" as future work; solo student + semester deadline = no time | Mention inference latency (see differentiator above) — that's enough to show perf-awareness. |
| **CI/CD pipeline (GitHub Actions)** | "Good engineering" | No academic value; professor won't see it; not in PROJECT.md | Manual test runs before sustentación. |
| **Adversarial robustness testing** | "Security-focused" | Huge rabbit hole; paper doesn't commit to this; worthy of its own thesis | Future work mention. |
| **Zero-day detection / drift monitoring** | "Advanced IDS" | Paper Sec IX explicitly: "detección de ataques de día cero" is future work | Future work mention. |
| **Custom attack dataset augmentation beyond paper scope** | "More data is better" | CICIDS2017 + own deauth/evil-twin captures is exactly what paper committed; adding more dilutes scope | Stick to committed datasets. |
| **Hyperparameter search (GridSearch/Optuna) on all 3 models** | "More rigorous" | Can blow up training time from hours to days on 5.6M rows; paper doesn't commit to tuning | Use reasonable defaults + light tuning on the winner only. Document this choice. |
| **Ensemble of all 3 algorithms** | Paper Sec III-B cites ensembles [2] | Paper commits to selecting ONE model, not ensembling; ensemble adds complexity to deployment | Future work mention; winner-takes-all matches paper. |
| **Multi-language UI (English + Spanish)** | "Broader audience" | PROJECT.md Constraints: UI/docs in Spanish (Colombian audience) | Spanish only. Already decided. |

---

## Feature Dependencies

```
EDA notebook (Phase 2)
    └──requires──> CICIDS2017 downloaded + loaded
                       └──enables──> Cleaning pipeline (Phase 3)
                                         └──requires──> Min-Max normalization
                                                            └──requires──> Categorical encoding
                                                                               └──requires──> SMOTE (TRAIN only)
                                                                                                  └──enables──> Train 3 models (Phase 4)
                                                                                                                   └──requires──> k=5 CV
                                                                                                                                      └──enables──> Comparison table (Phase 5)
                                                                                                                                                        └──requires──> Precision/Recall/F1/FPR
                                                                                                                                                                         └──enables──> Winner selection
                                                                                                                                                                                          └──enables──> Export .pkl (Phase 6)
                                                                                                                                                                                                           └──enables──> FastAPI classify endpoint
                                                                                                                                                                                                                            └──enables──> /upload endpoint
                                                                                                                                                                                                                                             └──enables──> Risk classifier
                                                                                                                                                                                                                                                              └──enables──> SQLite persistence
                                                                                                                                                                                                                                                                               └──enables──> Streamlit dashboard
                                                                                                                                                                                                                                                                                                └──enables──> Filters + history

Own .pcap captures (Phase 2)
    └──requires──> Lab access + monitor-mode NIC
                       └──enables──> Feature extractor (Phase 3)
                                         └──must match──> CICIDS2017 80-feature schema
                                                              └──enables──> Unified dataset (CICIDS2017 + WLAN)
                                                                                └──enables──> Per-segment (LAN/WLAN) metric breakdown

SHAP analysis ──enhances──> Phase 5 evaluation (differentiator)
Per-attack metrics ──enhances──> Comparison table
Confusion matrix ──enhances──> FPR verification
Paired t-test ──enhances──> Winner selection (makes it defensible)
OpenAPI docs ──enhances──> API endpoints (free with FastAPI)

Real-time streaming ──CONFLICTS with──> Batch-first architecture (paper Sec VII)
Docker ──CONFLICTS with──> pip install constraint (PROJECT.md)
Multi-model serving ──CONFLICTS with──> Single winner export (PROJECT.md Out of Scope #8)
```

### Dependency Notes

- **Feature extractor (DATA-02) blocks own-pcap integration:** Without a tool that extracts CICIDS2017-compatible features from .pcap, the WLAN captures are useless. `nfstream` is the lowest-friction option; CICFlowMeter is the "canonical" tool but requires Java. Do this early in Phase 3.
- **SMOTE on TRAIN only:** If SMOTE runs before train/test split, the test set leaks synthetic samples → inflated metrics → sustentación failure when professor asks about leakage. This is the single most common pitfall (see PITFALLS.md).
- **Own captures must happen before the semester ends:** Lab access has constraints; deauth attacks may need UD ethics approval. Do this in Phase 2 — do NOT leave for the last week.
- **SHAP requires tree-based model:** `shap.TreeExplainer` is fast for RF/XGBoost; `shap.KernelExplainer` for Autoencoder is slow. If autoencoder wins, SHAP becomes harder. Plan for RF or XGBoost winning (most likely per literature).
- **Risk classifier depends on model confidence:** Autoencoder outputs reconstruction error (not probability); need to define a distinct risk mapping for it. Easier if RF/XGBoost wins.

---

## MVP Definition

### Sustentación-Ready (v1 — must have before demo day)

Everything under **Table Stakes** above. This is non-negotiable.

Minimal acceptance criteria per CRISP-DM phase:

**Phase 1 (Business Understanding):**
- [ ] README section stating the 6 attacks (ARP spoofing, deauth 802.11, evil twin, lateral VLAN, DoS, port scan) and the problem statement — copied/adapted from paper Sec II

**Phase 2 (Data Understanding):**
- [ ] EDA notebook run end-to-end with CICIDS2017 loaded + distributions + correlations
- [ ] At least 2 .pcap files from UD lab (1 deauth, 1 evil-twin minimum)

**Phase 3 (Data Preparation):**
- [ ] Preprocessing notebook/module: clean + Min-Max + encode + SMOTE
- [ ] Feature extractor from .pcap → CICIDS2017 schema

**Phase 4 (Modeling):**
- [ ] 3 trained models (RF, XGBoost, Autoencoder) with k=5 CV
- [ ] Saved artifacts for all 3 (even though only winner is exported for deployment)

**Phase 5 (Evaluation):**
- [ ] Comparison table with Precision/Recall/F1/FPR for 3 models
- [ ] Winner selected with documented rationale (best F1 + lowest FPR)
- [ ] 20% held-out test set evaluation

**Phase 6 (Deployment):**
- [ ] FastAPI with `/classify` (JSON) + `/upload` (.pcap/CSV) endpoints
- [ ] SQLite persistence of alerts
- [ ] Streamlit dashboard: upload → alerts table → 3 visualizations → filters → history
- [ ] 4-level risk classification (bajo/medio/alto/crítico) with documented rules
- [ ] README works on a fresh Windows lab PC via `pip install -r requirements.txt`

### Differentiators to Add If Time Permits (v1.1 — ordered by ROI for grade)

Priority order for picking up differentiators given tight timeline:

1. **Confusion matrix + per-attack metrics** (Phase 5) — ~2 hours, huge sustentación value
2. **SHAP feature importance** (Phase 5) — ~4 hours, explicitly mentioned in paper, strong rigor signal
3. **Per-segment (LAN vs WLAN) metric breakdown** (Phase 5) — ~3 hours, directly proves the paper's core contribution
4. **Baseline comparison vs. literature** (Phase 5) — ~1 hour, contextualizes results
5. **Paired t-test on CV folds** (Phase 5) — ~2 hours, makes winner choice defensible
6. **Reproducibility hardening — fixed seeds + pinned deps** (cross-cutting) — ~1 hour, cited in arxiv 2506.19877 as best practice
7. **Downloadable CSV alert report** (Phase 6) — ~1 hour, satisfies paper's "notificaciones" clause
8. **Error analysis — inspect misclassifications** (Phase 5) — ~3 hours, shows deep understanding
9. **Inference latency measurement** (Phase 5) — ~1 hour, shows deployment-consciousness
10. **Unit tests for preprocessing** (Phase 3) — ~2 hours, engineering rigor

### Explicitly Deferred to "Future Work" Section of Final Report

- LSTM / Variational Autoencoder (paper Sec IX already frames as future work — restate verbatim)
- Real-time streaming ingestion
- UEBA integration
- Zero-day detection
- Production deployment / scalability
- Adversarial robustness
- Multi-model API serving
- User authentication + multi-tenancy
- Email/Slack notifications
- Hyperparameter search at scale

Framing these as "future work" in the final report is itself a sustentación asset — it shows the student knows the limits of the current deliverable.

---

## Feature Prioritization Matrix

| Feature | Grade Value | Implementation Cost | Priority |
|---------|-------------|---------------------|----------|
| EDA notebook | HIGH | LOW | P1 |
| Cleaning + normalization + encoding pipeline | HIGH | LOW | P1 |
| SMOTE on TRAIN only | HIGH | LOW | P1 |
| Train RF + XGBoost + Autoencoder | HIGH | MEDIUM | P1 |
| k=5 cross-validation | HIGH | LOW | P1 |
| Precision/Recall/F1/FPR per model | HIGH | LOW | P1 |
| 20% held-out test evaluation | HIGH | LOW | P1 |
| Winner selection + export to .pkl | HIGH | LOW | P1 |
| FastAPI /classify + /upload endpoints | HIGH | MEDIUM | P1 |
| SQLite alert persistence | HIGH | LOW | P1 |
| Streamlit dashboard (upload + table + viz + filters + history) | HIGH | MEDIUM | P1 |
| 4-level risk classifier | HIGH | LOW | P1 |
| Own .pcap captures (deauth + evil twin) | HIGH | HIGH | P1 |
| Feature extractor .pcap → CICIDS2017 schema | HIGH | MEDIUM | P1 |
| README with install/run | HIGH | LOW | P1 |
| Per-phase CRISP-DM documentation | HIGH | LOW | P1 |
| SHAP feature importance | HIGH | MEDIUM | P2 |
| Confusion matrix + per-attack metrics | HIGH | LOW | P2 |
| Per-segment (LAN vs WLAN) metric breakdown | HIGH | MEDIUM | P2 |
| Baseline comparison vs. literature | MEDIUM | LOW | P2 |
| Paired t-test on CV folds | MEDIUM | LOW | P2 |
| Reproducibility (seeds + pinned deps) | MEDIUM | LOW | P2 |
| Downloadable CSV alert report | MEDIUM | LOW | P2 |
| Error analysis of misclassifications | MEDIUM | MEDIUM | P2 |
| ROC + AUC per class | MEDIUM | LOW | P2 |
| OpenAPI/Swagger doc | MEDIUM | LOW | P2 (free with FastAPI) |
| Inference latency measurement | MEDIUM | LOW | P3 |
| Unit tests for preprocessing | MEDIUM | LOW | P3 |
| Model version logged in alerts | LOW | LOW | P3 |
| Feature importance (native) | LOW | LOW | P3 (redundant if SHAP done) |
| Anything in Anti-Features section | NEGATIVE | any | DO NOT BUILD |

**Priority key:**
- **P1:** Must have — directly committed in the paper or PROJECT.md. Missing any = sustentación risk.
- **P2:** Should have — strong rigor signal, explicit sustentación wins, feasible in remaining time.
- **P3:** Nice to have — engineering polish; pick up only if all P1 + P2 are done.

---

## CRISP-DM Phase Mapping Summary

| Phase | Table Stakes | Differentiators |
|-------|--------------|-----------------|
| **1. Business Understanding** | Problem statement (6 attacks), objective general + 3 specific objectives, risk levels definition | Mapping each feature to business value; success criteria documented |
| **2. Data Understanding** | CICIDS2017 EDA (distributions, missing, correlations); own .pcap captures (deauth + evil twin) | Data quality report; per-attack sample counts; class imbalance ratio documented |
| **3. Data Preparation** | Cleaning, Min-Max, categorical encoding, SMOTE (train only), flow feature extraction | Pipeline unit tests; data versioning; seed fixed; leakage-prevention doc |
| **4. Modeling** | Train RF, XGBoost, Autoencoder with k=5 CV | Hyperparameter notes; per-fold results; training time logged |
| **5. Evaluation** | Precision/Recall/F1/FPR table for 3 models; 20% held-out evaluation; winner selected | Confusion matrix, ROC/AUC, SHAP, per-attack metrics, per-segment metrics, paired t-test, baseline vs literature, error analysis, inference latency |
| **6. Deployment** | FastAPI endpoints, SQLite persistence, Streamlit dashboard, 4-level risk, filters, history, README with install | OpenAPI docs, downloadable report, model version tagging |

---

## Recommendations for This Specific Situation

**Context:** Solo student, semester deadline, paper already written and evaluated, Windows lab PCs, no budget for infra.

1. **Treat the paper as a contract.** Every feature in "Table Stakes" is a line the professor will check against Sections IV–VIII of the paper. Don't deviate unless the deviation is explicitly defended in the final report.

2. **Finish P1 first — no exceptions.** A 100% complete P1 project beats a 70% P1 + shiny SHAP demo. The professor will grade against the paper first, then polish second.

3. **Own .pcap captures are the single biggest risk.** They require lab access, a monitor-mode NIC, and may need permissions. Start this in week 1 of Phase 2 — if it slips to week 10, it may not be possible at all.

4. **SHAP is the #1 differentiator to invest in.** The paper already cites SHAP [ref 4], the PROJECT.md explicitly names it as sustentación-boosting, and it's the single cheapest "academic rigor" win (2–4 hours for RF/XGBoost). Do this if you do anything beyond P1.

5. **Per-segment (LAN vs WLAN) metrics are the second biggest differentiator.** The paper's entire academic contribution is filling the LAN/WLAN gap. If you don't break metrics down by segment, you haven't proven the contribution. This is what the professor is looking for.

6. **Do not build anything in the Anti-Features list.** Each one looks "professional" but costs 1–5 days and earns zero grade points. Every hour on auth/Docker/React is an hour not spent on SHAP or per-segment metrics.

7. **Keep the model comparison in the notebook, not the API.** The paper commits to "ONE winner model in production." Multi-model serving is an anti-feature.

8. **Write the "Future Work" section early.** Listing LSTM, real-time, UEBA, zero-day, etc. as future work in the final report turns every anti-feature you didn't build into an asset ("I recognized the scope boundary").

9. **Reproducibility is cheap insurance.** Fixed seeds + pinned `requirements.txt` costs 1 hour. If the professor tries to re-run on demo day and it fails, it's catastrophic. Do this.

10. **Demo script > live demo.** Pre-record the `streamlit run` + upload + classify flow as a backup. If lab Wi-Fi fails or a dependency breaks, you have a fallback.

---

## Sources

**Primary (committed deliverables):**
- `/Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/20202020028_EntregaNo3 (1).pdf` — IEEE paper, Sections IV–VIII (objectives, CRISP-DM, architecture, expected results)
- `/Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/.planning/PROJECT.md` — Current requirements and scope

**Verified best practices (2025 literature):**
- [Evaluating Machine Learning Models on CICIDS2017 (arXiv 2506.19877)](https://arxiv.org/pdf/2506.19877) — Reproducibility and AUC/FAR best practices on CICIDS2017 (HIGH)
- [Evaluation of ML Techniques for Traffic Flow-Based Intrusion Detection (PMC9740321)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9740321/) — Decision-tree-based methods (RF) as benchmark for CICIDS2017 (HIGH)
- [Frontiers: Systematic review on XAI integration in IDS (2025)](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2025.1526221/full) — SHAP as dominant XAI technique in IDS (HIGH)
- [Frontiers: Evaluating ML-based IDS with Explainable AI (2025)](https://www.frontiersin.org/journals/computer-science/articles/10.3389/fcomp.2025.1520741/full) — SHAP for per-flow feature contribution in IDS (HIGH)
- [CRISP-DM Explained (Udacity, 2025)](https://www.udacity.com/blog/2025/03/crisp-dm-explained-a-proven-data-mining-methodology.html) — CRISP-DM 6-phase structure (HIGH)

**Cited in paper (referenced by student):**
- [4] Ferreira et al. — RF at 94.3% on CICIDS2017 + SHAP (paper's own baseline)
- [2] Almuhanna & Dardouri — XGBoost/RF/GNN/LSTM/Autoencoder ensemble on CICIDS2017
- [8] Moharam et al. — XGBoost at 0.99 on radio environment (jamming detection)
- [5] Coscia et al. — UEBA clustering (cited as complementary, not a deliverable)

---

*Feature research for: Academic ML-IDS (LAN/WLAN) CRISP-DM thesis*
*Researched: 2026-04-18*
