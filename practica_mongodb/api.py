from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from hashlib import pbkdf2_hmac, sha256
from hmac import compare_digest
from secrets import token_bytes, token_urlsafe
from typing import Annotated, Literal

from bson import ObjectId
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pymongo import ReturnDocument
from pymongo.collation import Collation
from pymongo.errors import DuplicateKeyError, PyMongoError

from conexion import ConfiguracionError, comprobar_conexion, crear_cliente

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
BUSQUEDA_ES = Collation(locale="es", strength=1)


class Torneo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: Texto
    deporte: Texto
    sede: Texto
    fecha_inicio: date
    fecha_fin: date
    equipos_participantes: int = Field(strict=True, gt=0, le=2**63 - 1)
    estado: Literal["programado", "en curso", "finalizado"]
    premio: int = Field(strict=True, ge=0, le=2**63 - 1)

    @model_validator(mode="after")
    def validar_fechas(self):
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("la fecha de fin debe ser igual o posterior a la de inicio")
        return self


class TorneoGuardado(Torneo):
    model_config = ConfigDict(extra="ignore")

    id: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        cliente = crear_cliente()
    except (ConfiguracionError, PyMongoError):
        raise RuntimeError("revisa MONGODB_URI y el acceso al cluster") from None

    with cliente:
        app.state.cliente = cliente
        yield


app = FastAPI(title="Torneos deportivos", version="1.0.0", lifespan=lifespan)


@app.exception_handler(PyMongoError)
async def error_mongo(request: Request, error: PyMongoError):
    if isinstance(error, DuplicateKeyError):
        return JSONResponse(status_code=409, content={"detail": "ya existe un torneo con ese nombre y fecha"})
    return JSONResponse(status_code=503, content={"detail": "no se pudo completar la operacion en mongo"})


def obtener_coleccion(request: Request):
    return request.app.state.cliente["torneos_deportivos"]["torneos"]


Coleccion = Annotated[object, Depends(obtener_coleccion)]


def validar_id(torneo_id: str):
    if not ObjectId.is_valid(torneo_id):
        raise HTTPException(status_code=422, detail="id de mongo invalido")
    return ObjectId(torneo_id)


def respuesta_torneo(documento):
    if documento is None:
        raise HTTPException(status_code=404, detail="torneo no encontrado")
    return {
        **documento,
        "id": str(documento["_id"]),
        "estado": documento["estado"].strip().lower(),
    }


@app.get("/salud", summary="Comprobar conexion con Atlas")
def salud(request: Request):
    comprobar_conexion(request.app.state.cliente)
    return {"estado": "ok"}


@app.get("/torneos", response_model=list[TorneoGuardado], summary="Listar torneos")
def listar(coleccion: Coleccion, deporte: Annotated[Texto | None, Query()] = None):
    filtro = {"deporte": deporte} if deporte else {}
    with coleccion.find(filtro, collation=BUSQUEDA_ES).sort([("fecha_inicio", 1), ("_id", 1)]) as cursor:
        return [respuesta_torneo(documento) for documento in cursor]


@app.get("/torneos/{torneo_id}", response_model=TorneoGuardado, summary="Consultar por id")
def consultar(torneo_id: str, coleccion: Coleccion):
    return respuesta_torneo(coleccion.find_one({"_id": validar_id(torneo_id)}))


@app.post("/torneos", response_model=TorneoGuardado, status_code=201, summary="Registrar torneo")
def registrar(torneo: Torneo, coleccion: Coleccion, response: Response):
    documento = torneo.model_dump(mode="json")
    resultado = coleccion.insert_one(documento)
    response.headers["Location"] = f"/torneos/{resultado.inserted_id}"
    return respuesta_torneo(documento)


@app.put("/torneos/{torneo_id}", response_model=TorneoGuardado, summary="Reemplazar torneo")
def modificar(torneo_id: str, torneo: Torneo, coleccion: Coleccion):
    documento = coleccion.find_one_and_replace(
        {"_id": validar_id(torneo_id)}, torneo.model_dump(mode="json"),
        return_document=ReturnDocument.AFTER,
    )
    return respuesta_torneo(documento)


@app.delete("/torneos/{torneo_id}", status_code=204, summary="Eliminar torneo")
def eliminar(torneo_id: str, coleccion: Coleccion):
    resultado = coleccion.delete_one({"_id": validar_id(torneo_id)})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail="torneo no encontrado")


class Credenciales(BaseModel):
    usuario: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    contrasena: str = Field(min_length=8, max_length=128)


def cuentas(request: Request):
    return request.app.state.cliente["torneos_deportivos"]["usuarios"]


def hash_contrasena(contrasena, sal):
    return pbkdf2_hmac("sha256", contrasena.encode(), sal, 600_000)


@app.post("/auth/registro", status_code=201)
def registrar_usuario(datos: Credenciales, request: Request):
    usuario = datos.usuario.lower()
    sal = token_bytes(16)
    try:
        cuentas(request).insert_one({
            "_id": usuario, "sal": sal, "hash": hash_contrasena(datos.contrasena, sal),
        })
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="El usuario ya existe.") from None
    return {"usuario": usuario}


@app.post("/auth/login")
def iniciar_sesion(datos: Credenciales, request: Request):
    usuario = datos.usuario.lower()
    cuenta = cuentas(request).find_one({"_id": usuario})
    if cuenta is None or not compare_digest(cuenta["hash"], hash_contrasena(datos.contrasena, cuenta["sal"])):
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos.")
    token = token_urlsafe(32)
    cuentas(request).update_one({"_id": usuario}, {"$set": {
        "token_hash": sha256(token.encode()).hexdigest(),
        "expira": datetime.now(timezone.utc) + timedelta(hours=8),
    }})
    return {"usuario": usuario, "token": token}


def sesion_movil(request: Request, acceso: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]):
    if acceso and cuentas(request).find_one({
        "token_hash": sha256(acceso.credentials.encode()).hexdigest(),
        "expira": {"$gt": datetime.now(timezone.utc)},
    }, {"_id": 1}):
        return
    raise HTTPException(status_code=401, detail="Inicia sesión para continuar.",
                        headers={"WWW-Authenticate": "Bearer"})


movil = APIRouter(prefix="/movil", tags=["Aplicación móvil"], dependencies=[Depends(sesion_movil)])
movil.add_api_route("/torneos", listar, methods=["GET"], response_model=list[TorneoGuardado])
movil.add_api_route("/torneos/{torneo_id}", consultar, methods=["GET"], response_model=TorneoGuardado)
movil.add_api_route("/torneos", registrar, methods=["POST"], response_model=TorneoGuardado, status_code=201)
movil.add_api_route("/torneos/{torneo_id}", modificar, methods=["PUT"], response_model=TorneoGuardado)
movil.add_api_route("/torneos/{torneo_id}", eliminar, methods=["DELETE"], status_code=204)
app.include_router(movil)
