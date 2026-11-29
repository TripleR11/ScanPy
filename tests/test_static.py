import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.static_analysis import analizar_estatico
from src.ai_indicators import calcular_indicadores_ia


def test_detecta_except_desnudo():
    codigo = "try:\n    x = 1 / 0\nexcept:\n    pass\n"
    hallazgos = analizar_estatico(codigo)
    assert any("except" in h["descripcion"].lower() for h in hallazgos)


def test_detecta_nombre_poco_claro():
    codigo = "def f():\n    temp = 1\n    return temp\n"
    hallazgos = analizar_estatico(codigo)
    assert any("temp" in h["descripcion"] for h in hallazgos)


def test_detecta_error_sintaxis():
    codigo = "def f(:\n    pass\n"
    hallazgos = analizar_estatico(codigo)
    assert any(h["categoria"] == "error" for h in hallazgos)


def test_indicadores_ia_no_falla_con_codigo_vacio_valido():
    codigo = "x = 1\n"
    resultado = calcular_indicadores_ia(codigo)
    assert "puntaje" in resultado
    assert "indicadores" in resultado


def test_indicadores_ia_detecta_estructura_main():
    codigo = (
        "def main():\n"
        "    pass\n\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    resultado = calcular_indicadores_ia(codigo)
    assert resultado["puntaje"] > 0


if __name__ == "__main__":
    test_detecta_except_desnudo()
    test_detecta_nombre_poco_claro()
    test_detecta_error_sintaxis()
    test_indicadores_ia_no_falla_con_codigo_vacio_valido()
    test_indicadores_ia_detecta_estructura_main()
    print("Todas las pruebas pasaron.")
