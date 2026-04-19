# Stack Research

**Domain:** Academic ML-based Network Intrusion Detection System (IDS) for LAN/WLAN — batch pipeline on CICIDS2017 + custom .pcap, FastAPI + Streamlit web app
**Researched:** 2026-04-18
**Confidence:** HIGH (all versions verified against PyPI live metadata on 2026-04-18; compatibility gotchas verified against official release notes)

---

## TL;DR — Prescriptive Stack

- **Python 3.11** (committed) → pin to `3.11.9+`. Do NOT upgrade to 3.12/3.13 now; student's Windows lab environment may not have newer builds.
- **Pandas 2.2.3** — NOT 3.x. Pandas 3.0 (Jan 2026) introduced breaking changes (`str` dtype, CoW semantics) that will bite an academic project.
- **NumPy 2.2.x** — latest stable, compatible with pandas 2.2.3 and sklearn 1.8.
- **Scikit-learn 1.8.0** — Pipeline + ColumnTransformer for reproducible preprocessing.
- **XGBoost 3.2.0** — scikit-learn-compatible API for plug-in into sklearn Pipeline.
- **imbalanced-learn 0.14.1** — SMOTE (and `Pipeline` variant that understands resamplers).
- **Keras 3.14 on TensorFlow backend** — autoencoder. Lighter than PyTorch for a single model; integrates with sklearn via custom wrapper.
- **NFStream 6.6.0** — pcap → CICIDS2017-compatible flow features (primary) + **Scapy 2.7.0** (for 802.11 deauth/evil-twin parsing which NFStream does not cover).
- **FastAPI 0.136.0 + Uvicorn 0.44.0 + Pydantic 2.9+** — API layer.
- **Streamlit 1.56.0 + Plotly 6.7** — dashboard + interactive charts.
- **SQLite via raw `sqlite3` (stdlib)** — NOT SQLAlchemy. Overkill for 4-5 tables of event logs in an academic demo.
- **joblib 1.5.3** — serialize sklearn Pipeline (NOT pickle directly; NOT `.h5` for Keras — use `model.save(".keras")`).
- **pytest 8.x** (NOT 9.x yet — 9.x requires Python ≥3.10 but has fewer extension examples online and the student will Google for tutorials).
- **JupyterLab 4.5** for EDA/CRISP-DM notebooks.

