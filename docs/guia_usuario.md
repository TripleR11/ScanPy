# Guía de Usuario – ScanPy

Guía completa para instalar, configurar y usar el analizador de código Python con LLM local.

---

## 1. Antes de empezar: ¿qué necesitas?

### Requisitos del sistema

| Recurso | Mínimo | Recomendado |
|---------|--------|-------------|
| Python | 3.10 | 3.11+ |
| RAM | 8 GB | 16 GB |
| Espacio en disco | 5 GB libres | 10 GB libres |
| Sistema operativo | Windows 10/11, macOS o Linux | — |

### Software requerido

1. **Python** – descárgalo en https://python.org
2. **Ollama** – descárgalo en https://ollama.com e instálalo
3. **Git** (opcional, para clonar el repositorio) – https://git-scm.com

---

## 2. Instalación paso a paso

### Paso 1: Obtener el código

Opción A – Clonar el repositorio:

```bash
git clone https://github.com/tu-usuario/ScanPy.git
cd ScanPy
```

Opción B – Descargar como ZIP y descomprimir.

### Paso 2: Crear el entorno virtual

**Windows (PowerShell):**

```powershell
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### Paso 3: Instalar dependencias de Python

```bash
pip install -r requirements.txt
```

### Paso 4: Instalar herramientas estáticas adicionales

ScanPy usa `bandit` (seguridad) y `mypy` (tipos). Instálalos explícitamente:

```bash
pip install bandit mypy
```

### Paso 5: Instalar Ollama

Si aún no tienes Ollama instalado, descárgalo e instálalo desde https://ollama.com:

- **Windows / macOS:** descarga el instalador desde ollama.com y ejecútalo.
- **Linux:** ejecuta en terminal:

   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```

Verifica que esté instalado:

   ```bash
   ollama --version
   ```

### Paso 6: Configurar Ollama

1. Inicia Ollama en una terminal:

   ```bash
   ollama serve
   ```

2. Descarga el modelo configurado por defecto (`qwen2.5-coder:3b`):

   ```bash
   ollama pull qwen2.5-coder:3b
   ```

   Puedes usar otro modelo editando `config.py` (variable `MODELO`).

3. Verifica que Ollama responde en `http://localhost:11434`.

### Paso 7: Ejecutar ScanPy

```bash
streamlit run app.py
```

La interfaz se abrirá automáticamente en tu navegador en `http://localhost:8501`.

---

## 3. Interfaz de usuario

### Entrada de código

En la barra lateral izquierda encontrarás:

- **Subir archivo `.py`**: carga un archivo desde tu disco.
- **Área de texto**: pega directamente el código Python que quieres analizar.
- **Contador de líneas**: muestra cuántas líneas de código hay.
- **Umbrales de configuración**:
  - *Complejidad ciclomática* (default: 10)
  - *Longitud de función* en líneas (default: 30)
- **Botón "Ejecutar análisis"**: inicia el pipeline completo.

### Las 5 pestañas de resultados

#### 📊 Resumen ejecutivo

Muestra un gráfico de barras con la cantidad de hallazgos por severidad (alta, media, baja) y dos tarjetas:

- **Errores encontrados**: total y cantidad de severidad alta.
- **Malas prácticas encontradas**: total y cantidad de principios vulnerados.

También muestra la probabilidad estimada de IA con una barra de progreso y el nivel de confianza.

#### 🤖 Detección de IA

- **Probabilidad estimada**: porcentaje grande con barra de progreso.
- **Justificación del modelo**: resumen del LLM si está disponible.
- **Evidencias consideradas**: lista de indicadores que activaron la detección (heurísticas + LLM).

> Esta es una estimación basada en indicadores, no un veredicto definitivo sobre la autoría del código.

#### 🐞 Errores

Lista de errores detectados con filtro por severidad. Cada error muestra:

- Línea donde ocurre.
- Severidad (alta/media/baja) con badge de color.
- Origen (estático o LLM).
- Tipo de error.
- Descripción del problema.
- Sugerencia de corrección (si está disponible).

Tipos de errores comunes:
- Errores de sintaxis.
- División por cero literal.
- Variables usadas antes de ser definidas.
- `except:` sin tipo específico.
- Imports no usados (según la herramienta).
- Problemas de tipos detectados por mypy.
- Problemas de seguridad detectados por bandit.

#### 🧹 Malas prácticas

Lista de malas prácticas con filtro por severidad. Cada una muestra:

- Línea donde ocurre.
- Principio vulnerado (Clean Code, Complejidad Ciclomática, Seguridad, Tipado, etc.).
- Descripción del problema.
- Propuesta de mejora/refactorización.
- Origen (estático o LLM).

Principios comunes:
- Función demasiado larga.
- Complejidad ciclomática alta.
- Demasiados parámetros.
- Anidamiento profundo.
- Parámetro mutable por defecto.
- Magic number repetido.
- Clase con demasiados métodos.
- Falta de docstring en función pública.
- Variable global.
- Bloques de código duplicados.

