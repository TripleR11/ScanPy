"""Conexión con el modelo local vía Ollama."""

import json
import requests

from config import OLLAMA_URL, MODELO


class OllamaNoDisponibleError(Exception):
    pass


class RespuestaInvalidaError(Exception):
    pass


def consultar_llm(prompt_sistema: str, prompt_usuario: str, reintentos: int = 1) -> dict:
    payload = {
        "model": MODELO,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1},
        "messages": [
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": prompt_usuario},
        ],
    }

    try:
        respuesta = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300)
        respuesta.raise_for_status()
    except requests.exceptions.ConnectionError as e:
        raise OllamaNoDisponibleError(
            "No se pudo conectar con Ollama. Verifica que esté encendido "
            f"(ollama serve) y escuchando en {OLLAMA_URL}."
        ) from e
    except requests.exceptions.Timeout as e:
        raise OllamaNoDisponibleError(
            "Ollama tardó demasiado en responder. Intenta con un código más corto "
            "o un modelo más liviano."
        ) from e

    contenido = respuesta.json()["message"]["content"]

    try:
        return json.loads(contenido)
    except json.JSONDecodeError:
        if reintentos > 0:
            return consultar_llm(prompt_sistema, prompt_usuario, reintentos=reintentos - 1)
        raise RespuestaInvalidaError(
            f"El modelo devolvió un JSON inválido tras los reintentos: {contenido[:300]}"
        )
