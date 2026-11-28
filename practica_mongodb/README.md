# Práctica 2 — API REST de torneos

La [Práctica 3 — Cancha móvil](movil/README.md) incluye la app de Android y los pasos para conectarla a esta API.

API en Python con FastAPI y PyMongo. Usa la colección `torneos_deportivos.torneos` de MongoDB Atlas, la misma de la práctica 1. Cada torneo contiene nombre, deporte, sede, fechas, equipos, estado y premio.

## Ejecutar

En la carpeta `practica_mongodb`:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn api:app --reload
```

Para un entorno nuevo, crea primero el entorno con `python3 -m venv .venv`. Reutiliza el archivo `.env` de la práctica 1. Si falta, copia `.env.example` a `.env` y guarda en `MONGODB_URI` la cadena de Atlas. El usuario de base de datos requiere acceso de lectura y escritura y tu IP debe estar permitida en Atlas.

Si la colección aún está vacía, ejecuta `python main.py` y usa la opción **2** para cargar los diez ejemplos de `datos.py`.

## Desplegar la API en Render

Crea un **Web Service** desde el repositorio de GitHub y selecciona la rama `main`. Configura estos valores. [Guía de FastAPI en Render](https://render.com/docs/deploy-fastapi)

| Campo | Valor |
| --- | --- |
| Runtime | Python 3 |
| Root Directory | `practica_mongodb` |
| Build Command | `pip install -r requirements-api.txt` |
| Start Command | `uvicorn api:app --host 0.0.0.0 --port $PORT` |
| Variable de entorno | `MONGODB_URI` con la cadena de Atlas |

En Render, copia los rangos de **Connect → Outbound** y autorízalos en **IP Access List** de Atlas. Una vez desplegada la API, comprueba `/salud` y prueba el listado en `/docs`. En Cancha móvil, escribe la URL HTTPS del servicio sin agregar `/docs`. [Rangos de salida de Render](https://render.com/docs/outbound-ip-addresses)

## Interfaz web

Deja FastAPI en ejecución. En otra terminal, desde `practica_mongodb`, ejecuta:

```bash
.venv/bin/python interfaz.py
```

Abre `http://127.0.0.1:8550`. Puedes buscar por deporte, crear torneos y editar o eliminar los que aparecen en las tarjetas. Flet llama a la API por HTTP. Si FastAPI usa otra dirección, configura la variable de entorno `TORNEOS_API_URL` al iniciar la interfaz. Si el listado falla, abre `http://127.0.0.1:8000/salud` para comprobar la conexión con Atlas. [Modo web de Flet](https://flet.dev/docs/publish/web/dynamic-website/)

## Endpoints

Abre `http://127.0.0.1:8000/docs` para probar las rutas con Swagger UI. [Documentación de FastAPI](https://fastapi.tiangolo.com/)

| Método y ruta | Acción | Éxito |
| --- | --- | --- |
| `GET /salud` | Comprueba la conexión con Atlas | 200 |
| `GET /torneos` | Lista los torneos | 200 |
| `GET /torneos?deporte=futbol` | Filtra por deporte sin distinguir mayúsculas ni acentos | 200 |
| `GET /torneos/{torneo_id}` | Consulta un torneo por su ID | 200 |
| `POST /torneos` | Crea un torneo | 201 |
| `PUT /torneos/{torneo_id}` | Reemplaza los datos del torneo y conserva su ID | 200 |
| `DELETE /torneos/{torneo_id}` | Elimina el torneo | 204 |

Usa el mismo formato de cuerpo para POST y PUT:

```json
{
  "nombre": "copa de prueba",
  "deporte": "futbol",
  "sede": "leon, guanajuato",
  "fecha_inicio": "2026-12-01",
  "fecha_fin": "2026-12-03",
  "equipos_participantes": 8,
  "estado": "programado",
  "premio": 5000
}
```

Las fechas usan `AAAA-MM-DD` y la fecha final debe ser igual o posterior a la inicial. Los equipos deben ser un entero positivo y el premio un entero no negativo en pesos. Los estados permitidos son `programado`, `en curso` y `finalizado`. Los datos o identificadores inválidos devuelven 422, los torneos inexistentes devuelven 404 y una falla de MongoDB puede devolver 503.

## Pruebas y evidencias para Teams

Con la API en ejecución, abre otra terminal en el proyecto y ejecuta `.venv/bin/python probar_api.py`. El script prueba la conexión, el listado, el filtro, la validación y el CRUD completo. Crea un registro temporal y lo elimina al terminar.

Para entregar, captura la colección con al menos diez registros en Atlas, los endpoints en Swagger UI y los resultados de las pruebas. Incluye el código de `api.py`, `conexion.py`, `datos.py` y `probar_api.py`. Guarda las credenciales solo en `.env`.
