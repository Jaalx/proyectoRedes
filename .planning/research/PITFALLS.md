# Pitfalls Research

**Domain:** Academic ML-based Network Intrusion Detection System (NIDS) for LAN/WLAN using CICIDS2017 + own .pcap captures, with FastAPI + Streamlit + SQLite + Random Forest / XGBoost / Autoencoder pipeline under CRISP-DM methodology
**Researched:** 2026-04-18
**Confidence:** HIGH (cross-referenced primary sources: Engelen et al. WTMC 2021, Lanvin et al. CRiSIS 2022, Sharafaldin et al., Engelen's fixed CICFlowMeter repo, imbalanced-learn common pitfalls, scikit-learn common pitfalls)

---

## Critical Pitfalls

### Pitfall 1: SMOTE applied before train/test split (data leakage → inflated metrics)

**What goes wrong:**
Calling `SMOTE().fit_resample(X, y)` on the full dataset and THEN doing `train_test_split` (or 5-fold CV). Synthetic minority samples in the training set are derived from test-set rows as neighbors, so the model effectively "sees" the test set during training. Reported F1/Recall/Precision look amazing (often 99%+), but real-world performance collapses.

**Why it happens:**
The CRISP-DM "Data Preparation" phase (Fase 3) is naturally written before "Modelado" (Fase 4), which invites applying SMOTE once to the prepared dataframe, then splitting. Most beginner Medium/Kaggle tutorials show this wrong pattern. The paper's Fase 3 text literally says "manejo del desbalance de clases mediante SMOTE" before Fase 4 introduces train/test separation — strong invitation to make this mistake.

**How to avoid:**
- Do the 80/20 train/test split FIRST (stratified on the label).
- Put `SMOTE` inside an `imblearn.pipeline.Pipeline` (NOT `sklearn.pipeline.Pipeline` — the latter calls `transform` on test data, which breaks).
- For the k=5 CV the paper mandates, use `StratifiedKFold` + pipeline so SMOTE runs inside each fold on training data only.
- NEVER apply SMOTE to the held-out 20% test set.
- Sanity check: if reported F1 on the rare classes (Infiltration, Heartbleed, Web Attack-SQLi) is > 0.95, that is a red flag — the literature consistently reports these classes as hard even with correct SMOTE.

**Warning signs:**
- Test set contains EXACTLY the same number of rows per class as the training set (smoking gun).
- F1 on Infiltration class is > 0.90 (real reported values are ~0.5-0.7 with correct pipeline).
- Accuracy > 99.9% across all classes including minority ones.

**Phase to address:**
CRISP-DM Fase 3 (Data Preparation) — the pipeline must be designed correctly here, not "fixed" in Fase 5 (Evaluation).

---

### Pitfall 2: MinMax scaler fitted on full dataset (secondary leakage)

**What goes wrong:**
Calling `MinMaxScaler().fit_transform(X_all)` before splitting leaks the min/max bounds from test samples into training. Less severe than SMOTE leakage but still artificially inflates metrics, and because the paper's Fase 3 mentions "normalización Min-Max" right next to SMOTE, both mistakes often ship together.

**Why it happens:**
Same reason as Pitfall 1 — the preparation phase is written linearly. Also, `fit_transform` is the default "one-liner" in tutorials.

**How to avoid:**
- Fit the scaler on `X_train` only: `scaler.fit_transform(X_train)` then `scaler.transform(X_test)`.
- Wrap in `Pipeline([('scaler', MinMaxScaler()), ('smote', SMOTE()), ('clf', RandomForestClassifier())])`.
- Export the full pipeline to .pkl (MODEL-05), not just the classifier — at inference time the same scaler must be applied to incoming .pcap-derived flows.

**Warning signs:**
Test set features have max values exactly = 1.0 (they shouldn't, because scaler was fit on train only, and test may have slightly larger values that exceed 1.0).

**Phase to address:**
CRISP-DM Fase 3 (Data Preparation) — design the `Pipeline` in the notebook from day one.

---

### Pitfall 3: Training on leaky features (Flow ID, Source/Destination IP, Source/Destination Port, Timestamp)

**What goes wrong:**
CICIDS2017 CSVs include `Flow ID`, `Source IP`, `Source Port`, `Destination IP`, `Destination Port`, `Timestamp`. These features are strongly correlated with labels because the attacks were generated from a known small set of attacker IPs/ports at specific times. A model trained with these features memorizes "traffic from 205.174.165.73 at 10am Wednesday is attack" — 99% accuracy on CICIDS2017, 0% generalization to the student's own lab captures or any real deployment.

**Why it happens:**
The CSV has them as columns, `df.drop` is not mentioned prominently in most beginner tutorials, and students often include them because "more features = better model."

**How to avoid:**
- Drop these 6 columns explicitly in the EDA notebook (MODEL-01): `Flow ID`, `Source IP`, `Source Port`, `Destination IP`, `Destination Port`, `Timestamp`.
- Also drop `Fwd Header Length.1` (duplicate of `Fwd Header Length` — known CICFlowMeter bug in the CICIDS2017 CSVs).
- Document the drop in the notebook with a markdown cell citing the leakage rationale.
- **Be cautious with `Destination Port`** — some papers keep it arguing it's a legitimate signal (e.g., port scans attack unusual ports). If kept, flag it explicitly in DOC-02 as a known-risk feature. Safer default: drop it and let the flow statistics speak.

**Warning signs:**
- Feature importance shows Destination Port, source IP octets or timestamp components at the top.
- Model fails catastrophically when tested on the student's own .pcap captures (because IPs differ).
- SHAP values concentrate on identifier-like features.

**Phase to address:**
CRISP-DM Fase 2/3 (Data Understanding → Preparation). Must be done in MODEL-01 notebook with a "removed features" section.

---

### Pitfall 4: Using the raw CICIDS2017 CSVs without addressing known dataset errors

**What goes wrong:**
The original CICIDS2017 CSVs published by UNB have documented errors: port scan attacks unlabeled, duplicate flows (~5% of packets), inconsistent timestamps, misimplemented DoS Hulk, flawed CICFlowMeter output (21 miscalculated features including subflow/bulk fields using integer instead of float division, duplicate `Fwd Header Length`, TCP termination after single FIN instead of mutual FIN exchange). Models trained on these CSVs learn artifacts of the bugs, not real network behavior. When the student's own CICFlowMeter (which could be a different version, or Engelen's fixed fork) processes their .pcap captures, the feature distributions differ, and predictions become noise.

**Why it happens:**
UNB's CICIDS2017 download page doesn't flag the issues. Students download MachineLearningCSV.zip, load it, assume it's correct.

**How to avoid:**
- In MODEL-01 (EDA), explicitly check for: duplicate rows (`df.duplicated().sum()`), negative values in features that shouldn't be negative (sign of CICFlowMeter bug), infinity values (`np.isinf` on `Flow Bytes/s` and `Flow Packets/s` — known NaN/Inf bug when flow duration = 0).
- Consider using the improved dataset **LYCOS-IDS2017** (Lanvin et al. 2022) or Engelen's corrected labels if reproducing results. Document in DOC-02 which version is used and why.
- At a minimum: drop infinity/NaN rows, drop duplicates, use `df.replace([np.inf, -np.inf], np.nan).dropna()`.
- If using your own .pcap extractor for DATA-02, use **Engelen's fixed CICFlowMeter fork** (github.com/GintsEngelen/CICFlowMeter), not the original. Document the version in requirements/DOC-02.

**Warning signs:**
- Loading a CICIDS2017 CSV file throws errors on `train_test_split` because of inf values.
- `Flow Bytes/s` contains `Infinity` as a string.
- Row count in the loaded dataframe exceeds 5.66M by a lot (duplicates not removed).

**Phase to address:**
CRISP-DM Fase 2 (Data Understanding) — the EDA notebook must explicitly surface these issues with a "Known Dataset Issues" markdown section.

---

### Pitfall 5: Claim of detecting deauth 802.11 / evil twin while training only on CICIDS2017

**What goes wrong:**
The paper's Objetivos Específicos mention "desautenticación IEEE 802.11, ARP spoofing, evil twin y movimientos laterales no autorizados entre VLANs." CICIDS2017 contains NONE of these attacks in a usable form:
- **Deauth 802.11** is a management frame attack at layer 2 on 802.11 frames — CICIDS2017 is 802.3/Ethernet flow-level; no management frames.
- **Evil twin** is a rogue AP attack — requires RSSI, beacon frame analysis, BSSID anomalies; CICFlowMeter flow features cannot capture this.
- **ARP spoofing** is L2 broadcast abuse — flow-level features are insufficient (you need per-packet ARP inspection).
- **VLAN lateral movement** — CICIDS2017 has infiltration but labeled as a single network, no VLAN context.

A model trained on CICIDS2017 and claimed to detect these is academically dishonest and examiners with networks background will catch it during sustentación.

**Why it happens:**
The paper was written before implementation; goals were aspirational. The literature review cites [3] (WPA3 downgrade, WLAN-specific) next to [2] (CICIDS2017 supervised), merging them conceptually.

**How to avoid:**
- **Scope honestly**: in DOC-02, explicitly state which attacks the trained model can detect (the CICIDS2017 label set: DoS, PortScan, BruteForce, Web Attack, Botnet, Infiltration, Heartbleed) and which are out of scope without additional data.
- For WLAN attacks, DATA-01 calls for own .pcap captures with deauth/evil twin. These need a **separate model** (or a separate branch) because the feature space is different (802.11 MAC layer features vs 802.3 flow features). Don't claim the CICIDS2017-trained model detects them.
- In the Streamlit dashboard (DASH-03), if a WLAN .pcap is uploaded, either (a) route it to a rules-based detector (e.g., count deauth frames per second with a pyshark filter) or (b) clearly label the output as "heuristic" rather than "ML-classified."
- **PAPER-GAP (flag for DOC-02):** The paper's Objetivos Específicos over-promise. Recommend adding a "Limitaciones" section to DOC-02 that explicitly scopes what the implementation delivers vs. what the paper's objectives mention. During sustentación, having this limitation documented proactively shows academic rigor and prevents questions that could lower the grade.

**Warning signs:**
- No 802.11-specific features (BSSID, frame type, RSSI) anywhere in the feature extraction pipeline.
- DATA-02 notebook uses CICFlowMeter (which only does 802.3 TCP/IP/UDP), yet the dashboard shows "Evil Twin Detected."
- No .pcap file in DATA-01 with actual 802.11 management frames (beacon, deauth, probe request).

**Phase to address:**
CRISP-DM Fase 1 (Business Understanding) MUST be re-scoped before Fase 4 (Modelado) to align claims with data reality. The roadmap should have a "scope honesty check" gate between data understanding and modeling.

---

### Pitfall 6: Autoencoder threshold chosen on test set (or on contaminated data)

**What goes wrong:**
Autoencoder training for anomaly detection has a tricky threshold step. Common mistakes:
1. Training on all CICIDS2017 data (benign + attack mixed) — defeats the purpose; the AE learns to reconstruct attacks too.
2. Computing reconstruction error on the test set to pick the threshold (95th/99th percentile OF THE TEST SET) — direct leakage; threshold tuned to the test.
3. Using F1/accuracy on the test set as the threshold selection criterion — indirect leakage via threshold overfitting.
4. Publishing just one threshold number without a ROC curve or tradeoff analysis.

**Why it happens:**
Autoencoder for anomaly detection is rarely taught with proper threshold methodology. Tutorials often skip the "validation set for threshold" step.

**How to avoid:**
- Train autoencoder on **benign flows only** (filter `df[df['Label'] == 'BENIGN']` before training).
- Split benign data into train (70%) / validation (15%) / test (15%).
- Train AE on train set.
- Compute reconstruction error on validation set; choose threshold as the 95th or 99th percentile of **validation errors** (pick based on tolerated FPR — 99th ≈ 1% FPR).
- Report performance on the test set (which contains BOTH benign held-out AND attack flows) with the threshold frozen.
- In evaluation (Fase 5), include an ROC curve and PR curve — don't just report one threshold.
- Document in DOC-02: threshold value, percentile used, validation FPR.

**Warning signs:**
- Threshold value is derived from `np.percentile(all_errors, 95)` where `all_errors` includes attack rows.
- AE metrics reported without specifying which threshold produced them.
- No separate benign-only training set.

**Phase to address:**
CRISP-DM Fase 4 (Modeling) — autoencoder training must follow the train/validation/test three-way split specifically for unsupervised methods, different from the supervised RF/XGB two-way split.

---

### Pitfall 7: Reporting only Accuracy / missing FPR / no confusion matrix per class

**What goes wrong:**
On CICIDS2017 with benign class ~80% of rows, a dumb model that predicts "BENIGN" for everything achieves ~80% accuracy. Reporting "my RF got 99.2% accuracy" without FPR, per-class Recall, or a confusion matrix is meaningless and examiners will dock points. The paper's Fase 5 explicitly requires FPR — not including it in the final artifacts is a gap between paper and code.

**Why it happens:**
`sklearn` `model.score()` returns accuracy by default. It's the one-liner. Classification reports are a few more lines, ROC/PR plots even more.

**How to avoid:**
- In MODEL-04 comparison, report a table with: Accuracy, macro-Precision, macro-Recall, macro-F1, FPR, per-class Recall for minority classes, training time.
- Include a confusion matrix plot (`sklearn.metrics.ConfusionMatrixDisplay`) per model.
- **Always report baseline**: what does a "predict the majority class" classifier get? What does random chance get? (For 15-class problem, random chance ≈ 6.7% accuracy; majority class ≈ 80%.) If your model is at 99%, show you're not just memorizing.
- Include ROC AUC for the binary benign/attack case; PR AUC for the imbalanced multi-class case (precision-recall is more informative than ROC when classes are imbalanced).
- In the dashboard metrics panel (DASH-02), show the FPR prominently — the paper's selection criterion is "mejor F1 con FPR bajo," so the dashboard must surface this.

**Warning signs:**
- DOC-02 or the notebook reports a single accuracy number.
- No per-class recall for Infiltration / Heartbleed / Web Attack SQL Injection.
- No confusion matrix.

**Phase to address:**
CRISP-DM Fase 5 (Evaluation) — the evaluation notebook template must enforce the metric table structure.

---

### Pitfall 8: Intra-dataset overfitting → zero generalization to student's own .pcap captures

**What goes wrong:**
Literature consistently shows that models trained on CICIDS2017 reach 99%+ on the CICIDS2017 test set but drop to near-random on cross-dataset evaluation. The student's DATA-01 (own captures) is effectively a different dataset: different network topology, different IP ranges, different benign traffic patterns, different tools (Cisco 2900 vs. CIC victim networks). Applying the CICIDS2017-trained model to own captures will likely yield bad results — and if that's not framed honestly, the sustentación will expose it.

**Why it happens:**
"99% accuracy on CICIDS2017 means 99% accuracy anywhere" is a tempting but false assumption. Papers rarely report cross-dataset performance.

**How to avoid:**
- Explicitly test the model on own .pcap captures in DATA-02 and report the cross-dataset performance drop honestly in DOC-02.
- Frame it as a feature, not a bug: "This cross-dataset evaluation reveals a limitation of CICIDS2017-trained models and motivates the inclusion of own captures in future work for domain-adapted fine-tuning" — academic evaluators love this kind of self-aware framing.
- If time permits, do a light fine-tuning or re-calibration on a small labeled subset of own captures (hold out the rest for test).
- **PAPER-GAP:** The paper's Resultados Esperados says "con métricas de rendimiento documentadas (F1-score, recall, precisión, FPR) sobre el dataset CICIDS2017 **y capturas propias**." If the student doesn't report metrics on own captures separately, the paper and the deliverable drift apart.

**Warning signs:**
- DOC-02 reports only CICIDS2017 metrics.
- Dashboard shows the same high accuracy regardless of which .pcap is uploaded.
- Own .pcap test rows produce confident but wrong labels (e.g., labeling all flows as "BENIGN" or all as "DoS Hulk").

**Phase to address:**
CRISP-DM Fase 5 (Evaluation) — evaluation must include an out-of-sample section on own captures.

---

### Pitfall 9: .pcap feature extraction inconsistent with CICIDS2017 feature space

**What goes wrong:**
The student's DATA-02 extracts features from own .pcap into something like CICFlowMeter output. If they use:
- The **original CICFlowMeter** (UNB's Java/Python version), they get the same 21 bugs that produced the CICIDS2017 CSVs — features match the training distribution but both are "wrong."
- **Engelen's fixed CICFlowMeter**, they get corrected features that don't match the training distribution — model will be confused.
- A different tool (e.g., `nfstream`, `tshark` scripting, `pyshark`), the feature names may match but values are computed differently (different flow termination logic, different port directionality) — silent distribution shift.

**Why it happens:**
CICFlowMeter source code evolved without version labels. Multiple forks exist. Each computes features slightly differently. Without explicit version pinning, reproducibility is impossible.

**How to avoid:**
- Pin ONE extractor tool with an explicit version (a git commit hash of the CICFlowMeter fork or an `nfstream` version in `requirements.txt`).
- Use the SAME tool for both (a) re-extracting CICIDS2017 features from the raw .pcap files (if you want consistent features) OR (b) keeping the original UNB CSVs and accepting the bugs, but using the ORIGINAL CICFlowMeter version for your own captures too.
- Validate: extract features from a known .pcap in CICIDS2017, compare with the UNB CSV for that time window. If the distributions don't align, you have a tool-version problem.
- In DATA-02, document which 80 features are produced, in which order, with which units.

**Warning signs:**
- `X_train.columns` and `extracted_features.columns` differ in name, order, or count.
- Inference on own .pcap throws `sklearn` feature-name-mismatch errors.
- `Fwd Header Length` feature exists in train but not in inference (or vice versa).

**Phase to address:**
CRISP-DM Fase 3 (Data Preparation) — the feature extractor version must be pinned in requirements.txt and DATA-02, and must match the training data's expected schema.

---

### Pitfall 10: Pickle model version mismatch between training and deployment

**What goes wrong:**
Student trains in the notebook with `scikit-learn==1.5.0`, exports `.pkl`. Evaluator runs `pip install -r requirements.txt` on the lab PC with `scikit-learn==1.3.2` (because `requirements.txt` wasn't pinned, or pinned incorrectly). Loading the pickle produces `InconsistentVersionWarning`, and in the worst case `AttributeError: module 'sklearn.ensemble._forest' has no attribute '_generate_sample_indices'` — demo breaks live.

**Why it happens:**
sklearn's pickle format is not stable across versions. Even patch bumps can break. Academic environments rarely pin versions strictly. `pip install scikit-learn` on lab Windows may grab the latest, which may be incompatible.

**How to avoid:**
- Pin EXACT versions in `requirements.txt`: `scikit-learn==1.5.0`, `xgboost==2.1.0`, `pandas==2.2.2`, `numpy==1.26.4`, `imbalanced-learn==0.12.3`, `streamlit==1.37.0`, `fastapi==0.112.0`, `uvicorn==0.30.5`, `joblib==1.4.2`.
- Include a `python==3.11.x` constraint at the top of README.
- Use `joblib.dump` (faster for large RF models) but document that joblib has the same version sensitivity.
- Optionally: save with `skops` (safer, version-documented alternative to pickle) for XGBoost/sklearn models, though XGBoost has its own `model.save_model(path)` which is more version-stable.
- For XGBoost specifically: prefer `model.save_model('model.json')` (JSON format, version-portable) over pickle.
- Test the pickle load on a clean virtualenv BEFORE sustentación.

**Warning signs:**
- README says "pip install scikit-learn" without version.
- Demo works on student's laptop but fails on lab PC.
- `InconsistentVersionWarning` at load time (can be ignored by Python but often masks real issues).

**Phase to address:**
CRISP-DM Fase 6 (Deployment) — but the constraint must be set at the START of Fase 4 (Modeling) to avoid retraining just before deployment.

---

## Moderate Pitfalls

### Pitfall 11: Training set too large to run on lab PC memory

**What goes wrong:**
CICIDS2017 has 5.66M rows × 80 features. Loading the full dataset + running SMOTE (which duplicates minority classes, potentially 10-50x for Infiltration) can exceed 8GB RAM easily. Lab Windows PC has 8GB and Streamlit + browser + FastAPI also running. Python kernel dies mid-training.

**Why it happens:**
SMOTE on ~80 features × ~2M benign + oversampled attacks produces a 2GB+ dataframe in float64. `RandomForestClassifier(n_estimators=100)` on that holds ~500MB-2GB of trees. Everything together OOMs.

**How to avoid:**
- Subsample benign class down to 200k-500k rows (stratified) before SMOTE.
- Use `float32` instead of `float64` for features (half the memory).
- Train on a beefier machine (student's laptop, Colab Pro) and only RUN inference on the lab PC.
- Use `SMOTE(sampling_strategy={minority_class: 5000})` to cap oversampling, rather than balance all classes 1:1.
- Consider `RandomUnderSampler` combined with `SMOTE` (SMOTETomek or SMOTEENN) to keep dataset small.

**Phase to address:**
CRISP-DM Fase 3 (Data Preparation) — decide sampling strategy early; document in the notebook.

---

### Pitfall 12: Streamlit port 8501 + FastAPI port 8000 firewall blocked on Windows lab PCs

**What goes wrong:**
Lab Windows PCs have Windows Defender Firewall enabled. First time `streamlit run app.py` starts, a popup asks "Allow Streamlit on your network?" If the student is not admin, they can't allow it. If they click "Cancel," subsequent runs silently fail to bind to external interfaces (localhost works but nothing else). Same for FastAPI/uvicorn on 8000.

**Why it happens:**
Windows firewall blocks inbound by default. Python executables aren't in the whitelist. Students run without admin in university lab.

**How to avoid:**
- Bind to `127.0.0.1` explicitly: `streamlit run app.py --server.address=127.0.0.1` and `uvicorn main:app --host 127.0.0.1 --port 8000`. Firewall doesn't block loopback.
- Document in README: "Run on localhost only. If browser shows 'connection refused,' check that port is not used by another app (`netstat -ano | findstr :8501`)."
- If demo requires another PC to hit the dashboard, coordinate with lab admin ahead of time to allow inbound on the ports.
- Make ports configurable via env variable in case of conflicts: `STREAMLIT_SERVER_PORT=8502 streamlit run app.py`.

**Phase to address:**
CRISP-DM Fase 6 (Deployment) + DOC-01 (README instructions).

---

### Pitfall 13: SQLite file locks / concurrent writes from FastAPI and Streamlit

**What goes wrong:**
FastAPI writes alerts to `events.db`. Streamlit reads from the same file. SQLite's default journal mode (DELETE) allows only one writer at a time. Under concurrent access, students see `sqlite3.OperationalError: database is locked`, especially during a demo when the evaluator clicks through the dashboard while the API is processing a freshly uploaded .pcap.

**Why it happens:**
SQLite is file-based, single-writer by default. Two processes (FastAPI + Streamlit) hitting it without coordination will conflict.

**How to avoid:**
- Enable WAL mode on startup: `conn.execute('PRAGMA journal_mode=WAL;')`. WAL allows concurrent reads while writes are happening.
- Use a connection pool or `sqlite3.connect(db, timeout=30)` to retry on lock.
- If using SQLAlchemy: `create_engine('sqlite:///events.db', connect_args={'timeout': 30, 'check_same_thread': False})`.
- Keep transactions short (`INSERT` + `COMMIT` immediately, don't hold transactions open).
- Avoid Streamlit caching (`@st.cache_data`) of the DB query if writes are frequent — cache invalidation becomes a separate headache.

**Phase to address:**
CRISP-DM Fase 6 (Deployment) — API-03 and DASH-03 must be designed together with this in mind.

---

### Pitfall 14: Class names / label encoding inconsistency between training and inference

**What goes wrong:**
`LabelEncoder().fit_transform(y_train)` produces {0, 1, 2, ...} in alphabetical order: {BENIGN=0, Bot=1, DDoS=2, DoS GoldenEye=3, ...}. If the student doesn't persist the `LabelEncoder` along with the model, at inference time they either:
- Re-fit a LabelEncoder on a different label space (fewer classes in own capture), producing wrong mappings.
- Hardcode integer → string mappings in Python and forget one, silently mislabeling outputs.

**Why it happens:**
LabelEncoder is stateless-looking; people forget it has learned mappings. The `.pkl` export includes the classifier but not the encoder unless bundled.

**How to avoid:**
- Save everything as one pipeline or one dict: `joblib.dump({'pipeline': pipe, 'label_encoder': le, 'feature_names': list(X.columns), 'sklearn_version': sklearn.__version__}, 'model.pkl')`.
- In inference code, use `le.inverse_transform(predictions)` to get string labels.
- Cross-check: at inference, assert that `set(model.classes_) == set(expected_classes)`.

**Phase to address:**
CRISP-DM Fase 4 (Modeling) / Fase 6 (Deployment) — design the export bundle in MODEL-05.

---

### Pitfall 15: Risk-level classifier (bajo/medio/alto/crítico) is ad-hoc and undocumented

**What goes wrong:**
The paper requires a 4-level risk classifier. If the student implements this as `if confidence > 0.9: 'crítico' else if > 0.7: 'alto' ...` without justification, the examiner will ask "why 0.9?" and there's no defensible answer. Also, "critical" for a BENIGN prediction with 0.95 confidence would be nonsensical — the logic must combine attack type AND confidence.

**Why it happens:**
Risk classification isn't explicitly in the ML training; it's a business-rule layer the paper requires but doesn't define.

**How to avoid:**
- Document the risk matrix in DOC-02 explicitly: e.g., (attack_type × confidence) → risk_level. For example:
  - BENIGN → sin riesgo
  - PortScan + confidence > 0.8 → bajo
  - DoS / DDoS + confidence > 0.8 → alto
  - Infiltration / Bot / Heartbleed + confidence > 0.8 → crítico
  - Any attack with confidence 0.5-0.8 → medio
- Cite a source or make a reasoned argument for the mapping (e.g., CVE severity, impact analysis).
- Implement as a pure function `classify_risk(attack_type, confidence) -> risk_level` — easy to test, easy to defend.

**Phase to address:**
CRISP-DM Fase 1 (Business Understanding) — the risk matrix is a business rule, not an ML artifact. Define early, implement in Fase 6.

---

### Pitfall 16: No interpretability (SHAP) despite paper mentioning it

**What goes wrong:**
Paper's literature review cites SHAP (ref [4]) as differentiator, and PROJECT.md says "Interpretabilidad: El paper referencia SHAP como valor añadido; considerar si se incluye." If the sustentación panel expects SHAP plots (given the paper name-drops it) and the student doesn't deliver, that's a paper-vs-code gap.

**Why it happens:**
SHAP feels like "nice to have" until the evaluator asks about it. Adding SHAP to tree models (RF, XGBoost) is one afternoon of work with the `shap` library.

**How to avoid:**
- In the evaluation notebook (MODEL-04 or a dedicated notebook), include:
  - `shap.TreeExplainer(model).shap_values(X_test[:1000])`
  - A `shap.summary_plot` showing global feature importance.
  - A `shap.force_plot` (or waterfall plot) on one sample per attack class, showing why the model classified it that way.
- This takes ~30 min once you have a trained model.
- For the autoencoder, SHAP is harder; use simpler interpretability (feature × reconstruction error correlation).

**Phase to address:**
CRISP-DM Fase 5 (Evaluation) — as a subsection of the model evaluation notebook.

---

## Minor Pitfalls

### Pitfall 17: "BENIGN" vs "Benign" vs "benign" — label string inconsistency

CICIDS2017 CSVs use different capitalizations across files; `Label` column sometimes has leading/trailing whitespace. Normalize with `df['Label'] = df['Label'].str.strip().str.upper()` in EDA.

**Phase:** Fase 2 (Data Understanding).

---

### Pitfall 18: Streamlit file upload size limit default = 200MB

Large .pcap files (even 1GB is common) will silently fail to upload. Set `[server] maxUploadSize = 1024` in `.streamlit/config.toml`. Document in README.

**Phase:** Fase 6 (Deployment).

---

### Pitfall 19: pandas DtypeWarning on mixed dtypes in CICIDS2017 CSVs

`low_memory=False` needed when reading — otherwise columns get inferred as object dtype and math operations fail silently. Explicit dtype specification is better.

**Phase:** Fase 2.

---

### Pitfall 20: Demo failure from no cached .pkl / retraining during sustentación

Student demos on the lab PC, the notebook triggers full retraining (because `model.pkl` wasn't copied). 5.6M rows × RF × 5-fold CV = 30+ minutes. Evaluator loses interest.

**How to avoid:** Commit or carry the trained `model.pkl` (and `label_encoder.pkl`). README should have a "fast path" section: "Skip training, go directly to demo: `streamlit run app.py` (uses cached `model.pkl`)."

**Phase:** Fase 6.

---

## Paper ↔ Code Gaps (PAPER-GAP Flags)

These are claims in the paper that the planned code scope does NOT deliver. Surface in DOC-02 as "Limitaciones" and/or renegotiate scope with the advisor BEFORE sustentación.

| Paper Claim | Code Reality | Recommendation |
|-------------|--------------|----------------|
| "ataques como desautenticación IEEE 802.11, ARP spoofing, evil twin y movimientos laterales no autorizados entre VLANs" (Objetivos Específicos) | CICIDS2017 contains NONE of these. Own .pcap captures (DATA-01) are only for WLAN but there's no separate WLAN model trained. | Scope honestly in DOC-02. Either train a separate rules-based or lightweight model on own captures, or explicitly state these are out of scope for this deliverable. |
| "redes neuronales LSTM" (Objetivos Específicos mentions evaluating LSTM) | Out of Scope in PROJECT.md — only RF, XGBoost, AE. | Reconcile: paper says "evaluando algoritmos como RF, XGBoost, autoencoders Y LSTM"; code drops LSTM. Note in DOC-02 that LSTM evaluation was descoped for time. |
| "94.3% precisión" (cites [4] Ferreira et al. as RF benchmark) | Reported value is on a different dataset/setup; student's own RF on CICIDS2017 with correct pipeline will probably get 95-99% on common classes but lower on rare classes. | In DOC-02 evaluation section, compare own results to reference [4] honestly (they may be higher or lower; explain context). |
| "notificaciones automáticas dirigidas a los administradores de red" (Objetivos Específicos) | Out of Scope in PROJECT.md — no email/Slack. | Notifications are shown only in dashboard. DOC-02 should state "notificaciones = dashboard alerts; notificaciones push (email/SMS) son trabajo futuro." |
| "métricas documentadas y reproducibles ... sobre el dataset CICIDS2017 y capturas propias" (Resultados Esperados) | Evaluation on own captures is not an explicit deliverable in MODEL-04. | Add a DATA-02 step that evaluates the trained model on labeled own captures and reports metrics separately. If captures aren't labeled, report qualitative observations only. |
| "RSSI y tasa de tramas de gestión" (Fase 3 feature extraction) | CICFlowMeter doesn't extract these. The student's DATA-02 would need pyshark/scapy to extract them from own .pcap. | If WLAN is kept in scope, DATA-02 must have a pyshark script for these features. If dropped, note explicitly in DOC-02. |
| "validación del sistema en un entorno de red en producción" (Conclusiones) | Explicitly future work — already correctly framed in paper. | No action needed. |

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Skip SHAP / interpretability | Saves ~1 day | Weak sustentación; examiner asks "how does the model decide?" and no answer | Never — paper name-drops it |
| Use original CICFlowMeter without fix | Matches CICIDS2017 CSV | Student's own captures get buggy features too; silent distribution shift | Acceptable IF documented AND the same version is pinned in DATA-02 |
| Drop SMOTE entirely and use `class_weight='balanced'` | No leakage risk; simpler | May miss Infiltration class; `class_weight` doesn't help as much as SMOTE for extreme imbalance | Acceptable — simpler is better; just justify in DOC-02 |
| Hardcode the label→risk-level map in code | 10 lines of Python | Evaluator asks "why those thresholds?" and no reference | Acceptable IF documented with rationale in DOC-02 |
| Ship only binary benign/attack, not 15-class | Easier, higher F1 | Paper mentions attack types per alert (dashboard filter by attack type); binary model can't provide that | Never — DASH-03 requires per-attack-type filtering |
| Pickle without version pinning | Fast | Demo breaks on lab PC | Never |
| Train on full CICIDS2017 without subsampling | Best theoretical metrics | 8GB lab PC OOMs during SMOTE | Never for lab PC; subsample |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| FastAPI ↔ trained .pkl | Load model at every request (`joblib.load` inside endpoint) — slow | Load once at app startup via `@app.on_event('startup')` or using a module-level variable / dependency. |
| Streamlit ↔ FastAPI | Tight coupling (Streamlit directly runs classifier) | Streamlit calls FastAPI via `requests.post`; separation enables reuse of the API for CLI or other clients. Or: make API optional and have Streamlit do both UI + inference directly for simplicity (acceptable given project scale). |
| CICFlowMeter ↔ pipeline input | Extracted features in wrong column order | Save `feature_names` alongside model; at inference, reorder incoming dataframe: `X_new = X_new[feature_names]` |
| pyshark / tshark ↔ Windows | `tshark.exe` not in PATH on lab PC | Provide PATH setup instructions in README; or bundle `scapy` (pure Python, no external dep) for simple flow extraction |
| SQLite ↔ Streamlit caching | Stale data shown; new alerts not refreshing | Use `@st.cache_data(ttl=5)` or manual `st.rerun()` button; enable WAL journal mode |
| .pcap parse ↔ large files | Loading 1GB pcap in memory OOMs | Stream with `pyshark.FileCapture(...).sniff_continuously()` or `scapy.PcapReader`; chunk into flows |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Re-training RF on every Streamlit reload | Slow startup, confused UX | Cache model load with `@st.cache_resource` | Every session |
| Computing SHAP on 100k rows in dashboard | Dashboard freezes | SHAP on sample of 100-500 rows only; pre-compute global summary | > 1000 rows |
| Reading full CSV on each API request | Memory spike, slow API | Stream with `pd.read_csv(..., chunksize=10000)` | pcap/CSV > 100MB |
| DataFrame `.apply(lambda)` for inference over many rows | Orders of magnitude slower than vectorized | Use vectorized sklearn `predict(X)` on the full dataframe | > 10k rows |
| SQLite INSERT per row | Slow on batch of many alerts | Use `executemany` or bulk insert in one transaction | > 1000 alerts |

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Uploading arbitrary .pcap → pyshark → potentially crafted malicious pcap exploiting parser bugs | Remote code execution in rare cases | Run the parser in a subprocess with a timeout; validate file extension + magic bytes (`0xA1B2C3D4` for pcap) before processing |
| Returning raw file paths in API responses | Path disclosure, potential path traversal | Store files with UUID names in a dedicated directory; never expose server paths |
| Unbounded file upload size | DoS by filling disk / memory | Limit upload size in FastAPI (`Content-Length` check) and Streamlit (`maxUploadSize`) |
| FastAPI running on 0.0.0.0 in lab environment | Exposes API to lab network, other students can hit it | Bind to 127.0.0.1 explicitly |
| Storing user-provided IP addresses / flow data in SQLite without sanitization | N/A for academic; demo-only | Low priority given scope; still use parameterized queries (`?` placeholders), not string concatenation |

---

## "Looks Done But Isn't" Checklist

- [ ] **Model export (MODEL-05):** Often missing the LabelEncoder, feature names, and sklearn version — verify `joblib.load` returns a dict with all of them, and that inference works in a clean venv.
- [ ] **SMOTE in pipeline:** Often used outside the CV loop — verify with a sanity check: train/test split before any resampling; SMOTE is called via `imblearn.Pipeline` inside `cross_val_score`.
- [ ] **Metrics table (DOC-02):** Often just accuracy — verify FPR, per-class Recall, and confusion matrix are included.
- [ ] **Risk classifier (DASH):** Often ad-hoc if/elif chain — verify there's a documented risk matrix in DOC-02 and a unit-testable function.
- [ ] **Own .pcap evaluation (DATA-02):** Often skipped or only qualitative — verify metrics are reported specifically on own captures, separate from CICIDS2017.
- [ ] **Paper-vs-code gap doc:** Often implicit — verify DOC-02 has an explicit "Limitaciones" section with the PAPER-GAP flags above.
- [ ] **README reproducibility:** Often "pip install streamlit" without versions — verify `requirements.txt` has pinned versions and README has tested on Windows 10/11.
- [ ] **requirements.txt:** Often missing `imbalanced-learn`, `xgboost`, `joblib`, `pyshark` or `scapy` — verify clean venv install works end-to-end.
- [ ] **SQLite schema:** Often not documented — verify DDL script or Alembic migration exists, not just "sqlite creates tables implicitly."
- [ ] **Feature leakage drops (Pitfall 3):** Often forgotten in DATA-02 for own captures — verify `drop` list is applied consistently to training AND inference.
- [ ] **Autoencoder threshold:** Often picked on test — verify the threshold was chosen on a validation split of benign data only.
- [ ] **Demo fast path:** README often lacks a "skip training" path — verify demo works from `model.pkl` alone, without re-training.

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| SMOTE leakage found late | MEDIUM (1-2 days) | Rewrite notebook using `imblearn.Pipeline` inside CV; re-train; re-report metrics; expect F1 drop of 2-5% on minority classes. |
| Leaky features not dropped | LOW (2-4 hours) | Drop in EDA; re-train; re-report metrics; expect accuracy drop of 5-15% — frame as "corrected evaluation" in DOC-02. |
| Pickle version mismatch on demo day | HIGH in the moment | Mitigate by bringing laptop as fallback; recover by re-installing the exact versioned environment. |
| Autoencoder threshold badly chosen | LOW (1 hour) | Re-compute on validation split; justify change in DOC-02. |
| Own .pcap captures don't match CICIDS2017 feature schema | MEDIUM (1 day) | Re-extract with pinned CICFlowMeter version; or write a feature alignment/padding step; or re-train on aligned features. |
| Dataset too big for lab PC | LOW (2 hours) | Subsample benign to 500k, retrain; or cap SMOTE oversampling. |
| Examiner asks about WLAN attacks | HIGH if unprepared | Pre-write a 1-slide "known limitations" for the sustentación; frame own .pcap captures as "future data for domain-adapted fine-tuning." |

---

## Pitfall-to-Phase Mapping (CRISP-DM)

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| 1. SMOTE before split | Fase 3 (Preparación) | Code review: SMOTE is inside `imblearn.Pipeline`; train_test_split happens before any resampling. |
| 2. MinMax fit on full data | Fase 3 (Preparación) | Code review: scaler is inside pipeline, not called directly on full df. |
| 3. Leaky features (Flow ID, IPs, ports, timestamp) | Fase 2 → 3 (Comprensión → Preparación) | MODEL-01 notebook has explicit "dropped features" section with rationale. |
| 4. Unaddressed CICIDS2017 errors | Fase 2 (Comprensión de los datos) | MODEL-01 has "Known Dataset Issues" section; duplicates + Inf dropped. |
| 5. Claim of WLAN attacks without WLAN training data | Fase 1 (Comprensión del Negocio) | DOC-02 has "Limitaciones" section aligned with PROJECT.md's Out of Scope. |
| 6. Autoencoder threshold leakage | Fase 4 (Modelado) | Autoencoder notebook has explicit benign train / validation / test split. |
| 7. Missing FPR / bad metrics | Fase 5 (Evaluación) | DOC-02 has full metrics table with FPR, per-class Recall, confusion matrix. |
| 8. Cross-dataset generalization drop | Fase 5 (Evaluación) | DOC-02 reports own-capture metrics separately from CICIDS2017. |
| 9. .pcap feature extraction mismatch | Fase 3 (Preparación) | DATA-02 pins extractor version; feature schema validated against training schema. |
| 10. Pickle version mismatch | Fase 6 (Despliegue) | requirements.txt has pinned versions; tested in clean venv. |
| 11. OOM on lab PC | Fase 3 (Preparación) | Memory profile done; subsampling documented. |
| 12. Firewall / port conflicts | Fase 6 (Despliegue) | README has "localhost only" instructions; ports configurable. |
| 13. SQLite locks | Fase 6 (Despliegue) | WAL mode enabled at DB init; timeout set. |
| 14. LabelEncoder inconsistency | Fase 4 → 6 (Modelado → Despliegue) | Export bundle includes encoder; inference uses `inverse_transform`. |
| 15. Ad-hoc risk classifier | Fase 1 (Comprensión del Negocio) | Risk matrix documented in DOC-02; pure function in code. |
| 16. No SHAP / interpretability | Fase 5 (Evaluación) | Evaluation notebook has SHAP summary + per-class force plots. |
| 17. Label string inconsistency | Fase 2 | EDA normalizes labels. |
| 18. Streamlit upload size | Fase 6 | `.streamlit/config.toml` set. |
| 19. pandas dtype warning | Fase 2 | Explicit dtypes in `read_csv`. |
| 20. No cached model for demo | Fase 6 | README has fast-path; `model.pkl` committed. |

---

## Sources

Primary (HIGH confidence — peer-reviewed and official):

- [Engelen et al., "Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study," WTMC 2021 (IEEE)](https://ieeexplore.ieee.org/document/9474286/) — canonical reference for CICIDS2017 labeling, packet misorder, duplicate flows, CICFlowMeter TCP bugs.
- [Engelen's fixed CICFlowMeter fork (GitHub)](https://github.com/GintsEngelen/CICFlowMeter) — fixes 21 miscalculated features; should be pinned in DATA-02.
- [Lanvin et al., "Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes," CRiSIS 2022](https://dl.acm.org/doi/10.1007/978-3-031-31108-6_2) — LYCOS-IDS2017 corrected labels and impact on reported metrics.
- [Engelen et al. extended documentation](https://intrusion-detection.distrinet-research.be/WTMC2021/extended_doc.html) — per-attack breakdown of misimplementations.
- [From CIC-IDS2017 to LYCOS-IDS2017: A corrected dataset (ACM)](https://dl.acm.org/doi/fullHtml/10.1145/3486622.3493973) — companion paper.
- [scikit-learn Common Pitfalls and Recommended Practices (official docs)](https://scikit-learn.org/stable/common_pitfalls.html) — leakage in preprocessing.
- [imbalanced-learn Common Pitfalls (official docs)](https://imbalanced-learn.org/stable/common_pitfalls.html) — SMOTE inside CV.
- [scikit-learn Model Persistence (official docs)](https://scikit-learn.org/1.3/model_persistence.html) — pickle version compatibility.
- [On the Cross-Dataset Generalization of ML for Network Intrusion Detection (arXiv 2402.10974)](https://arxiv.org/html/2402.10974v1) — 99% → near-random drop in cross-dataset settings.
- [Investigating Generalized Performance of Data-Constrained Supervised ML Models on Novel, Related Samples in Intrusion Detection (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9960990/) — Infiltration has 36 samples; intra-dataset generalization ≠ inter-dataset generalization.
- [Robust Anomaly Detection in Network Traffic: Evaluating ML Models on CICIDS2017 (arXiv 2506.19877)](https://arxiv.org/html/2506.19877) — documents supervised model failure modes on low-volume attacks (Web Attack SQLi, Infiltration).
- [CICIDS2017 dataset (UNB official)](https://www.unb.ca/cic/datasets/ids-2017.html) — original dataset source.
- [ENGELEN+LANVIN CICFlowMeter analysis (SciTePress 2022)](https://www.scitepress.org/Papers/2022/107740/107740.pdf) — comprehensive CICFlowMeter analysis.

Secondary (MEDIUM confidence — community articles verified against primary sources):

- ["The right way of using SMOTE with Cross-validation" (Towards Data Science)](https://towardsdatascience.com/the-right-way-of-using-smote-with-cross-validation-92a8d09d00c7/) — SMOTE inside fold.
- ["Data Leakage in Preprocessing, Explained" (Towards Data Science)](https://towardsdatascience.com/data-leakage-in-preprocessing-explained-a-visual-guide-with-code-examples-33cbf07507b7/) — MinMax fit leakage.
- [Impact of Sampling Techniques and Data Leakage on XGBoost in Credit Card Fraud (arXiv 2412.07437)](https://arxiv.org/html/2412.07437v1) — quantifies the metric inflation from leakage.
- [Streamlit firewall / port config community threads](https://discuss.streamlit.io/t/fastapi-and-streamlit-deploy-port-error/40980) — Windows deployment issues.
- [imblearn Pipeline documentation](https://imbalanced-learn.org/stable/references/generated/imblearn.pipeline.Pipeline.html) — correct pipeline construction.

Domain context:

- Paper file: `/Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/20202020028_EntregaNo3 (1).pdf`.
- Project spec: `/Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/.planning/PROJECT.md`.

---
*Pitfalls research for: Academic ML-based Network Intrusion Detection System on CICIDS2017 + own .pcap captures*
*Researched: 2026-04-18*
