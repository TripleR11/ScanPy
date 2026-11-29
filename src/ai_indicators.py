"""Heurísticas de estilo para estimar si un código fue generado con IA.

Devuelve un puntaje 0-100 (suma ponderada normalizada por tamaño) y la lista
de indicadores activados, para que el resultado sea explicable y no una caja negra.
"""

import ast
import re
import statistics

from config import UMBRAL_FUNCION_LARGA

NOMBRES_GENERICOS = {
    "result",
    "data",
    "helper",
    "process_data",
    "output",
    "value",
    "item",
    "obj",
    "manager",
    "service",
    "controller",
}

# Palabras en español frecuentes en identificadores (sugiere escritura humana mixta)
PALABRAS_ESPANOL = {
    "lista", "tarea", "tareas", "pendiente", "pendientes", "texto", "indice",
    "hecha", "imprimir", "funcion", "clase", "producto", "productos", "precio",
    "cantidad", "nombre", "estado", "valor", "valores", "total", "main",
    "agregar", "eliminar", "actualizar", "consultar", "buscar", "filtrar",
}

# Comentarios que explican lo obvio (patrones típicos de IA tutorial)
PATRONES_COMENTARIO_OBVIO = [
    r"(?i)#\s*(agrega|agregar|inserta|insertar|agregue)",
    r"(?i)#\s*(obtiene|obtener|devuelve|retorna|retornar)",
    r"(?i)#\s*(imprime|imprimir|muestra|mostrar|print)",
    r"(?i)#\s*(inicializa|inicializar|crea|crear|define|definir)",
    r"(?i)#\s*(recorre|iterar|itera|para\s+cada)",
    r"(?i)#\s*(verifica|comprueba|chequea|si\s+es)",
    r"(?i)#\s*(retorna\s+el\s+resultado|devuelve\s+el\s+valor)",
]

PESOS = {
    "docstrings_completos": 20,
    "estructura_main": 15,
    "type_hints": 15,
    "manejo_errores_manual": 15,
    "nombres_genericos": 15,
    "uniformidad_estilo": 10,
    "densidad_comentarios": 10,
    "idioma_mezclado": 12,
    "comentarios_obvios": 12,
    "clase_sobreingenierizada": 12,
    "falta_main_guard": 10,
    "type_hints_excesivos": 8,
    "nombres_largos_genericos": 8,
}


def _tiene_estructura_main(arbol) -> bool:
    return any(
        isinstance(n, ast.FunctionDef) and n.name == "main" for n in ast.walk(arbol)
    )


def _tiene_guard_main(codigo: str) -> bool:
    return "__main__" in codigo


def _contiene_palabra_espanol(nombre: str) -> bool:
    nombre_lower = nombre.lower()
    for p in PALABRAS_ESPANOL:
        if p in nombre_lower:
            return True
    return False


def _contiene_palabra_ingles(nombre: str) -> bool:
    # Heurística simple: si tiene letras latinas y no es palabra española conocida
    return bool(re.search(r"[a-zA-Z]", nombre)) and not _contiene_palabra_espanol(nombre)


def _idioma_mezclado(nombres_usados: set) -> bool:
    tiene_esp = any(_contiene_palabra_espanol(n) for n in nombres_usados)
    tiene_ing = any(_contiene_palabra_ingles(n) for n in nombres_usados)
    return tiene_esp and tiene_ing


def _comentarios_obvios(codigo: str) -> int:
    cuenta = 0
    for linea in codigo.splitlines():
        if linea.strip().startswith("#"):
            texto = linea.split("#", 1)[1] if "#" in linea else ""
            for patron in PATRONES_COMENTARIO_OBVIO:
                if re.search(patron, texto):
                    cuenta += 1
                    break
    return cuenta


