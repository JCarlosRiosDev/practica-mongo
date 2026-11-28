import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

BASE_URL = "http://127.0.0.1:8000"


def pedir(metodo, ruta, esperado, datos=None):
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    solicitud = Request(
        BASE_URL + ruta, data=cuerpo, method=metodo,
        headers={"Content-Type": "application/json"},
    )
    try:
        respuesta = urlopen(solicitud, timeout=15)
    except HTTPError as error:
        respuesta = error

    with respuesta:
        contenido = respuesta.read()
        assert respuesta.code == esperado, f"{metodo} {ruta}: HTTP {respuesta.code}, esperado {esperado}"
        print(f"{metodo} {ruta} -> {respuesta.code}")
        return json.loads(contenido) if contenido else None


def main():
    pedir("GET", "/salud", 200)
    iniciales = pedir("GET", "/torneos", 200)
    assert len(iniciales) >= 10, "carga primero los 10 ejemplos de la practica 1"
    filtrar = pedir("GET", "/torneos?deporte=futbol", 200)
    assert filtrar and all(t["deporte"].strip().lower() in ("futbol", "fútbol") for t in filtrar)

    torneo = {
        "nombre": f"prueba crud {uuid4().hex}",
        "deporte": "futbol",
        "sede": "leon, guanajuato",
        "fecha_inicio": "2026-12-01",
        "fecha_fin": "2026-12-03",
        "equipos_participantes": 8,
        "estado": "programado",
        "premio": 5000,
    }
    pedir("POST", "/torneos", 422, {**torneo, "fecha_fin": "2026-11-30"})
    pedir("GET", "/torneos/id-invalido", 422)
    creado = pedir("POST", "/torneos", 201, torneo)
    ruta = f"/torneos/{creado['id']}"
    try:
        assert pedir("GET", ruta, 200) == creado
        torneo["premio"] = 7500
        actualizado = pedir("PUT", ruta, 200, torneo)
        assert actualizado == {**torneo, "id": creado["id"]}
        assert pedir("GET", ruta, 200) == actualizado
    finally:
        pedir("DELETE", ruta, 204)
    pedir("GET", ruta, 404)
    assert len(pedir("GET", "/torneos", 200)) == len(iniciales)
    print("CRUD, filtro y validaciones correctos")


if __name__ == "__main__":
    main()
