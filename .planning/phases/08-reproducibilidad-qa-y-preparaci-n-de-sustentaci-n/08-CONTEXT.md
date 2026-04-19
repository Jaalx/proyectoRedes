# Phase 8: Reproducibilidad, QA y Preparación de Sustentación - Context

**Gathered:** 2026-04-19
**Status:** Ready for planning
**Mode:** Auto-generated (autonomous chain — última fase)

<domain>
## Phase Boundary

Blindar el entregable académico contra modos de falla típicos de sustentaciones:
- pickle version mismatch en PC limpio del lab
- modelo no cacheado (re-entrenamiento de 30 min en vivo)
- firewall Windows bloqueando puertos
- `.pcap` fixture perdido
- dashboard sin `winner.pkl`

Entregables:
1. **Test suite de los 4 pilares** (pytest):
   - Determinismo de extracción de features (mismo .pcap → mismo DataFrame)
   - Cobertura de ramas del risk scorer (ya existe en Phase 1, re-validar)
   - Smoke de los 4 endpoints (ya existe en Phase 6, validar)
   - Carga del ganador (joblib.load de `data/models/winner.pkl` sin errores)
2. **Dry-run script** `scripts/qa_dryrun.py` que simula el flujo completo sobre un PC limpio (fixture mode sin dataset real)
3. **README final verificado** — actualizar Phase 1 README con referencias a todas las fases
4. **Video de sustentación** — checklist + script (no grabación real, es plan del estudiante)
5. **Documentación de sustentación** `docs/sustentacion.md` con plan de demo de 20 min

**No entrega:** nuevas features (scope cerrado), dataset download (operator gate), physical captures (operator gate).
</domain>

<decisions>
## Implementation Decisions — Claude's Discretion

### Test suite consolidada `tests/test_qa_pillars.py`

```python
# Pilar 1: Determinismo
def test_feature_extraction_deterministic():
    # Dado mismo .pcap fixture, extract_flows_from_pcap retorna DataFrame idéntico byte-a-byte
    ...

# Pilar 2: Risk scorer ramas
def test_risk_scorer_all_branches_covered():
    # Re-delega a tests/test_risk.py; confirma que coverage == 100% en src/ids/risk/
    ...

# Pilar 3: 4 endpoints smoke
@skip_if_no_fastapi
def test_api_smoke_4_endpoints():
    client = TestClient(app)
    assert client.get("/metrics").status_code == 200
    assert client.post("/classify", json=[...]).status_code == 200
    assert client.get("/events").status_code == 200
    # /upload con .pcap fixture
    with open("tests/fixtures/sample.pcap", "rb") as f:
        r = client.post("/upload", files={"file": ("sample.pcap", f)})
    assert r.status_code in (200, 503)  # 503 si modelo no cargado

# Pilar 4: Carga del ganador
def test_winner_loads_via_joblib():
    if not Path("data/models/winner.pkl").exists():
        pytest.skip("winner.pkl pendiente de producción en lab UD")
    bundle = load_model_bundle("data/models/winner.pkl")
    assert "sklearn_version" in bundle
```

### Dry-run script `scripts/qa_dryrun.py`

```python
#!/usr/bin/env python
"""QA Dry-run — simula el flujo completo sobre un PC limpio.
Uso: python scripts/qa_dryrun.py [--full | --fixture-only]
"""
import subprocess, sys, time
from pathlib import Path

CHECKS = [
    ("Python 3.11+", lambda: sys.version_info >= (3, 11)),
    ("Venv activo", lambda: sys.prefix != sys.base_prefix),
    ("ids instalado", lambda: __import__("ids")),
    ("pytest pasa", lambda: subprocess.call(["pytest", "tests/", "-q"]) == 0),
    ("FastAPI importable", lambda: __import__("src.ids.api.main")),
    ("Dashboard importable", lambda: __import__("dashboard.app")),
    ("winner.pkl presente", lambda: Path("data/models/winner.pkl").exists()),
    # ... más checks
]

def main():
    for name, check in CHECKS:
        try:
            result = check()
            print(f"✓ {name}")
        except Exception as e:
            print(f"✗ {name}: {e}")
            sys.exit(1)
    print("\nDry-run PASSED — sistema listo para sustentación.")
```

### Documentación sustentación `docs/sustentacion.md`

- 20-minute demo script en español
- Orden: install check (1 min) → dashboard tour (5 min) → upload .pcap → alerta clasificada (5 min) → SHAP + segment breakdown (5 min) → limitaciones + Q&A (4 min)
- Checklist pre-demo: dataset descargado, captures presentes, winner.pkl committed, firewall OK, network OK, video backup grabado

### Video backup (meta-plan)

- `docs/video_script.md` — guion con timestamps exactos
- Checklist: qué grabar, cómo (OBS Studio), dónde guardar
- NO se graba en este plan; es TODO del estudiante

### Cross-platform

- Dry-run script funciona Windows + Mac (subprocess + pathlib)
- Tests ya cross-plat de fases previas
- No nuevas deps

### Commit winner.pkl?

Decidido NO committear (el bundle será producido por el estudiante en el lab). El script `export_winner.py` de Phase 5 lo genera. Documentar en README que debe ejecutarse antes de la demo.

</decisions>

<canonical_refs>
- REQUIREMENTS.md (QA-01..04, DOC-04)
- Todas las fases previas (SUMMARYs consolidan)
- run.py (entry points)
- scripts/ (download_data, export_winner, verify_capture)
</canonical_refs>

<specifics>
- Los 4 pilares ya tienen cobertura en tests de fases previas; consolidar en un solo archivo para audit fácil
- Dry-run imprime un reporte final "sistema listo para sustentación" con summary de checks
- Documentación de sustentación es el último gate antes del demo day
</specifics>

<deferred>
- Grabación del video de backup → responsabilidad del estudiante
- Ensayo de la demo → responsabilidad del estudiante
- Publicar en arXiv / submit to conference → fuera de scope académico de entregable
</deferred>

---

*Phase: 08-reproducibilidad-qa-y-preparaci-n-de-sustentaci-n*
