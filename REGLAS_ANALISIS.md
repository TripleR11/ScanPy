# Reglas de análisis de ScanPy

Este documento describe todas las reglas que utiliza ScanPy para detectar **código generado por IA**, **errores en el código** y **malas prácticas**. Está pensado para que quede documentado en el repositorio y sea fácil de consultar.

---

## 1. Arquitectura general del análisis

ScanPy es un analizador híbrido de código Python. El flujo es:

```
Código fuente (.py)
    ↓
Análisis estático (reglas duras + herramientas externas)
    ↓
Heurísticas de estilo para detección de IA
    ↓
Modelo de lenguaje local (Ollama) — complemento y validación
    ↓
Reporte consolidado (JSON)
```

El orquestador central es `src/report.py` (`generar_reporte`). Todo corre localmente y sin enviar código a internet.

---

## 2. Detección de código generado por IA

Ubicación: `src/ai_indicators.py`  
Función principal: `calcular_indicadores_ia(codigo)`

No es un veredicto definitivo, sino una **estimación de probabilidad (0–100)** basada en 13 heurísticas de estilo ponderadas.

### Pesos de cada heurística (`PESOS`)

| ID | Heurística | Peso | Qué busca |
|----|------------|------|-----------|
| 1 | Docstrings completos (Args/Returns) | 20 | Más del 60% de funciones con docstring formal que incluya Args y Returns |
| 2 | Estructura `main()` + `if __name__` | 15 | Presencia de función llamada `main` y bloque `if __name__ == '__main__'` |
| 3 | Type hints generalizados | 15 | Más del 70% de funciones con anotaciones de tipos |
| 4 | Manejo de errores "de manual" | 15 | Bloques `except` con mensajes genéricos y formales (ej. "Error al…") |
| 5 | Nombres genéricos | 15 | Uso de nombres como `result`, `data`, `helper`, `process_data`, `output`, `value`, `item`, `obj`, `manager`, `service`, `controller` |
| 6 | Uniformidad de estilo | 10 | Baja variación en la longitud de las líneas (desviación estándar < 15) |
| 7 | Alta densidad de comentarios | 10 | Más del 15% de las líneas son comentarios |
| 8 | Idioma mezclado (español + inglés) | 12 | Identificadores que mezclan palabras en español e inglés |
| 9 | Comentarios obvios (estilo tutorial) | 12 | Comentarios que explican lo obvio (ej. `# agrega`, `# obtiene`, `# imprime`) |
| 10 | Clase sobreingenierizada | 12 | Clase con un solo método para lógica que podría ser una función simple |
| 11 | Falta de `if __name__` en script con varias funciones | 10 | Varias funciones pero sin bloque de entrada `if __name__` |
| 12 | Type hints excesivos en funciones triviales | 8 | Type hints en funciones cuyo cuerpo es un solo `return` |
| 13 | Nombres largos genéricos | 8 | Nombres de más de 12 caracteres que contienen palabras genéricas (ej. `data_manager`, `process_result`) |

### Cálculo del puntaje

1. Se parsea el código con `ast`.
2. Si hay `SyntaxError`, el puntaje es 0.
3. Si el código tiene menos de 5 líneas y ninguna función, el puntaje es 0.
4. Se suma el peso de cada heurística activada.
5. Se aplica un factor de tamaño: `min(1.0, total_lineas / 50)` para no inflar archivos muy cortos.
6. Resultado final: entero entre 0 y 100.

### Lista de nombres genéricos detectados (`NOMBRES_GENERICOS`)

```
result, data, helper, process_data, output, value, item, obj,
manager, service, controller
```

### Patrones de comentarios obvios (`PATRONES_COMENTARIO_OBVIO`)

Expresiones regulares que detectan comentarios tipo tutorial en español:
- `# agrega / agregar / agregue`
- `# obtiene / obtener / devuelve / retorna / retornar`
- `# imprime / imprimir / muestra / mostrar / print`
- `# inicializa / inicializar / crea / crear / define / definir`
- `# recorre / iterar / itera / para cada`
- `# verifica / comprueba / chequea / si es`
- `# retorna el resultado / devuelve el valor`

---

## 3. Detección de errores en el código

Ubicación principal: `src/static_analysis.py`  
También aporta el LLM local (`src/llm_client.py` → `src/prompts.py`).

Los errores se clasifican con `categoria: "error"` y se muestran en la pestaña "Errores" de la interfaz.