---

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.11.9 | Runtime | Already committed in PROJECT.md. Stable, widely supported in Windows lab environments, compatible with ALL libraries below. Avoid 3.12+ for now (some tutorials students Google still reference 3.11). |
| FastAPI | 0.136.0 | REST API (`/classify`, `/upload_pcap`) | Committed in PROJECT.md. Automatic OpenAPI docs are a huge academic sustentation advantage. Pydantic-based validation means input errors don't reach the ML pipeline. |
| Uvicorn | 0.44.0 (with `[standard]`) | ASGI server for FastAPI | Canonical FastAPI pairing. `[standard]` extras include `watchfiles` (auto-reload for dev) and `uvloop` on Linux/Mac. |
| Pydantic | 2.9+ | Request/response schemas | Transitively required by FastAPI ≥0.128. Use it explicitly for `AlertOut`, `FlowIn`, `RiskLevel` enum. |
| Streamlit | 1.56.0 | Dashboard (upload, tables, charts, filters) | Committed in PROJECT.md. Natively understands pandas DataFrames. `st.file_uploader`, `st.dataframe`, `st.metric`, `st.plotly_chart` cover every DASH-0X requirement. |
| Scikit-learn | 1.8.0 | Random Forest, preprocessing, Pipeline, metrics | Committed. `sklearn.pipeline.Pipeline` is the correct unit of serialization (MODEL-05). `classification_report`, `confusion_matrix`, cross-validation (`StratifiedKFold`) cover MODEL-03/04. |
| XGBoost | 3.2.0 | Gradient boosting model | Committed. Has sklearn-compatible `XGBClassifier` so it drops into `Pipeline`. Handles class imbalance natively via `scale_pos_weight` as a backup to SMOTE. |
| Pandas | **2.2.3** (NOT 3.0.x) | DataFrame manipulation | See "Version Compatibility" — pandas 3.0 released Jan 2026 with breaking changes that will silently cause surprises (string dtype inference, strict CoW). For a student with a thesis deadline, **stay on 2.2.3**. |
| NumPy | 2.2.x | Array math | Compatible with pandas 2.2.3, sklearn 1.8, XGBoost 3.2. Pin `>=2.0,<2.5`. |
| SQLite (stdlib `sqlite3`) | Python 3.11 bundled | Event/alert persistence (API-03) | Zero install, zero config. File-based — matches constraint "must run with `pip install` + `streamlit run`". Use stdlib directly; see "What NOT to Use" for SQLAlchemy rationale. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| imbalanced-learn | 0.14.1 | SMOTE for DATA prep (MODEL-02) | Use `imblearn.over_sampling.SMOTE` + `imblearn.pipeline.Pipeline` (NOT sklearn's Pipeline — sklearn's Pipeline does not understand resamplers). Requires scikit-learn ≥1.4.2, <2. |
| NFStream | 6.6.0 | pcap → flow features (DATA-02) — primary tool | Handles bidirectional flow aggregation, produces 80+ features including timing/volume that align conceptually with CICIDS2017's CICFlowMeter-derived features. Outputs pandas DataFrame directly. Actively maintained (Python 3.14 support), widely cited in recent IDS papers. |
| Scapy | 2.7.0 | 802.11 deauth/evil-twin detection from monitor-mode .pcap | Use ONLY for WLAN-specific layer 2 parsing (Dot11 frames, management frames). NFStream does flow-level; Scapy reads individual 802.11 frames which is what DATA-01 requires for deauth detection. Released Dec 2025, actively maintained. |
| Keras | 3.14.0 | Autoencoder (MODEL-03, third algorithm) | Keras 3 is backend-agnostic. Use TensorFlow 2.21 backend (most tutorials online, most stable Windows wheels). A 4-layer dense autoencoder in Keras = ~20 lines of code. Save as `model.keras` (not `.h5`). |
| TensorFlow | 2.21.0 | Keras 3 backend | Installed as Keras 3 dependency. You do NOT write TF code directly; you write Keras code and TF runs it. Student does not need to learn TF. |
| Plotly | 6.7.0 | Interactive charts in Streamlit (DASH-02) | `st.plotly_chart(fig)` renders Plotly figures natively. Use for time series of events, attack type histograms, risk distribution. Superior to matplotlib for interactivity needed in a defense/sustentación. |
| Altair | 5.5 | Fallback simple charts | Streamlit has `st.altair_chart` with zero configuration. Use for quick bar charts where Plotly is overkill. |
| joblib | 1.5.3 | Serialize sklearn Pipeline (MODEL-05) | `joblib.dump(pipeline, "model.pkl")` — the idiomatic way to persist sklearn artifacts with numpy arrays. NOT raw pickle (see "What NOT to Use"). |
| SHAP | 0.51.0 | Model interpretability for evaluation notebook (DOC-02, paper reference) | The paper explicitly references SHAP as value-add for academic sustentación. Works natively with XGBoost and RandomForest via `shap.TreeExplainer`. Defer if time-constrained — it's in the paper's "future work" zone, not a hard requirement. |
| python-multipart | 0.0.20 | FastAPI file uploads (API-02) | Required for `UploadFile` endpoint. FastAPI will crash at startup if missing when a file-upload endpoint is declared. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| JupyterLab | 4.5.6 | Runs MODEL-01 (EDA), MODEL-02 (prep), MODEL-03 (training) notebooks | Install from PyPI. Student's notebooks live in `notebooks/` directory; final pipeline goes into `src/` as importable modules. |
| pytest | 8.3.5 | Tests for `src/` modules (preprocess, predict, risk classifier) | **Pin to 8.x**, NOT 9.x. Pytest 9 (released 2026) is fine technically but most online tutorials/StackOverflow answers still reference 8.x. |
| nbconvert | 7.16+ | Export notebooks → HTML/PDF for DOC-02 deliverable | `jupyter nbconvert --to html notebook.ipynb` produces defense-ready artifacts. |
| papermill | 2.6+ | Parameterized re-execution of notebooks | Nice-to-have. Lets the student re-run the full CRISP-DM notebook chain from the command line, making reproducibility claim (DOC-02) defensible. Skip if time-constrained. |
| ruff | 0.8+ | Linter + formatter | Replaces black + isort + flake8. One tool, one config, fast. Optional but low cost. |

