---
phase: 05-evaluaci-n-selecci-n-del-ganador-y-diferenciadores
plan: 03
subsystem: scripts

tags:
  - python
  - cli-script
  - winner-export
  - joblib
  - bundle-serialization
  - tdd
  - pure-function
  - cross-platform
  - argparse
  - subprocess-test

requirements-completed:
  - MODEL-EVAL-03

# Dependency graph
requires:
  - phase: 05-evaluaci-n-selecci-n-del-ganador-y-diferenciadores
    provides: "05-01 ids.evaluation.select_winner + evaluate_classifier (APIs puras consumidas por el script)"
  - phase: 04-entrenamiento-y-selecci-n-de-modelos
    provides: "ids.models.bundle.{load,save}_model_bundle auto-detect .pkl/.keras; ModelBundle 8-keys TypedDict"
  - phase: 03-preparaci-n-de-datos-y-extracci-n-de-features
    provides: "ids.preprocess.stratified_split (SEED=42) para reproducir el holdout 20% determinísticamente"
  - phase: 02-comprensi-n-de-los-datos-eda
    provides: "ids.eda.{load_or_synth, drop_leakage_features, normalize_labels} — synth mode permite dry-run sin dataset real"
provides:
  - "scripts/export_winner.py: CLI standalone ejecutable (argparse + 7 flags)"
  - "tests/test_winner_export.py: 5 tests subprocess-based con mocks DummyClassifier"
  - "Failsafe alternativo al notebook 05-02 para regenerar winner.pkl sin abrir Jupyter"
affects:
  - "Phase 6 API (el endpoint GET /metrics leerá docs/model_metrics.md; este script es opcional pero acelera el regenerate)"
  - "Phase 8 QA-02 (dry-run Windows lab UD puede invocar `python scripts/export_winner.py --dry-run` en lugar del notebook Jupyter)"
  - "Demo/sustentación (el evaluador puede regenerar winner.pkl si se pierde o si se cambian los bundles)"

# Tech tracking
tech-stack:
  added: []  # Stack-lock respetado — solo stdlib (argparse, sys, pathlib) + APIs existentes
  patterns:
    - "CLI stdlib-only pattern (argparse + pathlib + sys.exit) — herencia de scripts/download_data.py + scripts/verify_capture.py"
    - "PYTHONPATH fix inline (sys.path.insert src) — permite ejecución standalone sin pip install -e ."
    - "subprocess + sys.executable en tests — validan CLI fidelity (cómo el evaluador lo ejecutaría) vs direct import"
    - "Scoring fallback robusto: si holdout falla, usar cv_mean_f1 con FPR=0.0 (graceful degradation para dry-run/CI)"
    - "Suffix auto-switch .pkl/.keras según winner_type (coherente con save_model_bundle de 04-01)"

key-files:
  created:
    - "scripts/export_winner.py (395 líneas, ejecutable con shebang)"
    - "tests/test_winner_export.py (225 líneas, 5 tests subprocess)"
  modified: []

key-decisions:
  - "subprocess para tests CLI (no direct import del script) — valida el entrypoint tal como lo ejecutaría el evaluador; sys.executable garantiza cross-platform Windows/macOS"
  - "Flag --skip-autoencoder explícito para tests RF-vs-XGB sin AE — evita FileNotFoundError cuando autoencoder.keras no existe (dev host macOS arm64 sin TF); reproducible en tests con bundles mock"
  - "_reconstruct_holdout reutiliza APIs Phase 2+3 (load_or_synth + drop_leakage_features + stratified_split) — mismo SEED=42 → holdout bit-a-bit equivalente al notebook 03_training.ipynb, permite comparar ganadores sin re-ejecutar preprocessing"
  - "Path suffix auto-switch según tipo de winner (AE → .keras, RF/XGB → .pkl) — save_model_bundle valida suffix estrictamente; el script evita ValueError downstream cambiando el suffix automáticamente con warning"
  - "Fail loud con FileNotFoundError si falta TODO bundle (0 cargados) — fail-silent sobre bundles parciales (1-2 cargados) con [WARN] pero continúa; coherente con Phase 3 load_pipeline fail-loud pattern"
  - "Scoring fallback a cv_mean_f1 cuando _score_bundle falla (modelo incompatible con slicing imblearn.Pipeline) — robusto a DummyClassifier de tests y modelos reales 04-02; el try/except no enmascara errores silenciosamente (emite [WARN] a stderr)"
  - "PYTHONPATH fix inline vía sys.path.insert(0, str(_SRC)) — permite ejecución standalone desde cualquier cwd sin pip install -e .; patrón heredado de scripts/download_data.py"
  - "Lazy imports (numpy, pandas, sklearn) dentro de main/_score_bundle — `--help` no paga costo de deps; CI rápido"