### Reglas del análisis AST propio (`_analizar_ast`)

| Regla | Qué detecta | Severidad | Dónde |
|-------|-------------|-----------|-------|
| Error de sintaxis | Código que no puede ser parseado por Python | Alta | Línea 259–268 |
| División por cero literal | Operación `a / 0` directamente escrita | Alta | Línea 446–458 |
| Variable usada antes de definirse | Se lee una variable que nunca se asignó antes | Alta | Línea 409–420 |
| `except:` sin tipo específico | Bloque `except` vacío que captura todo | Media | Línea 373–383 |

### Reglas de Pylint (`_ejecutar_pylint`)

| Tipo de mensaje | Categoría | Severidad |
|-----------------|-----------|-----------|
| `error`, `fatal` | Error | Alta |
| `warning` | Mala práctica | Media |
| `convention`, `refactor` | Mala práctica | Baja |

### Reglas de Flake8 (`_ejecutar_flake8`)

| Código | Categoría | Severidad |
|--------|-----------|-----------|
| `E9*` (errores de sintaxis) | Error | Alta |
| `F*` (fallos lógicos, nombres no definidos) | Error | Alta |
| Resto (estilo, imports no usados, etc.) | Mala práctica | Baja |

### Reglas de Bandit (seguridad) (`_ejecutar_bandit`)

Solo si `HABILITAR_BANDIT = True`. Detecta problemas de seguridad como uso de `eval`, `exec`, `pickle`, subprocesos inseguros, contraseñas hardcodeadas, etc.

| Severidad Bandit | Severidad ScanPy |
|------------------|------------------|
| HIGH | Alta |
| MEDIUM | Media |
| LOW | Baja |

### Reglas de Mypy (tipos) (`_ejecutar_mypy`)

Solo si `HABILITAR_MYPY = True`. Detecta errores de anotaciones de tipos.

| Categoría | Severidad |
|-----------|-----------|
| Error | Media |

---

## 4. Detección de malas prácticas

Ubicación principal: `src/static_analysis.py`  
También aporta el LLM local (`src/prompts.py`).

Las malas prácticas se clasifican con `categoria: "mala_practica"` y se muestran en la pestaña "Malas prácticas".

### Reglas del análisis AST propio (`_analizar_ast`)

| Regla | Qué detecta | Severidad | Umbral / configuración |
|-------|-------------|-----------|------------------------|
| Función muy larga | Función con más líneas de las permitidas | Media | `UMBRAL_FUNCION_LARGA = 30` |
| Demasiados parámetros | Función con más parámetros de los permitidos | Baja | `UMBRAL_MAX_PARAMETROS = 5` |
| Función pública sin docstring | Función que no empieza con `_` y carece de documentación | Baja | — |
| Anidamiento profundo | Más de 3 niveles de `if`/`for`/`while`/`try`/`with` anidados | Media | `UMBRAL_ANIDAMIENTO = 3` |
| Parámetro mutable por defecto | Uso de `[]`, `{}`, `set()` como valor por defecto en argumento | Alta | — |
| Nombre de variable muy corto | Nombre de 1 carácter (excepto `_`, `i`, `j`) | Baja | `UMBRAL_LONGITUD_NOMBRE_MIN = 2` |
| Nombre poco claro | Nombres como `x`, `a1`, `temp`, `data2`, `x1`, `x2`, `foo`, `bar` | Baja | Lista `NOMBRES_POCO_CLAROS` |
| Variable global | Uso de la sentencia `global` | Media | — |
| Import no utilizado | Módulo importado que nunca se referencia | Baja | — |
| Magic number repetido | Número literal (distinto de 0 y 1) repetido 3 o más veces | Baja | `UMBRAL_MAGIC_NUMBER_LINEAS = 3` |
| Clase con demasiados métodos | Clase con más de 15 métodos | Media | `UMBRAL_METODOS_MAX_CLASE = 15` |
| Bloque de código duplicado | 5 o más líneas idénticas repetidas en el archivo | Media | `UMBRAL_DUPLICADOS_MIN_LINEAS = 5` |

### Reglas de Radon (complejidad ciclomática) (`_ejecutar_radon`)

| Complejidad | Categoría | Severidad |
|-------------|-----------|-----------|
| > 10 | Mala práctica | Media |
| > 20 | Mala práctica | Alta |