def _clase_sobreingenierizada(arbol) -> bool:
    """Detecta clases con un solo método para lógica que podría ser función."""
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ClassDef):
            metodos = [
                m for m in nodo.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            if len(metodos) == 1:
                return True
    return False


def _falta_main_guard_en_script_con_funciones(arbol, codigo: str) -> bool:
    funciones = [n for n in ast.walk(arbol) if isinstance(n, ast.FunctionDef)]
    if len(funciones) <= 1:
        return False
    tiene_main_func = any(n.name == "main" for n in funciones)
    tiene_guard = "__main__" in codigo
    return tiene_main_func and not tiene_guard


def _type_hints_excesivos(funciones: list) -> bool:
    """Muchos type hints en funciones con cuerpo trivial (una sola línea de retorno)."""
    if not funciones:
        return False
    conta_excesivos = 0
    for f in funciones:
        tiene_hint = f.returns is not None or any(
            a.annotation is not None for a in f.args.args
        )
        cuerpo_trivial = (
            len(f.body) == 1
            and isinstance(f.body[0], ast.Return)
            and isinstance(f.body[0].value, (ast.Constant, ast.Name, ast.List, ast.Dict))
        )
        if tiene_hint and cuerpo_trivial:
            conta_excesivos += 1
    return conta_excesivos / len(funciones) > 0.6


def _nombres_largos_genericos(nombres_usados: set) -> bool:
    """IA tiende a nombres largos y genéricos (data_manager, process_result, etc.)."""
    genericos_largos = {
        n for n in nombres_usados
        if len(n) > 12 and any(g in n.lower() for g in NOMBRES_GENERICOS)
    }
    return len(genericos_largos) > 0


def calcular_indicadores_ia(codigo: str) -> dict:
    indicadores_activados = []
    puntaje_bruto = 0

    try:
        arbol = ast.parse(codigo)
    except SyntaxError:
        return {
            "puntaje": 0,
            "indicadores": ["No se pudo analizar: código con errores de sintaxis"],
        }

    lineas = [l for l in codigo.splitlines() if l.strip()]
    total_lineas = len(lineas)
    total_funciones = len(
        [n for n in ast.walk(arbol) if isinstance(n, ast.FunctionDef)]
    )

    # Factor de normalización: archivos muy cortos no deberían scorear alto solo
    # por tener una docstring o type hint. Umbral mínimo de complejidad.
    if total_lineas < 5 and total_funciones == 0:
        return {"puntaje": 0, "indicadores": []}

    # ---------- 1. Docstrings completos ----------
    if total_funciones > 0:
        con_docstring_completo = sum(
            1
            for f in ast.walk(arbol)
            if isinstance(f, ast.FunctionDef)
            and ast.get_docstring(f)
            and ("Args" in ast.get_docstring(f) or "Returns" in ast.get_docstring(f))
        )
        proporcion = con_docstring_completo / total_funciones
        if proporcion > 0.6:
            puntaje_bruto += PESOS["docstrings_completos"]
            indicadores_activados.append(
                f"{con_docstring_completo}/{total_funciones} funciones con docstrings "
                "completos (Args/Returns), típico de generación asistida"
            )

    # ---------- 2. Estructura main() + if __name__ ----------
    tiene_main = _tiene_estructura_main(arbol)
    tiene_guard = _tiene_guard_main(codigo)
    if tiene_main and tiene_guard:
        puntaje_bruto += PESOS["estructura_main"]
        indicadores_activados.append(
            "Estructura con función main() y bloque if __name__ == '__main__'"
        )

    # ---------- 3. Type hints generalizados ----------
    if total_funciones > 0:
        con_hints = sum(
            1
            for f in ast.walk(arbol)
            if isinstance(f, ast.FunctionDef)
            and (f.returns is not None or any(a.annotation is not None for a in f.args.args))
        )
        if con_hints / total_funciones > 0.7:
            puntaje_bruto += PESOS["type_hints"]
            indicadores_activados.append(
                f"{con_hints}/{total_funciones} funciones con type hints consistentes"
            )

    # ---------- 4. Manejo de errores "de manual" ----------
    manejadores = [n for n in ast.walk(arbol) if isinstance(n, ast.ExceptHandler)]
    mensajes_formales = 0
    for m in manejadores:
        codigo_bloque = ast.dump(m)
        if re.search(r"(?i)(error|exception|failed|ocurrió|se produjo)", codigo_bloque):
            mensajes_formales += 1
    if manejadores and mensajes_formales / len(manejadores) > 0.5:
        puntaje_bruto += PESOS["manejo_errores_manual"]
        indicadores_activados.append(
            "Manejo de excepciones con mensajes formales y genéricos en la mayoría de los casos"
        )

    # ---------- 5. Nombres genéricos ----------
    nombres_usados = {
        n.id for n in ast.walk(arbol)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
    }
    nombres_usados |= {f.name for f in ast.walk(arbol) if isinstance(f, ast.FunctionDef)}
    coincidencias = nombres_usados & NOMBRES_GENERICOS
    if coincidencias:
        puntaje_bruto += PESOS["nombres_genericos"]
        indicadores_activados.append(
            f"Nombres genéricos detectados: {', '.join(sorted(coincidencias))}"
        )

    # ---------- 6. Uniformidad de estilo ----------
    if total_lineas > 5:
        longitudes = [len(l) for l in lineas]
        desviacion = statistics.pstdev(longitudes)
        if desviacion < 15:
            puntaje_bruto += PESOS["uniformidad_estilo"]
            indicadores_activados.append(
                f"Baja variación en longitud de líneas (desviación estándar: {desviacion:.1f})"
            )

    # ---------- 7. Densidad de comentarios obvios ----------
    if total_lineas > 0:
        densidad = len([l for l in lineas if l.strip().startswith("#")]) / total_lineas
        if densidad > 0.15:
            puntaje_bruto += PESOS["densidad_comentarios"]
            indicadores_activados.append(
                f"Alta densidad de comentarios ({densidad * 100:.0f}% de las líneas)"
            )

    # ---------- 8. Idioma mezclado (español + inglés) ----------
    if _idioma_mezclado(nombres_usados):
        puntaje_bruto += PESOS["idioma_mezclado"]
        indicadores_activados.append(
            "Mezcla de identificadores en español e inglés, común en código asistido"
        )

    # ---------- 9. Comentarios que explican lo obvio ----------
    n_comentarios_obvios = _comentarios_obvios(codigo)
    if n_comentarios_obvios > 0:
        puntaje_bruto += PESOS["comentarios_obvios"]
        indicadores_activados.append(
            f"{n_comentarios_obvios} comentario(s) que explican lo obvio (estilo tutorial)"
        )

    # ---------- 10. Clase sobreingenierizada ----------
    if _clase_sobreingenierizada(arbol):
        puntaje_bruto += PESOS["clase_sobreingenierizada"]
        indicadores_activados.append(
            "Clase con un solo método para lógica simple (sobreingeniería típica de IA)"
        )

    # ---------- 11. Falta de if __name__ en script con varias funciones ----------
    if _falta_main_guard_en_script_con_funciones(arbol, codigo):
        puntaje_bruto += PESOS["falta_main_guard"]
        indicadores_activados.append(
            "Varias funciones sin bloque if __name__ == '__main__' (estructura inconsistente)"
        )

    # ---------- 12. Type hints excesivos en funciones triviales ----------
    todas_funciones = [n for n in ast.walk(arbol) if isinstance(n, ast.FunctionDef)]
    if _type_hints_excesivos(todas_funciones):
        puntaje_bruto += PESOS["type_hints_excesivos"]
        indicadores_activados.append(
            "Type hints en funciones con cuerpo trivial, típico de generación asistida"
        )

    # ---------- 13. Nombres largos genéricos ----------
    if _nombres_largos_genericos(nombres_usados):
        puntaje_bruto += PESOS["nombres_largos_genericos"]
        indicadores_activados.append(
            "Nombres largos y genéricos (ej. data_manager, process_result)"
        )

    # ---------- Normalización por tamaño ----------
    # Si el código es muy pequeño, escalar el puntaje para no inflarlo.
    factor_tamano = min(1.0, total_lineas / 50.0)
    puntaje_final = int(puntaje_bruto * factor_tamano)

    return {"puntaje": min(puntaje_final, 100), "indicadores": indicadores_activados}
