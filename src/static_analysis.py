"""Análisis estático: pylint, flake8, radon, ast, bandit y mypy.

Normaliza todos los hallazgos a:
{
  "categoria": "error" | "mala_practica",
  "linea": int,
  "descripcion": str,
  "severidad": "alta" | "media" | "baja",
  "origen": str,
}
"""

import ast
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict

from config import (
    HABILITAR_BANDIT,
    HABILITAR_MYPY,
    UMBRAL_ANIDAMIENTO,
    UMBRAL_COMPLEJIDAD_ALTA,
    UMBRAL_DUPLICADOS_MIN_LINEAS,
    UMBRAL_FUNCION_LARGA,
    UMBRAL_LONGITUD_NOMBRE_MIN,
    UMBRAL_MAGIC_NUMBER_LINEAS,
    UMBRAL_METODOS_MAX_CLASE,
    UMBRAL_MAX_PARAMETROS,
)

logger = logging.getLogger(__name__)

NOMBRES_POCO_CLAROS = {"x", "a1", "temp", "data2", "x1", "x2", "foo", "bar"}


def _herramienta_disponible(nombre: str) -> bool:
    return shutil.which(nombre) is not None


def _ejecutar_comando(cmd: list, timeout: int = 60) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        logger.warning("Comando excedio tiempo de espera: %s", " ".join(cmd))
        return subprocess.CompletedProcess(cmd, -1, "", "timeout")
    except FileNotFoundError:
        logger.warning("Herramienta no encontrada: %s", cmd[0])
        return subprocess.CompletedProcess(cmd, -127, "", "not found")


# ---------------------------------------------------------------------------
# pylint
# ---------------------------------------------------------------------------

def _ejecutar_pylint(ruta_archivo: str) -> list:
    hallazgos = []
    if not _herramienta_disponible("pylint"):
        return hallazgos
    try:
        resultado = _ejecutar_comando(
            [sys.executable, "-m", "pylint", "--output-format=json", ruta_archivo]
        )
        salida = resultado.stdout.strip()
        if not salida:
            return hallazgos
        mensajes = json.loads(salida)
        mapa_severidad = {
            "error": "alta",
            "fatal": "alta",
            "warning": "media",
            "convention": "baja",
            "refactor": "baja",
        }
        for m in mensajes:
            tipo = m.get("type", "warning")
            hallazgos.append(
                {
                    "categoria": "error" if tipo in ("error", "fatal") else "mala_practica",
                    "linea": m.get("line", 0),
                    "descripcion": m.get("message", ""),
                    "severidad": mapa_severidad.get(tipo, "media"),
                    "origen": "pylint",
                }
            )
    except Exception as e:
        logger.warning("pylint fallo: %s", e)
    return hallazgos


# ---------------------------------------------------------------------------
# flake8
# ---------------------------------------------------------------------------

def _ejecutar_flake8(ruta_archivo: str) -> list:
    hallazgos = []
    if not _herramienta_disponible("flake8"):
        return hallazgos
    try:
        resultado = _ejecutar_comando(
            [sys.executable, "-m", "flake8", "--format=%(row)d|%(code)s|%(text)s", ruta_archivo]
        )
        for linea in resultado.stdout.strip().splitlines():
            partes = linea.split("|", 2)
            if len(partes) != 3:
                continue
            num_linea, codigo, texto = partes
            es_error = codigo.startswith("E9") or codigo.startswith("F")
            hallazgos.append(
                {
                    "categoria": "error" if es_error else "mala_practica",
                    "linea": int(num_linea),
                    "descripcion": f"{codigo}: {texto}",
                    "severidad": "alta" if es_error else "baja",
                    "origen": "flake8",
                }
            )
    except Exception as e:
        logger.warning("flake8 fallo: %s", e)
    return hallazgos


# ---------------------------------------------------------------------------
# radon
# ---------------------------------------------------------------------------