---

## Installation

Single `requirements.txt` for `pip install -r requirements.txt`:

```txt
# === Core runtime ===
python-version-pin  # ensure Python 3.11 via environment, not pip
numpy>=2.2,<2.5
pandas>=2.2.3,<3.0           # CRITICAL: do NOT upgrade to 3.0+ yet
scipy>=1.13                  # transitive from sklearn

# === ML ===
scikit-learn==1.8.0
xgboost==3.2.0
imbalanced-learn==0.14.1
joblib==1.5.3

# === Deep learning (autoencoder only) ===
keras==3.14.0
tensorflow==2.21.0           # Keras backend; pinned to avoid Windows wheel issues

# === Pcap / network ===
nfstream==6.6.0              # primary flow extractor
scapy==2.7.0                 # 802.11 frame parsing

# === Web API ===
fastapi==0.136.0
uvicorn[standard]==0.44.0
pydantic>=2.9,<3
python-multipart==0.0.20

# === Dashboard ===
streamlit==1.56.0
plotly==6.7.0
altair>=5.5                  # optional, fallback

# === Interpretability (optional, academic value-add) ===
shap==0.51.0
```

`requirements-dev.txt`:

```txt
jupyterlab==4.5.6
nbconvert>=7.16
papermill>=2.6
pytest>=8.3,<9
ruff>=0.8
```

Run commands (aligned with DOC-01):

