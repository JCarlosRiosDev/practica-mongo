from datetime import date
from urllib.parse import quote, urlsplit

import flet as ft
import httpx

FONDO = "#0B1220"
PANEL = "#17243A"
LIMA = "#BEF264"
SUAVE = "#B8C5D6"
ERROR = "#FFB4B0"
ESTADOS = ("programado", "en curso", "finalizado")
CAMPOS = {
    "nombre": "Nombre",
    "deporte": "Deporte",
    "sede": "Sede",
    "fecha_inicio": "Inicio (AAAA-MM-DD)",
    "fecha_fin": "Fin (AAAA-MM-DD)",
    "equipos_participantes": "Equipos",
    "premio": "Premio en MXN",
}


class ErrorAPI(Exception):
    pass


async def pedir(base, metodo, ruta, **opciones):
    try:
        async with httpx.AsyncClient(base_url=base, timeout=15, trust_env=False) as cliente:
            respuesta = await cliente.request(metodo, ruta, **opciones)
        respuesta.raise_for_status()
        return None if respuesta.status_code == 204 else respuesta.json()
    except httpx.HTTPStatusError as error:
        mensajes = {
            404: "No se encontró el torneo o la ruta solicitada.",
            401: "Usuario o contraseña incorrectos, o la sesión expiró.",
            409: "El usuario o el torneo ya existe.",
            422: "Revisa los datos del formulario.",
            503: "La API no pudo consultar MongoDB Atlas.",
        }
        raise ErrorAPI(mensajes.get(error.response.status_code, "La API devolvió un error.")) from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError):
        raise ErrorAPI("Comprueba la IP de la computadora y que el celular esté en la misma red.") from None


def titulo(valor, size=28):
    return ft.Text(valor, size=size, weight=ft.FontWeight.BOLD)


def accion(etiqueta, ejecutar, icono=None):
    return ft.Button(etiqueta, on_click=ejecutar, icon=icono, bgcolor=LIMA, color=FONDO)


def panel(controles):
    return ft.Container(
        bgcolor=PANEL, border_radius=16, padding=16,
        content=ft.Column(controles, spacing=12),
    )


