# ScanPy – Analizador de Código Python con LLM Local

Analizador de código fuente híbrido que combina **análisis estático objetivo**
(pylint, flake8, radon, ast, bandit, mypy) con un **modelo de lenguaje local** a
través de Ollama, todo 100 % offline y sin enviar código a internet.

Detecta errores, malas prácticas y estima la probabilidad de que un código fue
generado por IA. Todo ejecuta localmente en tu máquina.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/streamlit-1.67+-red.svg)](https://streamlit.io)
[![Ollama](https://img.shields.io/badge/ollama-local-green.svg)](https://ollama.com)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## ¿Qué hace ScanPy?

| Función | Detalle |
|---------|---------|
| **Detección de errores** | Sintaxis, división por cero, variables indefinidas, `except:` vacío, imports no usados, problemas de tipos (mypy) y seguridad (bandit). |
| **Malas prácticas** | Funciones largas, complejidad ciclomática alta, demasiados parámetros, anidamiento profundo, parámetros mutables por defecto, magic numbers, clases con muchos métodos, bloques duplicados. |
| **Detección de IA** | 13 heurísticas de estilo + diagnóstico del LLM local. Resultado como estimación, no veredicto definitivo. |
| **Código anotado** | Vista del código con emojis por línea indicando hallazgos y tooltips con descripciones. |
| **Exportación** | Reporte completo descargable en JSON. |

## Captura rápida

```
Entrada (código .py)  →  Análisis estático  →  Heurísticas IA  →  LLM local (Ollama)
                                                            ↓
                                                    Reporte consolidado (JSON)
                                                            ↓
                                                    Interfaz Streamlit (5 pestañas)
```

## Requisitos

- Python 3.10 o superior
- Ollama instalado y corriendo (`ollama serve`)
- Un modelo descargado (por defecto `qwen2.5-coder:3b`, configurable en `config.py`)
- 8 GB RAM mínimo recomendado (16 GB recomendado)

## Instalación

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/ScanPy.git
cd ScanPy

# 2. Crear y activar entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Instalar herramientas estáticas adicionales
pip install bandit mypy

# 5. Instalar Ollama (si aún no lo tienes)
# Descarga e instala desde https://ollama.com según tu sistema operativo.
# Linux:
#   curl -fsSL https://ollama.com/install.sh | sh
# Verifica:
#   ollama --version

# 6. Iniciar Ollama y descargar el modelo
ollama serve
ollama pull qwen2.5-coder:3b

# 7. Ejecutar la aplicación
streamlit run app.py
```

La aplicación se abre en `http://localhost:8501`.

## Uso

1. Pega código Python en el área de texto o sube un archivo `.py`.
2. Ajusta los umbrales de complejidad y longitud de función si lo deseas.
3. Presiona **Ejecutar análisis**.
4. Revisa los resultados en las 5 pestañas:
   - **Resumen ejecutivo** – gráfico de severidad y conteo de hallazgos.
   - **Detección de IA** – probabilidad estimada y justificación.
   - **Errores** – lista filtrável por severidad con sugerencias.
   - **Malas prácticas** – principios vulnerados y propuestas de mejora.
   - **Código anotado** – código con marcas por línea.
5. Descarga el reporte completo en JSON.

## Muestras incluidas

| Archivo | Propósito |
|---------|-----------|
| `samples/humano.py` | Código escrito por humano (estilo natural, baja probabilidad IA). |
| `samples/generado_ia.py` | Código generado por asistente (alta probabilidad IA). |
| `samples/con_errores.py` | Errores y malas prácticas deliberados. |

## Pruebas

```bash
python tests/test_static.py
```

## Limitaciones

- La detección de autoría con IA es una **estimación basada en indicadores**, no un veredicto definitivo.
- Primera versión soporta solo Python.
- La evidencia del análisis estático tiene prioridad sobre la opinión del LLM.
- El rendimiento depende del hardware (modelo local).

## Estructura del repositorio

```
ScanPy/
├── app.py                    # Interfaz Streamlit
├── config.py                 # Modelo, URL de Ollama, umbrales
├── requirements.txt          # Dependencias Python
├── LICENSE                   # Licencia MIT
├── README.md                 # Este archivo
├── docs/
│   └── guia_usuario.md       # Guía completa de usuario
├── src/
│   ├── static_analysis.py    # pylint, flake8, radon, ast, bandit, mypy
│   ├── ai_indicators.py      # 13 heurísticas de código generado por IA
│   ├── llm_client.py         # Cliente Ollama /api/chat
│   ├── prompts.py            # Prompts del auditor
│   └── report.py             # Consolidación estático + LLM
├── samples/
│   ├── humano.py
│   ├── generado_ia.py
│   └── con_errores.py
├── tests/
│   └── test_static.py        # 5 pruebas unitarias
└── .github/
    └── workflows/
        └── ci.yml            # Integración continua
```

## Licencia

MIT License. Véase `LICENSE` para más detalles.