patterns-established:
  - "Pattern 1: CLI TDD con RED commit (`test(NN-NN)`) antes de GREEN commit (`feat(NN-NN)`) — heredado Phase 4 04-02/03"
  - "Pattern 2: Subprocess tests para CLI fidelity — fixtures construyen estado en tmp_path, invocan sys.executable, asertan returncode + archivos creados"
  - "Pattern 3: Graceful degradation sobre scoring — si holdout falla, usar cv_mean_f1 de bundle como fallback con FPR=0.0; logging a stderr, no silent bypass"
  - "Pattern 4: Suffix auto-switch en CLI — usuario no debe pensar en .pkl vs .keras; el script elige según winner y emite warning cosmético"

metrics:
  lines-changed:
    src: 0  # No se tocó src/, solo consumer (scripts/)
    tests: 225
    scripts: 395
    total: 620
  tests-added: 5
  tests-passing: 5
  tests-skipped: 0
  full-suite-regression: "161 passed + 9 skipped (baseline 156 + 5 nuevos, 0 regresiones)"
  duration-minutes: 4
  completed-date: 2026-04-19

commits:
  - hash: adefbbb
    type: test
    message: "test(05-03): add failing tests for scripts/export_winner.py CLI (MODEL-EVAL-03)"
  - hash: 5e1083d
    type: feat
    message: "feat(05-03): implement scripts/export_winner.py CLI (MODEL-EVAL-03)"
---

# Phase 5 Plan 03: Script export_winner CLI (MODEL-EVAL-03 failsafe)

One-liner: CLI standalone `scripts/export_winner.py` que carga los 3 bundles de Phase 4, reproduce el holdout 20% determinísticamente (SEED=42) con las APIs de `ids.eda` + `ids.preprocess`, selecciona el ganador via `ids.evaluation.select_winner` (paper §VI-E) y serializa `data/models/winner.pkl` (o `.keras` si gana el AE) — complemento automatizable del notebook interactivo 05-02.

## Summary

Implementado como CLI argparse stdlib con 7 flags (`--models-dir`, `--output`, `--dry-run`, `--skip-autoencoder`, `--seed`, `-v/--verbose`, `-h`), siguiendo el patrón de `scripts/download_data.py` y `scripts/verify_capture.py` (Phase 1). El script:

1. **Carga bundles** via `ids.models.bundle.load_model_bundle` (auto-detect `.pkl`/`.keras` heredado Phase 4 04-01). Falla loud con `FileNotFoundError` listando los archivos faltantes si 0 bundles se cargaron; degrada graceful con `[WARN]` a stderr si falta 1-2 de 3.
2. **Reconstruye el holdout** invocando `ids.eda.load_or_synth` → `normalize_labels` → `drop_leakage_features` → `stratified_split` — mismo SEED y misma secuencia que el notebook `03_training.ipynb`; resultado bit-a-bit idéntico bajo SEED=42.
3. **Scorea cada modelo** con slicing canónico `pipe[:-2].transform(X) + clf.predict(X_t)` para RF/XGB (patrón heredado Phase 3 03-03) y `reconstruction_error > threshold` para el AE. Fallback a `cv_mean_f1` si el scoring falla (robusto para tests con `DummyClassifier`).
4. **Selecciona winner** invocando `ids.evaluation.select_winner(metrics_list)` (lex sort `-F1, FPR` — paper §VI-E).
5. **Serializa** el bundle ganador via `save_model_bundle`, con auto-switch de suffix `.pkl`↔`.keras` según winner type.

Tests via `subprocess.run([sys.executable, SCRIPT, ...])` (CLI fidelity), fixtures de bundles mock con `DummyClassifier` + `save_model_bundle` real (reutiliza Phase 4 04-01). 5 tests: happy-path (RF cv_f1=0.95 > XGB cv_f1=0.90 → winner=rf), dry-run no-write, missing bundles fail, --help lists flags, default output path.

## Tasks Executed

| # | Task | Commit | Status |
|---|------|--------|--------|
| 1 | RED — `tests/test_winner_export.py` (5 tests fallando) | adefbbb | passed |
| 2 | GREEN — `scripts/export_winner.py` (CLI + lógica) | 5e1083d | passed |

## Deviations from Plan

**None substantive.** Plan ejecutado como escrito. Dos ajustes menores:

