# Matriz de clasificación de riesgo

**Documento normativo** — versionado junto con `src/ids/risk/scorer.py` y `tests/test_risk.py`. Cualquier cambio a la política DEBE tocar los tres archivos en el mismo commit (D-11 de `01-CONTEXT.md`, PITFALLS §15).

**Referencia:** paper IEEE del autor (Javier Álvarez, 20202020028) — Sección VI-F "Clasificación de riesgo". Esta tabla operacionaliza el criterio del paper: el tipo de ataque define la severidad base, la confianza del modelo modula ±1 nivel.

---

## 1. Contrato de la función

```python
from typing import Literal, Optional

RiskLevel = Literal["bajo", "medio", "alto", "crítico"]

def score(label: str, confidence: float, attack_type: str) -> Optional[RiskLevel]: ...
```

- `label`: `"benign"` o `"anomaly"`. Cualquier otro valor se trata como `"anomaly"`.
- `confidence`: probabilidad del modelo en `[0.0, 1.0]`.
- `attack_type`: categoría del ataque (string). Ver §3 para el catálogo.
- Retorno: un nivel de riesgo o `None` si el flujo es benigno (§6).

---

## 2. Reglas de alto nivel (D-07..D-11)

1. Si `label == "benign"` → **retornar `None`** (§6). El flujo no genera alerta.
2. Si `label` es una anomalía → calcular la **severidad base** según `attack_type` (§3).
3. Aplicar la **modulación por confianza** (§4): bajar un nivel si `confidence < 0.5`, subir un nivel si `confidence ≥ 0.9`, mantener si `0.5 ≤ confidence < 0.9`.
4. **Clamping**: el resultado queda dentro de `{bajo, medio, alto, crítico}`. Promote sobre `crítico` queda en `crítico`; demote bajo `bajo` queda en `bajo`.
5. Si `attack_type` NO está en la tabla de §3 → usar el **default defensivo `bajo`** (§7).

---

## 3. Severidad base por tipo de ataque (D-08)

| `attack_type` | Severidad base | Justificación |
|---|---|---|
| `port_scan` | `bajo` | Reconocimiento pasivo; no compromete activos. |
| `brute_force` | `bajo` | Credenciales; mitigable por lockout / rate-limit. |
| `reconnaissance` | `bajo` | Enumeración; precursor, no impacto directo. |
| `dos` | `medio` | Degrada disponibilidad del segmento. |
| `ddos` | `medio` | Volumétrico; requiere contención. |
| `botnet` | `medio` | Host comprometido participando; contener antes de escalar. |
| `infiltration` | `medio` | Movimiento inicial; potencial para escalar. |
| `arp_spoofing` | `alto` | Permite MITM y captura de credenciales. |
| `evil_twin` | `alto` | AP malicioso; compromete credenciales WLAN. |
| `mitm` | `alto` | Intercepción directa; confidencialidad comprometida. |
| `deauth_80211` | `crítico` | Corta servicio WLAN; habilita evil twin / WPA handshake capture. |
| `lateral_movement` | `crítico` | Compromiso movíendose entre segmentos. |
| `exploit` | `crítico` | Explotación activa de vulnerabilidad. |

> La fuente de verdad programática es `_BASE_BY_ATTACK` en `src/ids/risk/scorer.py`. Si esta tabla markdown y aquella constante divergen, `scorer.py` gana y este documento es un bug.

---

## 4. Modulación por confianza (D-09)

| Banda de `confidence` | Efecto |
|---|---|
| `confidence < 0.5` | **Demote** un nivel (p. ej. `medio → bajo`) |
| `0.5 ≤ confidence < 0.9` | Mantener nivel base |
| `confidence ≥ 0.9` | **Promote** un nivel (p. ej. `medio → alto`) |

Rationale: el paper IEEE comprometió reportar confianza del modelo por alerta. Usar la confianza como **modulador** y no como determinante evita convertir todas las predicciones con 0.51 en críticas.

---

## 5. Clamping

- `bajo − 1 = bajo` (no existe nivel inferior).
- `crítico + 1 = crítico` (no existe nivel superior).

Ejemplo: `attack_type="deauth_80211"` (base=`crítico`) con `confidence=0.95` → promote → clamp a `crítico`.

---

## 6. Caso benigno (D-10)

```python
score(label="benign", confidence=ANY, attack_type=ANY)  # -> None
```