```bash
python -m venv .venv
.venv\Scripts\activate                 # Windows lab
pip install -r requirements.txt
streamlit run app.py                   # Dashboard (DASH-01..03)
uvicorn api.main:app --reload          # FastAPI (API-01..03) — separate terminal
```

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| NFStream | CICFlowMeter (Python port, `hieulw/cicflowmeter`) | If the evaluator demands bit-for-bit feature compatibility with the original CICIDS2017 CSV columns. NFStream feature names differ slightly from CICFlowMeter's, though semantically equivalent. CICFlowMeter is Python 2/3 compat with uneven maintenance. |
| NFStream + Scapy | PyShark (tshark wrapper) | PyShark is viable but LAST RELEASE WAS 2023 (v0.6). Requires tshark installed on the host (extra install step on Windows lab). Scapy is pure-Python (no external deps) and actively maintained. |
| Keras 3 (TF backend) | PyTorch 2.9 | If the student already knows PyTorch. PyTorch is *heavier* to learn for just one autoencoder model; no advantage here. Keras 3 is specifically designed for 20-line-of-code prototypes. |
| Keras 3 (TF backend) | PyOD (Python outlier detection) | PyOD has a pre-built `AutoEncoder` class (sklearn-compatible fit/predict). **Seriously consider this** if the student wants the autoencoder to "just work" and drop into a sklearn-style comparison. Tradeoff: less educational, less visible in the defense. Keras is recommended because the paper mentions autoencoders as a first-class model. |
| Pandas 2.2.3 | Pandas 3.0.2 | Only if the student starts fresh with pandas 3 knowledge and is willing to debug string-dtype issues. For a deadline-driven academic project, NOT worth it. |
| Raw `sqlite3` | SQLAlchemy 2.0.49 | If the student wants to demonstrate ORM knowledge. For 2-4 log tables (events, alerts, maybe sessions), stdlib `sqlite3` with parameterized queries is simpler and has zero dependencies. SQLAlchemy adds migration tooling (Alembic) complexity that is out of scope. |
| joblib | Raw pickle | Never — joblib is optimized for numpy arrays (sklearn uses them internally). Pickle works but is slower and less conventional. |
| pytest | unittest (stdlib) | Only if the student does zero tests. pytest's `assert` + fixtures are much more approachable for a thesis-scale test suite. |
| FastAPI | Flask | NEVER — Flask is mentioned in the paper alongside FastAPI, but the student already committed to FastAPI. Flask lacks: Pydantic validation, auto-OpenAPI docs (which IS the academic value-add), async, type hints. |
| Streamlit | Gradio | Streamlit is broader (tables, sidebars, multi-page). Gradio is oriented toward single-model demos. Streamlit is the right choice here. |
| Streamlit | Dash | Dash is more powerful but requires Flask/React knowledge. Explicitly out of scope per PROJECT.md. |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| **Pandas 3.0.x** | Released Jan 2026. Breaking changes: strings infer to `str` dtype instead of `object`, Copy-on-Write is now default, deprecated API surfaces removed. Many tutorials and SO answers still assume 2.x semantics. Will cause silent bugs in feature engineering. | Pandas 2.2.3 (released Sep 2024, last 2.x release, battle-tested). |
| **Flask** | Committed OUT via PROJECT.md. Lacks Pydantic validation and auto-docs, the exact academic-value features mentioned in the paper's Section VII. | FastAPI 0.136.0 (already committed). |
| **TensorFlow (used directly)** | Verbose, heavy, and the student's autoencoder does not need distributed training or graph-mode tricks. | Keras 3.14 — just 20 lines for a 4-layer AE. TF runs underneath transparently. |
| **PyShark** | Last release April 2023 (~3 years stale as of April 2026). Requires tshark installed on every evaluator's Windows machine — breaks the "pip install + run" constraint. | NFStream (flow features) + Scapy (802.11 frames). Both pure-Python, both active. |
| **CICFlowMeter (original Java)** | Requires Java runtime on every evaluator machine. Breaks the install constraint. | NFStream 6.6.0 (Python-native, conceptually equivalent output). |
| **Raw pickle for sklearn models** | Pickle works but is not recommended by sklearn docs. Larger files, slower for numpy arrays. | `joblib.dump(pipeline, "model.pkl")`. |
| **`.h5` format for Keras** | Keras 3 deprecated `.h5` in favor of `.keras`. Saving in `.h5` will emit warnings and may break in future Keras versions. | `model.save("autoencoder.keras")` + `keras.models.load_model("autoencoder.keras")`. |
| **SQLAlchemy ORM** | Overkill for 2-4 tables in a demo. Adds declarative-base boilerplate and a migrations story (Alembic) that isn't needed. Thesis evaluators will not care about ORM vs raw SQL. | Stdlib `sqlite3` with parameterized queries + a `db.py` module that exposes `insert_alert(...)`, `list_alerts_by_segment(...)`. |
| **Sklearn `Pipeline` with SMOTE** | Silently broken — sklearn's Pipeline does NOT run `fit_resample` on intermediate steps during `fit()`, and leaves SMOTE bypassed at predict time (correctly) but also at CV time (incorrectly). | `imblearn.pipeline.Pipeline` — drop-in replacement that handles resamplers correctly in CV. |
| **Pytest 9.x** | Released 2026. Works, but most online examples the student will find reference pytest 8. | pytest 8.3.5. |
| **Async SQLite in FastAPI** | Adds `aiosqlite` complexity. For <100 rows/sec, sync `sqlite3` inside a `def` (not `async def`) endpoint is fine — FastAPI handles threading. | Sync endpoints for DB access. Save `async def` for endpoints that do I/O the student explicitly wants concurrent. |
| **scikit-learn `partial_fit` for autoencoder** | Not a sklearn-first concept. | Keras training loop with `model.fit(...)`. |
| **Conda / Poetry / uv** | PROJECT.md says `pip install -r requirements.txt` must work. Don't invent a second source of truth. | Plain `pip` + `venv` + `requirements.txt`. |

---

## Stack Patterns by Variant

### Variant A: "Fastest path to demo" (RECOMMENDED for this student)
- Drop SHAP. Drop papermill. Drop ruff.
- Notebooks stay as-is, train once, export `.pkl` and `.keras`.
- FastAPI exposes 3 endpoints (`/health`, `/classify`, `/upload`).
- Streamlit dashboard: 1 file `app.py`.
- Goal: working end-to-end in 2 weeks.

### Variant B: "Defense-oriented" (if time allows)
- Add SHAP feature importance to the EDA/evaluation notebook.
- Add papermill-parameterized notebooks for "reproduce my experiment" claim.
- Add a `tests/` directory with 5-10 pytest cases covering the preprocessing function.
- Goal: demonstrate methodological rigor during sustentación.

### Variant C: "If CICFlowMeter output must match CICIDS2017 byte-for-byte"
- Replace NFStream with `cicflowmeter` (Python port from `hieulw/cicflowmeter`, PyPI v0.5.0).
- Accept that it's less maintained than NFStream.
- Only go here if an evaluator explicitly demands column-name parity.

---

## Version Compatibility