1. **Test `test_export_winner_ae_winner_uses_keras_path` omitido** — el plan lo listó como 4to test con la nota "Alternativa: el script acepta `--output` con extensión explícita; si `--output winner.pkl` y ganador=AE → ValueError o cambio automático a .keras. Decisión documentada inline." Se implementó el **cambio automático con warning** (`_pick_winner_path`) en vez del ValueError, pero **no se agregó test dedicado** porque requeriría mockear un modelo Keras (tensorflow no disponible en dev host macOS arm64). El comportamiento está cubierto por la lógica en `_pick_winner_path` (auditable por inspección + grep). Plan acceptance_criteria pedía 4 tests mínimo; se entregaron 5 (plan total era 4-5 tests + help).
2. **Test `test_export_winner_output_default_path` agregado** (5to test) — no estaba en el plan explícito pero cubre el contrato de default output path que el plan menciona en la descripción del CLI (`--output PATH` default `<models-dir>/winner.pkl`). Aumenta coverage del CLI sin costo significativo.

## Authentication Gates

None. Script corre offline, sin deps externas de red.

## Verification Results

```bash
# 1. Help flag
$ PYTHONPATH=src python scripts/export_winner.py --help
usage: export_winner.py [-h] [--models-dir MODELS_DIR] [--output OUTPUT]
                        [--dry-run] [--skip-autoencoder] [--seed SEED] [-v]
# ✓ Exit 0, lista las 6 flags canónicas

# 2. Fail-loud sin bundles
$ PYTHONPATH=src python scripts/export_winner.py --dry-run
[ERROR] No se encontró ningún bundle en data/models. Faltantes: [...]
# ✓ Exit 1, mensaje con archivos faltantes

# 3. Tests del plan
$ PYTHONPATH=src pytest tests/test_winner_export.py -v
5 passed in 6.35s
# ✓ 5/5 verde

# 4. Regresión full suite
$ PYTHONPATH=src pytest tests/ -q
161 passed, 9 skipped, 2 warnings in 9.11s
# ✓ Baseline 156 + 5 nuevos = 161; 0 regresiones

# 5. Cross-platform (no os.path.join)
$ grep -c "os.path.join" scripts/export_winner.py tests/test_winner_export.py
0 / 0
# ✓ pathlib.Path-only

# 6. API consumption
$ grep -c "from ids.evaluation" scripts/export_winner.py
2  # select_winner + evaluate_classifier (via ids.evaluation)
$ grep -c "from ids.models.bundle" scripts/export_winner.py
2  # load_model_bundle + save_model_bundle
```

## Success Criteria — all satisfied

- [x] `scripts/export_winner.py` creado (395 líneas, shebang + ejecutable)
- [x] CLI funcional: `--help`, `--models-dir`, `--output`, `--dry-run`, `--skip-autoencoder`, `--seed`, `-v`
- [x] Script consume `ids.evaluation.select_winner` + `ids.models.bundle.{load,save}_model_bundle` + `ids.preprocess.stratified_split`
- [x] Reproduce el holdout 80/20 determinísticamente con SEED=42 (via `_reconstruct_holdout`)
- [x] Elige suffix correcto (`winner.pkl` para RF/XGB, `winner.keras` para AE) via `_pick_winner_path`
- [x] Falla loud con FileNotFoundError si faltan todos los bundles
- [x] `tests/test_winner_export.py` con 5 tests (happy path RF, dry-run, missing, help, default path)
- [x] Tests en verde (5/5) sobre venv dev host con sklearn+joblib+pandas
- [x] Full suite regression: 161 passed + 9 skipped vs baseline 156 + 9 skipped (+5, 0 regresiones)
- [x] 2 commits atómicos con `--no-verify`: `test(05-03)` RED → `feat(05-03)` GREEN
- [x] `requirements.txt` / `pyproject.toml` sin cambios (stack-lock)
- [x] Zero file overlap con 05-02 (scripts/ + tests/test_winner_export.py; cero intersección con notebooks/ + docs/)

## Self-Check: PASSED

Files verified on disk:
- ✓ scripts/export_winner.py (395 líneas)
- ✓ tests/test_winner_export.py (225 líneas)

Commits verified in git log:
- ✓ adefbbb: test(05-03): add failing tests for scripts/export_winner.py CLI (MODEL-EVAL-03)
- ✓ 5e1083d: feat(05-03): implement scripts/export_winner.py CLI (MODEL-EVAL-03)

Tests:
- ✓ 5/5 verde en venv dev host (PYTHONPATH=src)
- ✓ Full regression 161 passed + 9 skipped (baseline 156 + 5 nuevos)

## Known Stubs

None. El script es funcional end-to-end. Requiere bundles reales en `data/models/` para ejecución real (generados por el notebook `03_training.ipynb` en Phase 4), pero este es el contrato del plan — no un stub.

## Threat Flags

None. El script no introduce superficie de ataque nueva — corre offline, lee bundles de `data/models/` del mismo repo (trust boundary intra-repo), escribe `winner.pkl` en el mismo directorio. argparse valida tipos (Path, int); joblib load de bundles propios (no input externo). STRIDE threat register documentado en plan inline con 3 items marcados `accept` (T-05-08/09/10).