#### 💻 Código anotado

Vista del código fuente con números de línea. Las líneas que tienen hallazgos asociados muestran emojis de severidad (🔴 alta, 🟡 media, 🟢 baja). Pasa el cursor sobre la línea para ver la descripción del hallazgo.

### Exportación

Al final de la página encontrarás un botón para descargar el reporte completo en formato JSON (`reporte_codaudit.json`). El archivo incluye:

- `probabilidad_ia`: porcentaje estimado.
- `nivel_confianza_ia`: bajo / medio / alto.
- `justificacion_ia`: lista de evidencias.
- `resumen_ia`: resumen del LLM.
- `errores`: lista de errores con línea, tipo, severidad, descripción y sugerencia.
- `malas_practicas`: lista con línea, principio, descripción y propuesta.
- `resumen_severidad`: conteo por nivel.
- `truncado`: si el código superó las 300 líneas y fue truncado.

---

## 4. Configuración avanzada

Edita el archivo `config.py` para ajustar el comportamiento:

```python
OLLAMA_URL = "http://localhost:11434"
MODELO = "qwen2.5-coder:3b"

# Umbrales de malas prácticas
UMBRAL_FUNCION_LARGA = 30
UMBRAL_COMPLEJIDAD_ALTA = 10
UMBRAL_MAX_PARAMETROS = 5
UMBRAL_ANIDAMIENTO = 3
UMBRAL_DUPLICADOS_MIN_LINEAS = 5
UMBRAL_METODOS_MAX_CLASE = 15
UMBRAL_MAGIC_NUMBER_LINEAS = 3

# Herramientas estáticas
HABILITAR_BANDIT = True
HABILITAR_MYPY = True

MAX_LINEAS_CODIGO = 300
```

Cambia `MODELO` si quieres usar un modelo diferente de Ollama (por ejemplo, `qwen2.5-coder:3b` o `qwen2.5-coder:7b`).

---

## 5. Muestras incluidas

Prueba la herramienta con los archivos en `samples/`:

| Archivo | Qué esperar |
|---------|-------------|
| `samples/humano.py` | Código estilo natural, baja probabilidad de IA, pocos hallazgos. |
| `samples/generado_ia.py` | Estructura de asistente, alta probabilidad de IA, type hints, docstrings formales. |
| `samples/con_errores.py` | Muchos errores deliberados: variable indefinida, `except:` vacío, función larga, anidamiento profundo, nombres poco claros. |

Copia el contenido de cualquiera de estos archivos al área de texto y ejecuta el análisis.

---

## 6. Solución de problemas

| Problema | Posible causa | Solución |
|----------|---------------|----------|
| `No se pudo conectar con Ollama` | Ollama no está corriendo | Ejecuta `ollama serve` en otra terminal |
| `Modelo no encontrado` | El modelo no está descargado | Ejecuta `ollama pull qwen2.5-coder:3b` |
| `bandit / mypy no encontrados` | Herramientas no instaladas | `pip install bandit mypy` |
| Código vacío | No se pegó ni subió código | Ingresa código en el área de texto o sube un `.py` |
| JSON inválido del LLM | El modelo respondió mal formado | Se reintenta automáticamente una vez |
| Código muy lento | Equipo con poca RAM o modelo grande | Usa el modelo 3B y cierra otras aplicaciones |
| Código truncado | Más de 300 líneas | Reduce el código o edita `MAX_LINEAS_CODIGO` en `config.py` |

---

## 7. Limitaciones importantes

- **Detección de IA es una estimación**: ninguna herramienta puede asegurar con certeza si un código fue generado por IA. Usa el porcentaje como referencia, no como veredicto.
- **Solo Python**: la primera versión soporta únicamente archivos `.py`.
- **Prioridad del estático**: los hallazgos del análisis estático tienen prioridad sobre la opinión del LLM, ya que modelos pequeños locales pueden equivocarse.
- **Rendimiento local**: depende del hardware de tu máquina. Modelo 3B recomendado para equipos con 8 GB RAM.

---

## 8. Pruebas automáticas

Ejecuta las pruebas unitarias incluidas:

```bash
python tests/test_static.py
```

Deben pasar las 5 pruebas. Estas verifican la detección de `except:` vacío, nombres poco claros, errores de sintaxis y los indicadores de IA.

---

## 9. Soporte y contribución

ScanPy es un proyecto académico desarrollado como parte del curso **Desarrollo Adaptativo e Integrado del Software**.

Si quieres contribuir:

1. Haz un fork del repositorio.
2. Crea una rama para tu feature (`git checkout -b feature/nombre`).
3. Commit tus cambios (`git commit -m "feat: descripcion"`).
4. Push a tu rama (`git push origin feature/nombre`).
5. Abre un Pull Request.

Mejoras futuras planeadas: historial de análisis, exportación a PDF, soporte para más lenguajes y comparación entre modelos de Ollama.