Un flujo benigno NO produce `AlertRecord`. Si se desea trazabilidad de flujos benignos (auditoría), esa responsabilidad vive en la tabla `events` (Phase 6, STORE-02), no en `alerts`.

---

## 7. Tipo de ataque desconocido (D-11)

```python
score(label="anomaly", confidence=0.7, attack_type="nueva_categoria_no_mapeada")  # -> "bajo"
```

Default `bajo` es defensivo: no silencia la alerta pero no escala innecesariamente. Cuando aparezca una nueva categoría (Phase 5), actualizar `_BASE_BY_ATTACK` **y** esta tabla **y** los tests en el mismo commit.

---

## 8. Tabla completa de decisión (29 casos coincidentes con tests/test_risk.py)

| # | `label` | `attack_type` | `confidence` | Resultado esperado | Comentario |
|---|---|---|---|---|---|
| 1 | `benign` | (cualquiera) | 0.5 | `None` | D-10 |
| 2 | `benign` | `""` | 0.0 | `None` | D-10 con confianza extrema |
| 3 | `benign` | `port_scan` | 0.95 | `None` | D-10 gana sobre base+promote |
| 4 | `anomaly` | `port_scan` | 0.4 | `bajo` | base=bajo, demote+clamp=bajo |
| 5 | `anomaly` | `port_scan` | 0.7 | `bajo` | sin cambio |
| 6 | `anomaly` | `port_scan` | 0.95 | `medio` | promote |
| 7 | `anomaly` | `brute_force` | 0.4 | `bajo` | idem |
| 8 | `anomaly` | `brute_force` | 0.95 | `medio` | promote |
| 9 | `anomaly` | `reconnaissance` | 0.7 | `bajo` | sin cambio |
| 10 | `anomaly` | `dos` | 0.4 | `bajo` | base=medio, demote=bajo |
| 11 | `anomaly` | `dos` | 0.7 | `medio` | sin cambio |
| 12 | `anomaly` | `dos` | 0.95 | `alto` | base=medio, promote=alto |
| 13 | `anomaly` | `ddos` | 0.5 | `medio` | `0.5` es inicio de banda media |
| 14 | `anomaly` | `botnet` | 0.89 | `medio` | `0.89 < 0.9` no promote |
| 15 | `anomaly` | `infiltration` | 0.9 | `alto` | `0.9` activa promote |
| 16 | `anomaly` | `arp_spoofing` | 0.4 | `medio` | base=alto, demote=medio |
| 17 | `anomaly` | `arp_spoofing` | 0.7 | `alto` | sin cambio |
| 18 | `anomaly` | `evil_twin` | 0.95 | `crítico` | base=alto, promote=crítico |
| 19 | `anomaly` | `mitm` | 0.5 | `alto` | sin cambio |
| 20 | `anomaly` | `mitm` | 0.95 | `crítico` | promote |
| 21 | `anomaly` | `deauth_80211` | 0.4 | `alto` | base=crítico, demote=alto |
| 22 | `anomaly` | `deauth_80211` | 0.7 | `crítico` | sin cambio |
| 23 | `anomaly` | `deauth_80211` | 0.95 | `crítico` | base=crítico, promote+clamp=crítico |
| 24 | `anomaly` | `lateral_movement` | 0.95 | `crítico` | promote+clamp |
| 25 | `anomaly` | `exploit` | 0.4 | `alto` | demote |
| 26 | `anomaly` | `unknown_attack` | 0.7 | `bajo` | default defensivo (D-11) |
| 27 | `anomaly` | `""` | 0.95 | `medio` | default `bajo` + promote |
| 28 | `anomaly` | `port_scan` | 0.5 | `bajo` | exactamente `0.5` en banda media |
| 29 | `anomaly` | `port_scan` | 0.9 | `medio` | exactamente `0.9` activa promote |

---

## 9. Cómo actualizar la política

1. Editar `_BASE_BY_ATTACK`, `_DEMOTE_THRESHOLD` o `_PROMOTE_THRESHOLD` en `src/ids/risk/scorer.py`.
2. Actualizar §3 (tabla de severidad) y §8 (tabla de casos) en este documento.
3. Añadir o modificar los casos en `tests/test_risk.py::test_score`.
4. Correr `python -m pytest tests/test_risk.py --cov=ids.risk --cov-branch --cov-fail-under=95`.
5. Commitear los tres archivos juntos.

---

*Documento creado en Phase 1 (Plan 02) del roadmap.*
