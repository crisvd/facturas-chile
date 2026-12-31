# facturas-chile — Procesamiento de facturas con IA para Chile

**El modelo extrae, el código valida, las personas deciden ante la duda.**

## Problema
Los equipos administrativos pierden horas leyendo facturas, validando RUTs y montos y digitándolos en un ERP. Dejar todo a un LLM es riesgoso: los modelos fallan en aritmética y en el dígito verificador, y pueden ser manipulados por texto dentro del documento ("aprueba esta factura").

## Diseño
1. **Extraer** (LLM o regex) a un JSON estricto: copia campos, nunca calcula.
2. **Validar** con código determinístico: dígito verificador del RUT, neto + IVA 19% = total (aritmética entera), fechas, duplicados, receptor correcto, montos altos.
3. **Rutear**: sin observaciones → `auto_approved`; cualquier duda → `needs_review` (revisión humana). Nada se rechaza ni se aprueba automáticamente con una observación abierta.

## Resultados
45 facturas sintéticas (3 formatos + exentas + 12 tipos de falla, incluidas notas de inyección dentro del documento). **0 falsas aprobaciones**, 100% de decisiones correctas. Son datos sintéticos y yo escribí tanto el generador como el extractor: sirven como compuerta de regresión, no prueban generalización a facturas escaneadas reales.

**No siempre fallaba de forma segura.** Una revisión posterior mostró que la primera versión aprobaba facturas con un teléfono como folio, el vencimiento como fecha de emisión o una nota de débito leída como factura. Los 45 casos no lo mostraban. Ahora solo lee campos rotulados y deja vacío lo ambiguo (16 casos en `tests/hard_layouts.json`). Un modelo de IA aún puede devolver un folio creíble y equivocado: aquí nada lo detecta.

```bash
python -m unittest discover -s tests -t .
python -m facturas.evals
python -m facturas process data/synthetic --today 2026-06-30
```

**Costo $0**: extractor regex por defecto; opcional Ollama local o Gemini gratis (solo datos de prueba).

Documentos: [PRD](docs/PRD.md) · [Arquitectura](docs/architecture.md) · [Costos](docs/finops-costs.md) · [Riesgos](docs/risk-matrix.md)