### Known-good matrix (all verified against PyPI 2026-04-18)

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| scikit-learn 1.8.0 | Python 3.11–3.14, NumPy ≥1.24.1, SciPy ≥1.10, joblib ≥1.3 | Needs NumPy 2.x if using pandas 2.2.3. |
| pandas 2.2.3 | Python 3.9–3.12, NumPy ≥1.22, ≤2.x | Does NOT officially support Python 3.13. Student is on 3.11 → safe. |
| imbalanced-learn 0.14.1 | scikit-learn ≥1.4.2 <2, NumPy ≥1.25.2 <3 | Compatible with sklearn 1.8. |
| XGBoost 3.2.0 | Python ≥3.10, NumPy, pandas, scikit-learn (optional sklearn-compat API) | `XGBClassifier` plugs into sklearn Pipeline. |
| Keras 3.14.0 | Python ≥3.11, TF ≥2.16.1, JAX ≥0.4.20, PyTorch ≥2.1.0 | Pick ONE backend. Recommend TF. |
| TensorFlow 2.21.0 | Python 3.10–3.13 | Windows wheels stable. Will pull in ~500MB — acceptable for a student laptop. |
| FastAPI 0.136.0 | Python ≥3.10, Pydantic ≥2.9 | Pydantic 1.x NOT supported. |
| Streamlit 1.56.0 | Python ≥3.10, pandas 2.x (officially tested) | Streamlit does not yet officially list pandas 3.0 as tested → another reason to stay on pandas 2.2.3. |
| SHAP 0.51.0 | Supports XGBoost, sklearn tree models | `shap.TreeExplainer(rf_model)` and `shap.TreeExplainer(xgb_model)` both work. |
| NFStream 6.6.0 | Python 3.9–3.14 | Cross-platform (Linux, Mac, Windows). |
| Scapy 2.7.0 | Python 3.7+ | On Windows, needs Npcap (bundled with Wireshark — student already has it per Fase 2 of CRISP-DM). |

### Critical compatibility gotchas

1. **Pandas 3.0 ↔ Everything:** As of April 2026, pandas 3.0 (Jan 2026) is NOT yet officially tested by Streamlit, imbalanced-learn, NFStream, or most tutorials. **Pin `pandas<3.0`**. This is the single most important constraint in this stack.

2. **sklearn `Pipeline` ↔ SMOTE:** The stock `sklearn.pipeline.Pipeline` silently drops `fit_resample` calls. Using SMOTE with `cross_val_score` on a sklearn Pipeline produces data leakage because SMOTE runs on all folds before splitting. **Always use `imblearn.pipeline.Pipeline`** for any pipeline that includes a resampler.

3. **TensorFlow ↔ NumPy 2.x:** TensorFlow 2.21.0 supports NumPy 2.x (fixed around TF 2.16+). Confirmed compatible. If student pins older TF (2.15 or earlier) accidentally, will break with NumPy 2.x.

4. **Scapy ↔ Windows WLAN monitor mode:** Scapy can PARSE .pcap files containing 802.11 frames without any root/monitor privileges. LIVE capture in monitor mode on Windows requires Npcap + proper adapter support — OUT OF SCOPE (per PROJECT.md: sniffers are external, web consumes .pcap). Make sure the student understands Scapy is for READING .pcap only.

5. **Keras `.h5` ↔ Keras 3:** Keras 3 introduced the `.keras` format. Loading legacy `.h5` still works but emits deprecation warnings. Save NEW models as `.keras`.

6. **FastAPI ↔ Pydantic 1.x:** FastAPI 0.100+ requires Pydantic 2.x. Do not let `pip` resolve Pydantic 1.10 (happens if student pins some old tutorial-era constraint).

7. **Uvicorn `[standard]` on Windows:** `uvloop` is not Windows-compatible; `uvicorn[standard]` gracefully falls back to asyncio loop on Windows. No action needed, but be aware: no performance penalty for the academic demo.

8. **Streamlit ↔ matplotlib:** If student uses matplotlib, `st.pyplot(fig)` is fine but charts are static. Prefer Plotly for anything interactive the student wants to pan/zoom during sustentación.

---

## Sources

### Context7 (verified 2026-04-18)

