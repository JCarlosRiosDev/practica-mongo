import os # permite leer variables de entorno
from pathlib import Path #permite localizar archivos, en este caso el archivo

from dotenv import load_dotenv
from pymongo import MongoClient #premite crear una conexion con mongo


class ConfiguracionError(Exception):
    pass


def crear_cliente():
    load_dotenv(Path(__file__).with_name(".env"), interpolate=False) # leer srchivo
    uri = os.getenv("MONGODB_URI", "").strip() # obtener direccion de conexion
    if not uri:
        raise ConfiguracionError("verifica MONGODB_URI en el archivo .env.")
    if not uri.startswith(("mongodb+srv://", "mongodb://")):
        raise ConfiguracionError("MONGODB_URI debe ser una cadena")
    try:
        return MongoClient(
            uri,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            timeoutMS=10000,
        )
    except ValueError:
        raise ConfiguracionError("revisa el formato de MONGODB_URI en .env.") from None

#verificar si mongo responde
def comprobar_conexion(cliente):
    cliente.admin.command("ping")