Umbral configurable: `UMBRAL_COMPLEJIDAD_ALTA = 10`.

---

## 5. Umbrales configurables

Archivo: `config.py`

| Variable | Valor por defecto | Descripción |
|----------|-------------------|-------------|
| `UMBRAL_FUNCION_LARGA` | 30 | Líneas máximas por función |
| `UMBRAL_COMPLEJIDAD_ALTA` | 10 | Complejidad ciclomática máxima |
| `UMBRAL_MAX_PARAMETROS` | 5 | Parámetros máximos por función |
| `UMBRAL_ANIDAMIENTO` | 3 | Niveles máximos de anidamiento |
| `UMBRAL_DUPLICADOS_MIN_LINEAS` | 5 | Líneas mínimas para considerar bloque duplicado |
| `UMBRAL_METODOS_MAX_CLASE` | 15 | Métodos máximos por clase |
| `UMBRAL_MAGIC_NUMBER_LINEAS` | 3 | Repeticiones mínimas de un literal numérico |
| `UMBRAL_LONGITUD_NOMBRE_MIN` | 2 | Longitud mínima de nombre de variable |
| `HABILITAR_BANDIT` | True | Activar análisis de seguridad con bandit |
| `HABILITAR_MYPY` | True | Activar análisis de tipos con mypy |
| `MAX_LINEAS_CODIGO` | 300 | Líneas máximas de código a analizar |
| `MODELO` | `qwen2.5-coder:3b` | Modelo de Ollama usado |
| `OLLAMA_URL` | `http://localhost:11434` | URL del servidor Ollama |

---

## 6. Ejemplos con los archivos de muestra

### `samples/humano.py` — Código escrito por humano

Estilo natural, pocos indicadores de IA. Baja probabilidad de autoría por IA.

### `samples/generado_ia.py` — Código generado por asistente

Activa múltiples heurísticas de IA:
- Type hints en todas las funciones
- Docstrings con `Args`/`Returns` en cada método
- Nombres genéricos: `result`, `data`, `output`, `manager`
- Clase `InventoryManager` con métodos simples (sobreingeniería ligera)
- Estructura `main()` + `if __name__ == '__main__'`
- Manejo de errores con `except Exception as error` y mensajes formales

### `samples/con_errores.py` — Errores y malas prácticas deliberados

Activa múltiples reglas:
- `def process(a, b, c, d, e, f, x1)`: 7 parámetros (> 5), `x1` nombre poco claro
- `except: pass`: `except:` sin tipo específico
- Anidamiento de 5 niveles `if` (> 3)
- `temp = undefined_variable + 1`: variable usada antes de definirse
- `una_funcion_demasiado_larga_con_muchas_lineas()`: 62 líneas (> 30)
- `import os` sin usar: import no utilizado

---

## 7. Cómo se normalizan los hallazgos

Cada hallazgo (ya sea del AST, pylint, flake8, radon, bandit o mypy) se normaliza a este formato:

```json
{
  "categoria": "error | mala_practica",
  "linea": <número>,
  "descripcion": "<texto>",
  "severidad": "alta | media | baja",
  "origen": "ast | pylint | flake8 | radon | bandit | mypy"
}
```

En `src/report.py`:
- Los hallazgos con `categoria: "error"` van a la lista de **errores**.
- Los hallazgos con `categoria: "mala_practica"` van a la lista de **malas prácticas**.
- Se eliminan duplicados comparando `(línea, descripción)`.
- El LLM complementa (no reemplaza) la evidencia estática.

---

## 8. Limitaciones

- La detección de IA es una **estimación basada en indicadores**, no un veredicto definitivo.
- Solo soporta código Python.
- El análisis estático tiene prioridad sobre la opinión del LLM.
- El rendimiento depende del hardware y del modelo local de Ollama.
- Algunas reglas (pylint, flake8, radon, bandit, mypy) requieren que las herramientas estén instaladas en el entorno.

---

## 9. Estructura de archivos relacionada

```
src/
├── static_analysis.py   # Reglas de errores y malas prácticas (AST + herramientas externas)
├── ai_indicators.py     # 13 heurísticas de detección de IA
├── prompts.py           # Prompt del auditor LLM
├── llm_client.py        # Cliente Ollama
└── report.py            # Consolidación de todo el análisis
config.py                # Umbrales y configuración
tests/
└── test_static.py       # Pruebas unitarias de las reglas estáticas
```