async def main(page: ft.Page):
    page.title = "Cancha"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(color_scheme_seed=LIMA)
    page.bgcolor = FONDO
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    base = ""
    token = ""

    nombre = ft.TextField(label="Usuario", max_length=32)
    contrasena = ft.TextField(label="Contraseña", password=True, can_reveal_password=True, max_length=128)
    url = ft.TextField(label="Dirección de la API", hint_text="http://192.168.1.20:8000")
    deporte = ft.TextField(label="Buscar por deporte", hint_text="Ej. futbol")
    campo_id = ft.TextField(label="ID del torneo", max_length=24)
    aviso_id = ft.Text(color=ERROR)
    resultados = ft.Column(spacing=12)
    aviso = ft.Text(color=ERROR)

    def mostrar(*controles):
        page.controls = list(controles)
        page.update()

    def inicio(evento=None):
        nonlocal token
        token = ""
        contrasena.value = ""
        aviso.value = ""
        mostrar(
            ft.Icon(ft.Icons.EMOJI_EVENTS_OUTLINED, size=48, color=LIMA),
            titulo("Cancha", 36),
            ft.Text("Torneos deportivos", color=SUAVE, size=18),
            panel([
                titulo("Inicio de sesión", 22),
                nombre, contrasena, url, acceso, registro, aviso,
            ]),
        )

    async def autenticar(crear=False):
        nonlocal base, token
        direccion = (url.value or "").strip().rstrip("/")
        try:
            partes = urlsplit(direccion)
            if (partes.scheme not in ("http", "https") or not partes.hostname
                    or partes.username is not None or partes.password is not None
                    or partes.path or partes.query or partes.fragment):
                raise ValueError
            _ = partes.port
        except ValueError:
            aviso.value = "Escribe una URL como http://192.168.1.20:8000."
            page.update()
            return
        usuario = (nombre.value or "").strip()
        clave = contrasena.value or ""
        if len(usuario) < 3 or len(clave) < 8:
            aviso.value = "Usa un usuario de al menos 3 caracteres y una contraseña de al menos 8."
            page.update()
            return

        acceso.disabled = registro.disabled = True
        aviso.value = "Conectando…"
        page.update()
        datos = {"usuario": usuario, "contrasena": clave}
        try:
            await pedir(direccion, "GET", "/salud")
            if crear:
                await pedir(direccion, "POST", "/auth/registro", json=datos)
            sesion = await pedir(direccion, "POST", "/auth/login", json=datos)
        except ErrorAPI as error:
            aviso.value = str(error)
            return
        finally:
            acceso.disabled = registro.disabled = False
            page.update()

        base = direccion
        token = sesion["token"]
        nombre.value = sesion["usuario"]
        contrasena.value = ""
        await listado()

    async def entrar(evento):
        await autenticar()

    async def crear_cuenta(evento):
        await autenticar(crear=True)

    async def pedir_torneo(metodo, ruta, **opciones):
        return await pedir(base, metodo, "/movil" + ruta,
                           headers={"Authorization": f"Bearer {token}"}, **opciones)

    async def buscar_id(evento):
        valor = (campo_id.value or "").strip()
        if len(valor) != 24 or any(c not in "0123456789abcdefABCDEF" for c in valor):
            aviso_id.value = "Escribe un ID de MongoDB de 24 caracteres hexadecimales."
            page.update()
            return
        aviso_id.value = ""
        await detalle(valor)

    async def listado(evento=None):
        resultados.controls = [ft.Text("Cargando torneos…", color=SUAVE)]
        mostrar(
            ft.Row([titulo("Cancha"), ft.TextButton("Salir", on_click=inicio)],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Text(f"Hola, {nombre.value.strip()}", color=SUAVE),
            titulo("Torneos"),
            deporte,
            ft.Row([ft.OutlinedButton("Buscar", on_click=listado),
                    accion("Nuevo torneo", formulario, ft.Icons.ADD)], wrap=True),
            campo_id,
            ft.OutlinedButton("Buscar por ID", on_click=buscar_id),
            aviso_id,
            resultados,
        )
        filtro = (deporte.value or "").strip()
        try:
            torneos = await pedir_torneo("GET", "/torneos", params={"deporte": filtro} if filtro else {})
        except ErrorAPI as error:
            resultados.controls = [ft.Text(str(error), color=ERROR)]
        else:
            resultados.controls = [tarjeta(torneo) for torneo in torneos] or [
                ft.Text("No se encontraron torneos.", color=SUAVE)
            ]
        if resultados in page.controls:
            page.update()

    def tarjeta(torneo):
        async def abrir(evento):
            await detalle(torneo["id"])

        return panel([
            ft.Text(f'{torneo["deporte"]} · {torneo["estado"]}', color=LIMA),
            titulo(torneo["nombre"], 22),
            ft.Text(f'{torneo["fecha_inicio"]} · {torneo["sede"]}', color=SUAVE),
            ft.TextButton("Ver detalle", on_click=abrir),
        ])

    async def detalle(torneo_id):
        volver = ft.TextButton("Volver a torneos", on_click=listado)
        mostrar(volver, ft.Text("Cargando detalle…"))
        try:
            torneo = await pedir_torneo("GET", f"/torneos/{quote(torneo_id, safe='')}")
        except ErrorAPI as error:
            mostrar(volver, ft.Text(str(error), color=ERROR))
            return
        def editar(evento):
            formulario(evento, torneo)

        def borrar(evento):
            confirmar_eliminacion(torneo)

        mostrar(
            volver, titulo(torneo["nombre"]),
            panel([
                ft.Text(f'{torneo["deporte"]} · {torneo["estado"]}', color=LIMA),
                ft.Text(f'Sede: {torneo["sede"]}'),
                ft.Text(f'Fechas: {torneo["fecha_inicio"]} al {torneo["fecha_fin"]}'),
                ft.Text(f'Equipos: {torneo["equipos_participantes"]}'),
                ft.Text(f'Premio: ${torneo["premio"]:,} MXN'),
                ft.TextField(label="ID", value=torneo["id"], read_only=True),
                ft.Row([
                    ft.OutlinedButton("Editar", on_click=editar),
                    ft.TextButton("Eliminar", on_click=borrar),
                ], wrap=True),
            ]),
        )

    def confirmar_eliminacion(torneo):
        ruta = f"/torneos/{quote(torneo['id'], safe='')}"
        mensaje = ft.Text(color=ERROR)

        async def volver(evento):
            await detalle(torneo["id"])

        async def eliminar(evento):
            confirmar.disabled = cancelar.disabled = True
            page.update()
            try:
                await pedir_torneo("DELETE", ruta)
            except ErrorAPI as error:
                mensaje.value = str(error)
                confirmar.disabled = cancelar.disabled = False
                page.update()
                return
            if campo_id.value == torneo["id"]:
                campo_id.value = ""
            await listado()

        confirmar = ft.Button("Sí, eliminar", bgcolor=ERROR, color=FONDO, on_click=eliminar)
        cancelar = ft.TextButton("Cancelar", on_click=volver)
        mostrar(titulo("Eliminar torneo"), panel([
            ft.Text(f'¿Quieres eliminar «{torneo["nombre"]}»?'), mensaje, confirmar, cancelar,
        ]))

    def formulario(evento, torneo=None):
        valores = torneo or {"premio": 0}
        campos = {
            clave: ft.TextField(label=etiqueta, value=str(valores.get(clave, "")))
            for clave, etiqueta in CAMPOS.items()
        }
        estado = ft.Dropdown(
            label="Estado", value=valores.get("estado", ESTADOS[0]),
            options=[ft.dropdown.Option(valor, text=valor.capitalize()) for valor in ESTADOS],
        )
        mensaje = ft.Text(color=ERROR)

        async def volver(evento):
            if torneo:
                await detalle(torneo["id"])
            else:
                await listado()

        cancelar = ft.TextButton("Cancelar", on_click=volver)

        async def guardar(evento):
            datos = {clave: (campo.value or "").strip() for clave, campo in campos.items()}
            try:
                for clave in ("fecha_inicio", "fecha_fin"):
                    datos[clave] = date.fromisoformat(datos[clave]).isoformat()
                for clave in ("equipos_participantes", "premio"):
                    datos[clave] = int(datos[clave])
            except ValueError:
                mensaje.value = "Revisa las fechas y escribe números enteros para equipos y premio."
                page.update()
                return
            if (not all(datos[c] for c in ("nombre", "deporte", "sede"))
                    or datos["fecha_fin"] < datos["fecha_inicio"]
                    or datos["equipos_participantes"] < 1 or datos["premio"] < 0):
                mensaje.value = "Completa los campos y revisa las fechas, los equipos y el premio."
                page.update()
                return
            datos["estado"] = estado.value
            boton.disabled = cancelar.disabled = True
            mensaje.value = ""
            page.update()
            try:
                if torneo:
                    ruta = f"/torneos/{quote(torneo['id'], safe='')}"
                    guardado = await pedir_torneo("PUT", ruta, json=datos)
                else:
                    guardado = await pedir_torneo("POST", "/torneos", json=datos)
            except ErrorAPI as error:
                mensaje.value = str(error)
                boton.disabled = cancelar.disabled = False
                page.update()
                return
            await detalle(guardado["id"])

        boton = accion("Guardar torneo", guardar, ft.Icons.CHECK)
        mostrar(titulo("Editar torneo" if torneo else "Nuevo torneo"),
                panel([*campos.values(), estado, mensaje, boton, cancelar]))

    acceso = accion("Entrar", entrar)
    registro = ft.OutlinedButton("Crear cuenta", on_click=crear_cuenta)
    deporte.on_submit = listado
    campo_id.on_submit = buscar_id
    inicio()


if __name__ == "__main__":
    ft.run(main)