def _ejecutar_radon(ruta_archivo: str) -> list:
    hallazgos = []
    if not _herramienta_disponible("radon"):
        return hallazgos
    try:
        resultado = _ejecutar_comando(
            [sys.executable, "-m", "radon", "cc", "-j", ruta_archivo]
        )
        datos = json.loads(resultado.stdout or "{}")
        for _archivo, bloques in datos.items():
            for bloque in bloques:
                complejidad = bloque.get("complexity", 0)
                if complejidad > UMBRAL_COMPLEJIDAD_ALTA:
                    hallazgos.append(
                        {
                            "categoria": "mala_practica",
                            "linea": bloque.get("lineno", 0),
                            "descripcion": (
                                f"Funcion '{bloque.get('name')}' con complejidad "
                                f"ciclomatica {complejidad} (umbral: {UMBRAL_COMPLEJIDAD_ALTA})"
                            ),
                            "severidad": "alta" if complejidad > 20 else "media",
                            "origen": "radon",
                        }
                    )
    except Exception as e:
        logger.warning("radon fallo: %s", e)
    return hallazgos


# ---------------------------------------------------------------------------
# bandit (seguridad)
# ---------------------------------------------------------------------------

def _ejecutar_bandit(ruta_archivo: str) -> list:
    hallazgos = []
    if not HABILITAR_BANDIT or not _herramienta_disponible("bandit"):
        return hallazgos
    try:
        resultado = _ejecutar_comando(
            [sys.executable, "-m", "bandit", "-f", "json", "-q", ruta_archivo],
            timeout=120,
        )
        salida = resultado.stdout.strip()
        if not salida:
            return hallazgos
        datos = json.loads(salida)
        for item in datos.get("results", []):
            severidad_map = {"HIGH": "alta", "MEDIUM": "media", "LOW": "baja"}
            hallazgos.append(
                {
                    "categoria": "error",
                    "linea": item.get("line_number", 0),
                    "descripcion": f"[bandit] {item.get('issue_text', '')} ({item.get('test_id', '')})",
                    "severidad": severidad_map.get(item.get("issue_severity", "LOW"), "baja"),
                    "origen": "bandit",
                }
            )
    except Exception as e:
        logger.warning("bandit fallo: %s", e)
    return hallazgos


# ---------------------------------------------------------------------------
# mypy (tipos)
# ---------------------------------------------------------------------------

def _ejecutar_mypy(ruta_archivo: str) -> list:
    hallazgos = []
    if not HABILITAR_MYPY or not _herramienta_disponible("mypy"):
        return hallazgos
    try:
        resultado = _ejecutar_comando(
            [sys.executable, "-m", "mypy", "--ignore-missing-imports", ruta_archivo],
            timeout=120,
        )
        for linea in resultado.stdout.strip().splitlines():
            if ":" not in linea:
                continue
            partes = linea.split(":", 2)
            if len(partes) < 3:
                continue
            num_linea_str, _, mensaje = partes
            try:
                num_linea = int(num_linea_str.strip())
            except ValueError:
                continue
            hallazgos.append(
                {
                    "categoria": "error",
                    "linea": num_linea,
                    "descripcion": f"[mypy] {mensaje.strip()}",
                    "severidad": "media",
                    "origen": "mypy",
                }
            )
    except Exception as e:
        logger.warning("mypy fallo: %s", e)
    return hallazgos


# ---------------------------------------------------------------------------
# AST: errores logicos, malas practicas, nombres, imports, globals, defaults
# ---------------------------------------------------------------------------

def _profundidad_anidamiento(nodo, nivel_actual=0) -> int:
    nodos_anidables = (ast.If, ast.For, ast.While, ast.Try, ast.With)
    profundidad_maxima = nivel_actual
    for hijo in ast.iter_child_nodes(nodo):
        if isinstance(hijo, nodos_anidables):
            profundidad_maxima = max(
                profundidad_maxima, _profundidad_anidamiento(hijo, nivel_actual + 1)
            )
        else:
            profundidad_maxima = max(
                profundidad_maxima, _profundidad_anidamiento(hijo, nivel_actual)
            )
    return profundidad_maxima


