"""Consolida análisis estático, indicadores de IA y diagnóstico del LLM
en un solo reporte. Los hallazgos estáticos (evidencia objetiva) se integran
directamente en errores y malas prácticas; el LLM complementa sin reemplazarlos.
"""

from config import MAX_LINEAS_CODIGO
from src.static_analysis import analizar_estatico
from src.ai_indicators import calcular_indicadores_ia
from src.prompts import PROMPT_SISTEMA, construir_prompt_usuario
from src.llm_client import consultar_llm, OllamaNoDisponibleError, RespuestaInvalidaError


def _normalizar_severidad(valor) -> str:
    valor = str(valor).lower() if valor else ""
    return valor if valor in ("alta", "media", "baja") else "baja"


def _estatico_a_error(h: dict) -> dict | None:
    """Convierte un hallazgo estático en entrada del panel Errores."""
    if h.get("categoria") != "error":
        return None
    return {
        "linea": h.get("linea", 0),
        "tipo": "sintaxis",
        "severidad": h.get("severidad", "media"),
        "descripcion": h.get("descripcion", ""),
        "sugerencia_correccion": "",
        "origen": h.get("origen", "estatico"),
    }


def _estatico_a_mala_practica(h: dict) -> dict | None:
    """Convierte un hallazgo estático en entrada del panel Malas prácticas."""
    if h.get("categoria") != "mala_practica":
        return None
    origen = h.get("origen", "estatico")
    principio_map = {
        "pylint": "Clean Code",
        "flake8": "Clean Code",
        "radon": "Complejidad Ciclomática",
        "ast": "Clean Code / SOLID",
        "bandit": "Seguridad",
        "mypy": "Tipado",
    }
    return {
        "linea": h.get("linea", 0),
        "principio_vulnerado": principio_map.get(origen, "Clean Code"),
        "descripcion": h.get("descripcion", ""),
        "propuesta_mejora": "",
        "origen": origen,
    }


def _deduplicar(lista: list, clave: str) -> list:
    visto = set()
    resultado = []
    for item in lista:
        k = (item.get("linea"), item.get(clave, "").strip().lower())
        if k in visto:
            continue
        visto.add(k)
        resultado.append(item)
    return resultado


def generar_reporte(codigo: str) -> dict:
    if not codigo or not codigo.strip():
        return {"error": "El código está vacío. Pega o sube un archivo .py para analizar."}

    lineas = codigo.splitlines()
    if len(lineas) > MAX_LINEAS_CODIGO:
        codigo = "\n".join(lineas[:MAX_LINEAS_CODIGO])
        truncado = True
    else:
        truncado = False

    hallazgos_estaticos = analizar_estatico(codigo)
    indicadores_ia = calcular_indicadores_ia(codigo)

    prompt_usuario = construir_prompt_usuario(codigo, hallazgos_estaticos, indicadores_ia)

    diagnostico_llm = {}
    try:
        diagnostico_llm = consultar_llm(PROMPT_SISTEMA, prompt_usuario) or {}
    except (OllamaNoDisponibleError, RespuestaInvalidaError) as e:
        return {"error": str(e)}

    # --- Detección de IA: LLM primero, heurística como respaldo ---
    deteccion_ia = diagnostico_llm.get("deteccion_ia") or {}
    probabilidad_llm = deteccion_ia.get("probabilidad_porcentaje")
    if probabilidad_llm is not None:
        probabilidad_ia = probabilidad_llm
        nivel_confianza = deteccion_ia.get("nivel_confianza") or "medio"
        resumen_ia = deteccion_ia.get("justificacion") or ""
        indicadores_llm = deteccion_ia.get("indicadores") or []
    else:
        probabilidad_ia = indicadores_ia["puntaje"]
        nivel_confianza = "medio"
        resumen_ia = "Estimación basada únicamente en heurísticas (LLM no disponible)."
        indicadores_llm = []

    justificacion_ia = list(indicadores_llm) + list(indicadores_ia["indicadores"])

    # --- Errores: estáticos (evidencia) + LLM (complemento) ---
    errores_estaticos = [
        _estatico_a_error(h) for h in hallazgos_estaticos if _estatico_a_error(h)
    ]
    errores_llm = [
        {**e, "origen": "llm"}
        for e in (diagnostico_llm.get("errores") or [])
        if e.get("descripcion")
    ]
    errores = _deduplicar(errores_estaticos + errores_llm, "descripcion")

    # --- Malas prácticas: estáticos (evidencia) + LLM (complemento) ---
    mp_estaticos = [
        _estatico_a_mala_practica(h) for h in hallazgos_estaticos if _estatico_a_mala_practica(h)
    ]
    mp_llm = [
        {**m, "origen": "llm"}
        for m in (diagnostico_llm.get("malas_practicas") or [])
        if m.get("descripcion")
    ]
    malas_practicas = _deduplicar(mp_estaticos + mp_llm, "descripcion")

    # --- Resumen de severidad: todo junto ---
    resumen_severidad = {"alta": 0, "media": 0, "baja": 0}
    for h in hallazgos_estaticos:
        resumen_severidad[_normalizar_severidad(h.get("severidad"))] += 1
    for e in errores_llm:
        resumen_severidad[_normalizar_severidad(e.get("severidad"))] += 1
    for m in mp_llm:
        resumen_severidad[_normalizar_severidad(m.get("severidad", "baja"))] += 1

    return {
        "truncado": truncado,
        "probabilidad_ia": probabilidad_ia,
        "nivel_confianza_ia": nivel_confianza,
        "justificacion_ia": justificacion_ia,
        "resumen_ia": resumen_ia,
        "errores": errores,
        "malas_practicas": malas_practicas,
        "hallazgos_estaticos": hallazgos_estaticos,
        "resumen_severidad": resumen_severidad,
    }
