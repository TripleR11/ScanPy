"""Gestor sencillo de tareas pendientes."""


def nueva_lista():
    return []


def agregar_tarea(lista, texto, prioridad="normal"):
    if not texto.strip():
        print("no puede estar vacio")
        return lista
    tarea = {"texto": texto, "hecha": False, "prioridad": prioridad}
    lista.append(tarea)
    return lista


def marcar_hecha(lista, indice):
    if indice < 0 or indice >= len(lista):
        return False
    lista[indice]["hecha"] = True
    return True


def filtrar_pendientes(lista):
    pendientes = []
    for t in lista:
        if not t["hecha"]:
            pendientes.append(t)
    return pendientes


def imprimir_lista(lista):
    for i, t in enumerate(lista):
        estado = "x" if t["hecha"] else " "
        print(f"[{estado}] {i}: {t['texto']} ({t['prioridad']})")


if __name__ == "__main__":
    tareas = nueva_lista()
    tareas = agregar_tarea(tareas, "comprar pan")
    tareas = agregar_tarea(tareas, "pagar luz", prioridad="alta")
    marcar_hecha(tareas, 0)
    imprimir_lista(tareas)
    print("pendientes:", len(filtrar_pendientes(tareas)))