def _analizar_ast(codigo: str) -> list:
    hallazgos = []

    try:
        arbol = ast.parse(codigo)
    except SyntaxError as e:
        return [
            {
                "categoria": "error",
                "linea": e.lineno or 0,
                "descripcion": f"Error de sintaxis: {e.msg}",
                "severidad": "alta",
                "origen": "ast",
            }
        ]

    lineas_codigo = codigo.splitlines()

    class Visitante(ast.NodeVisitor):
        def __init__(self):
            self.vars_definidas = set()
            self.imports = []  # (nombre, alias, linea)
            self.nombres_usados = set()
            self.bloques_hash = defaultdict(list)  # hash -> [(linea_inicio, linea_fin, texto)]
            self.metodos_por_clase = defaultdict(list)
            self.clase_actual = None
            self.magic_numbers = defaultdict(list)  # valor -> [lineas]

        def visit_FunctionDef(self, nodo):
            self._revisar_funcion(nodo)
            self.generic_visit(nodo)

        def visit_AsyncFunctionDef(self, nodo):
            self._revisar_funcion(nodo)
            self.generic_visit(nodo)

        def _revisar_funcion(self, nodo):
            if hasattr(nodo, "end_lineno") and nodo.end_lineno:
                longitud = nodo.end_lineno - nodo.lineno + 1
                if longitud > UMBRAL_FUNCION_LARGA:
                    hallazgos.append(
                        {
                            "categoria": "mala_practica",
                            "linea": nodo.lineno,
                            "descripcion": (
                                f"Funcion '{nodo.name}' tiene {longitud} lineas "
                                f"(umbral: {UMBRAL_FUNCION_LARGA})"
                            ),
                            "severidad": "media",
                            "origen": "ast",
                        }
                    )

            num_parametros = len(nodo.args.args)
            if num_parametros > UMBRAL_MAX_PARAMETROS:
                hallazgos.append(
                    {
                        "categoria": "mala_practica",
                        "linea": nodo.lineno,
                        "descripcion": (
                            f"Funcion '{nodo.name}' tiene {num_parametros} parametros "
                            f"(umbral: {UMBRAL_MAX_PARAMETROS})"
                        ),
                        "severidad": "baja",
                        "origen": "ast",
                    }
                )

            tiene_docstring = ast.get_docstring(nodo) is not None
            if not tiene_docstring and not nodo.name.startswith("_"):
                hallazgos.append(
                    {
                        "categoria": "mala_practica",
                        "linea": nodo.lineno,
                        "descripcion": f"Funcion publica '{nodo.name}' sin docstring",
                        "severidad": "baja",
                        "origen": "ast",
                    }
                )

            profundidad = _profundidad_anidamiento(nodo)
            if profundidad > UMBRAL_ANIDAMIENTO:
                hallazgos.append(
                    {
                        "categoria": "mala_practica",
                        "linea": nodo.lineno,
                        "descripcion": (
                            f"Funcion '{nodo.name}' tiene anidamiento de {profundidad} niveles "
                            f"(umbral: {UMBRAL_ANIDAMIENTO})"
                        ),
                        "severidad": "media",
                        "origen": "ast",
                    }
                )

            # Parametros mutables por defecto
            for default in nodo.args.defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    hallazgos.append(
                        {
                            "categoria": "mala_practica",
                            "linea": nodo.lineno,
                            "descripcion": (
                                f"Funcion '{nodo.name}' usa valor mutable como parametro por defecto"
                            ),
                            "severidad": "alta",
                            "origen": "ast",
                        }
                    )

        def visit_ClassDef(self, nodo):
            self.clase_actual = nodo.name
            metodos = [
                m.name for m in nodo.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            self.metodos_por_clase[nodo.name] = metodos
            self.generic_visit(nodo)
            self.clase_actual = None

        def visit_ExceptHandler(self, nodo):
            if nodo.type is None:
                hallazgos.append(
                    {
                        "categoria": "mala_practica",
                        "linea": nodo.lineno,
                        "descripcion": "Uso de 'except:' sin tipo especifico",
                        "severidad": "media",
                        "origen": "ast",
                    }
                )
            self.generic_visit(nodo)

        def visit_Name(self, nodo):
            if isinstance(nodo.ctx, ast.Store):
                self.vars_definidas.add(nodo.id)
                if len(nodo.id) < UMBRAL_LONGITUD_NOMBRE_MIN and nodo.id not in ("_", "i", "j"):
                    hallazgos.append(
                        {
                            "categoria": "mala_practica",
                            "linea": nodo.lineno,
                            "descripcion": f"Nombre de variable muy corto: '{nodo.id}'",
                            "severidad": "baja",
                            "origen": "ast",
                        }
                    )
                if nodo.id in NOMBRES_POCO_CLAROS:
                    hallazgos.append(
                        {
                            "categoria": "mala_practica",
                            "linea": nodo.lineno,
                            "descripcion": f"Nombre de variable poco claro: '{nodo.id}'",
                            "severidad": "baja",
                            "origen": "ast",
                        }
                    )
            elif isinstance(nodo.ctx, ast.Load):
                self.nombres_usados.add(nodo.id)
                if nodo.id not in self.vars_definidas:
                    hallazgos.append(
                        {
                            "categoria": "error",
                            "linea": nodo.lineno,
                            "descripcion": f"Variable usada antes de ser definida: '{nodo.id}'",
                            "severidad": "alta",
                            "origen": "ast",
                        }
                    )
            self.generic_visit(nodo)

        def visit_Import(self, nodo):
            for alias in nodo.names:
                self.imports.append((alias.name, alias.asname, nodo.lineno))
            self.generic_visit(nodo)

        def visit_ImportFrom(self, nodo):
            for alias in nodo.names:
                self.imports.append((alias.name, alias.asname, nodo.lineno))
            self.generic_visit(nodo)

        def visit_Global(self, nodo):
            for nombre in nodo.names:
                hallazgos.append(
                    {
                        "categoria": "mala_practica",
                        "linea": nodo.lineno,
                        "descripcion": f"Uso de variable global: '{nombre}'",
                        "severidad": "media",
                        "origen": "ast",
                    }
                )
            self.generic_visit(nodo)

        def visit_BinOp(self, nodo):
            # Deteccion de division por cero literal
            if isinstance(nodo.op, ast.Div):
                if isinstance(nodo.right, ast.Constant) and nodo.right.value == 0:
                    hallazgos.append(
                        {
                            "categoria": "error",
                            "linea": nodo.lineno,
                            "descripcion": "Division por cero literal detectada",
                            "severidad": "alta",
                            "origen": "ast",
                        }
                    )
            self.generic_visit(nodo)

        def visit_Constant(self, nodo):
            # Magic numbers: literales numericos repetidos
            if isinstance(nodo.value, (int, float)) and not isinstance(nodo.value, bool):
                if nodo.value not in (0, 1):
                    self.magic_numbers[nodo.value].append(nodo.lineno)
            self.generic_visit(nodo)

    visitante = Visitante()
    visitante.visit(arbol)

    # Imports no usados
    class ImportCollector(ast.NodeVisitor):
        def __init__(self):
            self.imports = []
        def visit_Import(self, nodo):
            for alias in nodo.names:
                self.imports.append((alias.name, alias.asname, nodo.lineno))
            self.generic_visit(nodo)
        def visit_ImportFrom(self, nodo):
            for alias in nodo.names:
                self.imports.append((alias.name, alias.asname, nodo.lineno))
            self.generic_visit(nodo)

    collector = ImportCollector()
    collector.visit(arbol)

    for nombre, alias, linea in collector.imports:
        nombre_base = nombre.split(".")[0]
        ref = alias if alias else nombre_base
        if ref not in visitante.nombres_usados:
            hallazgos.append(
                {
                    "categoria": "mala_practica",
                    "linea": linea,
                    "descripcion": f"Import no utilizado: '{nombre}'",
                    "severidad": "baja",
                    "origen": "ast",
                }
            )

    # Magic numbers repetidos
    class MagicCollector(ast.NodeVisitor):
        def __init__(self):
            self.numeros = defaultdict(list)
        def visit_Constant(self, nodo):
            if isinstance(nodo.value, (int, float)) and not isinstance(nodo.value, bool):
                if nodo.value not in (0, 1):
                    self.numeros[nodo.value].append(nodo.lineno)
            self.generic_visit(nodo)

    mc = MagicCollector()
    mc.visit(arbol)
    for valor, lineas in mc.numeros.items():
        if len(lineas) >= UMBRAL_MAGIC_NUMBER_LINEAS:
            hallazgos.append(
                {
                    "categoria": "mala_practica",
                    "linea": min(lineas),
                    "descripcion": (
                        f"Magic number {valor} repetido {len(lineas)} veces. "
                        "Considere usar una constante con nombre."
                    ),
                    "severidad": "baja",
                    "origen": "ast",
                }
            )

    # Clases con demasiados metodos
    class ClassCollector(ast.NodeVisitor):
        def __init__(self):
            self.clases = {}
        def visit_ClassDef(self, nodo):
            metodos = [
                m.name for m in nodo.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            self.clases[nodo.name] = (nodo.lineno, metodos)
            self.generic_visit(nodo)

    cc = ClassCollector()
    cc.visit(arbol)
    for nombre_clase, (linea, metodos) in cc.clases.items():
        if len(metodos) > UMBRAL_METODOS_MAX_CLASE:
            hallazgos.append(
                {
                    "categoria": "mala_practica",
                    "linea": linea,
                    "descripcion": (
                        f"Clase '{nombre_clase}' tiene {len(metodos)} metodos "
                        f"(umbral: {UMBRAL_METODOS_MAX_CLASE})"
                    ),
                    "severidad": "media",
                    "origen": "ast",
                }
            )

    # Deteccion de bloques de codigo duplicados (>= UMBRAL_DUPLICADOS_MIN_LINEAS lineas)
    lineas_limpias = [l for l in lineas_codigo if l.strip()]
    bloques_por_hash = defaultdict(list)
    for i in range(len(lineas_limpias) - UMBRAL_DUPLICADOS_MIN_LINEAS + 1):
        bloque = "\n".join(lineas_limpias[i:i + UMBRAL_DUPLICADOS_MIN_LINEAS])
        h = hashlib.md5(bloque.encode("utf-8")).hexdigest()
        bloques_por_hash[h].append(i + 1)

    for h, inicios in bloques_por_hash.items():
        if len(inicios) > 1:
            hallazgos.append(
                {
                    "categoria": "mala_practica",
                    "linea": min(inicios),
                    "descripcion": (
                        f"Bloque de {UMBRAL_DUPLICADOS_MIN_LINEAS} lineas duplicado en "
                        f"lineas {inicios}"
                    ),
                    "severidad": "media",
                    "origen": "ast",
                }
            )

    return hallazgos


# ---------------------------------------------------------------------------
# Orquestador principal
# ---------------------------------------------------------------------------

def analizar_estatico(codigo: str) -> list:
    """Ejecuta todas las herramientas estáticas y devuelve hallazgos normalizados."""
    hallazgos = []

    hallazgos.extend(_analizar_ast(codigo))

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(codigo)
        ruta_temporal = f.name

    try:
        hallazgos.extend(_ejecutar_pylint(ruta_temporal))
        hallazgos.extend(_ejecutar_flake8(ruta_temporal))
        hallazgos.extend(_ejecutar_radon(ruta_temporal))
        hallazgos.extend(_ejecutar_bandit(ruta_temporal))
        hallazgos.extend(_ejecutar_mypy(ruta_temporal))
    finally:
        os.unlink(ruta_temporal)

    return hallazgos