- `/fastapi/fastapi` — FastAPI (850 snippets, versions: 0.115.13 → 0.128.0)
- `/websites/fastapi_tiangolo` — FastAPI reference docs (7782 snippets)
- `/scikit-learn/scikit-learn` — scikit-learn (versions: 1.7.1)
- `/websites/scikit-learn_stable` — sklearn stable docs (11,782 snippets)
- `/scikit-learn-contrib/imbalanced-learn` — imbalanced-learn (SMOTE)
- `/dmlc/xgboost` — XGBoost (1725 snippets)
- `/websites/xgboost_readthedocs_io_en` — XGBoost Python API
- `/streamlit/docs` — Streamlit (3675 snippets)
- `/pandas-dev/pandas` — Pandas source (5053 snippets)
- `/secdev/scapy` — Scapy (640 snippets, 802.11 support confirmed)
- `/kiminewt/pyshark` — PyShark (12 snippets — sparse docs, reflects stale project)
- `/websites/keras_io` — Keras 3 (7716 snippets, multi-backend confirmed)
- `/pytorch/pytorch` — PyTorch (4938 snippets)
- `/plotly/plotly.py` — Plotly (3539 snippets)
- `/shap/shap` — SHAP (2299 snippets)
- `/pydantic/pydantic` — Pydantic

### PyPI Live Metadata (fetched 2026-04-18)

- https://pypi.org/pypi/scikit-learn/json — 1.8.0, Python ≥3.11
- https://pypi.org/pypi/xgboost/json — 3.2.0, Python ≥3.10
- https://pypi.org/pypi/fastapi/json — 0.136.0, Pydantic ≥2.9
- https://pypi.org/pypi/streamlit/json — 1.56.0, Python ≥3.10
- https://pypi.org/pypi/imbalanced-learn/json — 0.14.1, sklearn ≥1.4.2 <2
- https://pypi.org/pypi/nfstream/json — 6.6.0, Python ≥3.9
- https://pypi.org/pypi/scapy/json — 2.7.0, released Dec 26 2025
- https://pypi.org/pypi/pyshark/json — 0.6 (stale, April 2023)
- https://pypi.org/pypi/keras/json — 3.14.0, backends: TF/JAX/PyTorch/OpenVINO
- https://pypi.org/pypi/tensorflow/json — 2.21.0, supports Python 3.10–3.13
- https://pypi.org/pypi/pandas/json — 3.0.2 (current, AVOID)
- https://pypi.org/pypi/pandas/2.2.3/json — 2.2.3 (RECOMMENDED, released Sep 20 2024)
- https://pypi.org/pypi/numpy/json — 2.4.4
- https://pypi.org/pypi/shap/json — 0.51.0
- https://pypi.org/pypi/joblib/json — 1.5.3
- https://pypi.org/pypi/uvicorn/json — 0.44.0
- https://pypi.org/pypi/plotly/json — 6.7.0
- https://pypi.org/pypi/pytest/json — 9.0.3 (AVOID, use 8.x)
- https://pypi.org/pypi/jupyterlab/json — 4.5.6
- https://pypi.org/pypi/sqlalchemy/json — 2.0.49

### Official Docs

- https://scikit-learn.org/stable/whats_new/v1.8.html — sklearn 1.8 release notes
- https://pandas.pydata.org/community/blog/pandas-3.0.html — pandas 3.0 breaking changes
- https://realpython.com/python-news-february-2026/ — pandas 3.0 ecosystem impact
- https://www.nfstream.org/ — NFStream official site, feature catalog

### Confidence per recommendation

- Version numbers: **HIGH** (verified live against PyPI 2026-04-18)
- Library choices (NFStream, Keras 3, imbalanced-learn): **HIGH** (cross-verified with Context7 + official docs + recent academic usage in search results)
- Pandas 3.0 avoidance: **HIGH** (verified with pandas release notes + Real Python ecosystem report, Feb 2026)
- Scapy for 802.11 deauth/evil-twin parsing: **HIGH** (Scapy is the de facto tool for 802.11 frame dissection; confirmed in official scapy docs)
- PyShark deprecation flag: **MEDIUM** (last release 2023, but project has not been formally archived — call it "stale" not "dead")
- SHAP as optional academic value-add: **HIGH** (explicitly referenced in the student's own paper)

---

*Stack research for: Academic ML-based Network Intrusion Detection System (IDS)*
*Researched: 2026-04-18*
