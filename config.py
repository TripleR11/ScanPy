"""Configuración central: modelo LLM, URL de Ollama y umbrales de malas prácticas."""

OLLAMA_URL = "http://localhost:11434"
MODELO = "qwen2.5-coder:3b"

# Umbrales para reglas de malas prácticas
UMBRAL_FUNCION_LARGA = 30
UMBRAL_COMPLEJIDAD_ALTA = 10
UMBRAL_MAX_PARAMETROS = 5
UMBRAL_ANIDAMIENTO = 3

# Umbrales adicionales para detección más robusta
UMBRAL_DUPLICADOS_MIN_LINEAS = 5          # líneas mínimas para considerar bloque duplicado
UMBRAL_METODOS_MAX_CLASE = 15             # métodos máximos por clase antes de alertar
UMBRAL_MAGIC_NUMBER_LINEAS = 3            # repeticiones mínimas de un literal numérico para flaggear
UMBRAL_LONGITUD_NOMBRE_MIN = 2            # longitud mínima aceptable para nombres de variables

# Herramientas estáticas adicionales
HABILITAR_BANDIT = True
HABILITAR_MYPY = True

MAX_LINEAS_CODIGO = 300
