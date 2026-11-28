from pymongo import UpdateOne
from pymongo.collation import Collation
from pymongo.errors import ConfigurationError, InvalidURI, PyMongoError, ServerSelectionTimeoutError

from conexion import ConfiguracionError, comprobar_conexion, crear_cliente
from datos import TORNEOS

MENU = """
1. Comprobar conexion
2. Insertar datos
3. Mostrar todo
4. Buscar por deporte
0. Salir
"""

BUSQUEDA_ES = Collation(locale="es", strength=1)


def insertar_torneos(coleccion):
    # para evitar repeitir r el mismo torneo en la misma fecha.
    coleccion.create_index([("nombre", 1), ("fecha_inicio", 1)], unique=True)
    operaciones = [
        UpdateOne(
            {"nombre": torneo["nombre"], "fecha_inicio": torneo["fecha_inicio"]},
            {"$setOnInsert": torneo},
            upsert=True,
            collation=BUSQUEDA_ES,
        )
        for torneo in TORNEOS
    ]
    resultado = coleccion.bulk_write(operaciones)
    print(f"Registros insertados: {resultado.upserted_count}")


def mostrar_torneos(coleccion, filtro):
    with coleccion.find(filtro, collation=BUSQUEDA_ES).sort(
        [("fecha_inicio", 1), ("nombre", 1)]
    ) as torneos:
        encontrados = False
        for torneo in torneos:
            encontrados = True
            print(
                f"\n{torneo['nombre']}\n"
                f"  Deporte: {torneo['deporte']}\n"
                f"  Sede: {torneo['sede']}\n"
                f"  Fecha de inicio: {torneo['fecha_inicio']}\n"
                f"  Equipos participantes: {torneo['equipos_participantes']}\n"
                f"  Estado: {torneo['estado']}\n"
                f"  Premio: ${torneo['premio']:,.2f} MXN"
            )
        if not encontrados:
            print("No se encontraron torneos.")


def ejecutar_opcion(opcion, filtro):
    try:
        with crear_cliente() as cliente:
            coleccion = cliente["torneos_deportivos"]["torneos"]
            if opcion == "1":
                comprobar_conexion(cliente)
                print("Conexion exitosa con MongoDB Atlas.")
            elif opcion == "2":
                insertar_torneos(coleccion)
            else:
                mostrar_torneos(coleccion, filtro)
    except ConfiguracionError as error:
        print(error)
    except (ConfigurationError, InvalidURI):
        print("No se pudo configurar la conexion. Revisa la URI y el DNS del cluster.")
    except ServerSelectionTimeoutError:
        print("Atlas no respondio a tiempo. Revisa la red y la lista de IP permitidas.")
    except PyMongoError:
        print("MongoDB no pudo completar la operacion. Revisa el acceso del usuario y el cluster.")


def main():
    try:
        while True:
            print(MENU)
            opcion = input("Elige una opcion: ").strip()
            if opcion == "0":
                break
            if opcion not in ("1", "2", "3", "4"):
                print("Opcion invalida.")
                continue

            filtro = {}
            if opcion == "4":
                valor = input("Deporte (ej. futbol): ").strip()
                if not valor:
                    print("Escribe un valor para buscar.")
                    continue
                filtro["deporte"] = valor

            ejecutar_opcion(opcion, filtro)
    except (EOFError, KeyboardInterrupt):
        print()
    print("Hasta luego.")


if __name__ == "__main__":
    main()
