import os
from datetime import date

import flet as ft
import httpx

FONDO = "#0B1220"
PANEL = "#17243A"
CAMPO = "#101B2E"
BORDE = "#354761"
TEXTO = "#F8FAFC"
SUAVE = "#B8C5D6"
LIMA = "#BEF264"
AZUL = "#A6CEFF"
ERROR = "#FFB4B0"
PANEL_ERROR = "#482932"
API_URL = os.getenv("TORNEOS_API_URL", "http://127.0.0.1:8000").rstrip("/")

ESTADOS = {
    "programado": ("Programado", AZUL, "#213C60"),
    "en curso": ("En curso", "#A8EBB9", "#1C483D"),
    "finalizado": ("Finalizado", "#D3DEEB", "#39475C"),
}
ICONOS = {
    "futbol": ft.Icons.SPORTS_SOCCER,
    "fútbol": ft.Icons.SPORTS_SOCCER,
    "basquetbol": ft.Icons.SPORTS_BASKETBALL,
    "básquetbol": ft.Icons.SPORTS_BASKETBALL,
    "voleibol": ft.Icons.SPORTS_VOLLEYBALL,
    "beisbol": ft.Icons.SPORTS_BASEBALL,
    "béisbol": ft.Icons.SPORTS_BASEBALL,
    "tenis": ft.Icons.SPORTS_TENNIS,
    "natacion": ft.Icons.POOL,
    "natación": ft.Icons.POOL,
}


class ErrorAPI(Exception):
    pass


async def pedir(metodo, ruta, **opciones):
    try:
        async with httpx.AsyncClient(base_url=API_URL, timeout=15) as cliente:
            respuesta = await cliente.request(metodo, ruta, **opciones)
    except httpx.RequestError:
        raise ErrorAPI("No se pudo conectar con la API. Comprueba que FastAPI esté en ejecución.") from None

    if respuesta.is_error:
        detalle = respuesta.json().get("detail") if "application/json" in respuesta.headers.get("content-type", "") else None
        if isinstance(detalle, list):
            detalle = "Revisa los campos, las fechas y los valores numéricos."
        raise ErrorAPI(detalle or f"La API devolvió un error ({respuesta.status_code}).")
    return respuesta.json() if respuesta.status_code != 204 else None


def texto(valor, size=16, color=TEXTO, weight=None):
    return ft.Text(valor, size=size, color=color, weight=weight)


def boton_principal(etiqueta, accion, icono=None):
    return ft.Button(
        content=etiqueta, on_click=accion, icon=icono, bgcolor=LIMA, color=FONDO,
    )


def secundario(etiqueta, accion, icono=None, destacado=False):
    estilo = ft.ButtonStyle(color=AZUL if destacado else SUAVE)
    if destacado:
        return ft.OutlinedButton(etiqueta, on_click=accion, icon=icono, style=estilo)
    return ft.TextButton(etiqueta, on_click=accion, icon=icono, style=estilo)


def detalle(icono, valor):
    return ft.Row([
        ft.Icon(icono, size=17, color=AZUL),
        ft.Container(expand=True, content=texto(valor, 15, SUAVE)),
    ], vertical_alignment=ft.CrossAxisAlignment.START, spacing=9)


def dialogo(titulo, controles, acciones):
    return ft.AlertDialog(
        modal=True, scrollable=True, bgcolor=PANEL,
        inset_padding=ft.Padding.symmetric(horizontal=16, vertical=20),
        shape=ft.RoundedRectangleBorder(radius=18),
        title=texto(titulo, 24, weight=ft.FontWeight.BOLD),
        content=ft.Container(width=520, content=ft.Column(controles, tight=True, spacing=12)),
        actions=acciones,
    )


def aviso_formulario():
    return ft.Container(
        visible=False, bgcolor=PANEL_ERROR, border_radius=8, padding=10,
        content=texto("", 15, ERROR),
    )


def mostrar_aviso(aviso, mensaje):
    aviso.content.value = mensaje
    aviso.visible = bool(mensaje)


def lineas_cancha():
    linea = "#507BA8"
    return ft.Container(
        width=188, height=92, border=ft.Border.all(1, linea), border_radius=8,
        content=ft.Stack([
            ft.Container(left=93, top=0, bottom=0, width=1, bgcolor=linea),
            ft.Container(left=72, top=24, width=43, height=43, border_radius=24,
                         border=ft.Border.all(1, linea)),
            ft.Container(left=-1, top=24, width=30, height=43, border=ft.Border.all(1, linea)),
            ft.Container(right=-1, top=24, width=30, height=43, border=ft.Border.all(1, linea)),
        ]),
    )


async def main(page: ft.Page):
    page.title = "Cancha | Torneos deportivos"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(color_scheme_seed=AZUL)
    page.bgcolor = FONDO
    page.padding = 0
    page.scroll = ft.ScrollMode.AUTO

    filtro = ft.TextField(
        label="Deporte", hint_text="Ej. fútbol", prefix_icon=ft.Icons.SEARCH,
        border_color=BORDE, border_radius=12, filled=True, fill_color=CAMPO,
        col={"xs": 12, "sm": 7, "md": 8},
    )
    mensaje = ft.Container(visible=False)
    consulta = 0
    cuenta = texto("", 14, SUAVE)
    tarjetas = ft.ResponsiveRow(spacing=16, run_spacing=16)

    async def editor(torneo=None):
        datos = torneo or {}
        campos = {
            clave: ft.TextField(
                label=etiqueta, value=str(datos.get(clave, inicial)), col=columnas,
                filled=True, fill_color=CAMPO, border_color=BORDE, border_radius=10,
            )
            for clave, etiqueta, inicial, columnas in (
                ("nombre", "Nombre", "", 12),
                ("deporte", "Deporte", "", {"xs": 12, "sm": 6}),
                ("sede", "Sede", "", {"xs": 12, "sm": 6}),
                ("fecha_inicio", "Inicio (AAAA-MM-DD)", "", {"xs": 12, "sm": 6}),
                ("fecha_fin", "Fin (AAAA-MM-DD)", "", {"xs": 12, "sm": 6}),
                ("equipos_participantes", "Equipos", "", {"xs": 12, "sm": 6}),
                ("premio", "Premio en MXN", "0", {"xs": 12, "sm": 6}),
            )
        }
        estado = ft.Dropdown(
            label="Estado", value=datos.get("estado", "programado"), col=12,
            filled=True, fill_color=CAMPO, border_color=BORDE, border_radius=10,
            options=[ft.dropdown.Option(valor, text=estilo[0]) for valor, estilo in ESTADOS.items()],
        )
        aviso = aviso_formulario()

        async def guardar(evento):
            cuerpo = {clave: campo.value.strip() for clave, campo in campos.items()}
            cuerpo["estado"] = estado.value
            try:
                for clave in ("equipos_participantes", "premio"):
                    cuerpo[clave] = int(cuerpo[clave])
                for clave in ("fecha_inicio", "fecha_fin"):
                    cuerpo[clave] = date.fromisoformat(cuerpo[clave]).isoformat()
            except ValueError:
                mostrar_aviso(aviso, "Escribe fechas válidas y usa números enteros para equipos y premio.")
                page.update()
                return

            if cuerpo["fecha_fin"] < cuerpo["fecha_inicio"] or cuerpo["equipos_participantes"] < 1 or cuerpo["premio"] < 0:
                mostrar_aviso(aviso, "Revisa el orden de las fechas, el número de equipos y el premio.")
                page.update()
                return

            guardar_boton.disabled = cancelar.disabled = True
            mostrar_aviso(aviso, "")
            page.update()
            try:
                if torneo:
                    await pedir("PUT", f"/torneos/{torneo['id']}", json=cuerpo)
                else:
                    await pedir("POST", "/torneos", json=cuerpo)
            except ErrorAPI as error:
                mostrar_aviso(aviso, str(error))
                guardar_boton.disabled = cancelar.disabled = False
                page.update()
                return
            page.pop_dialog()
            await cargar()
            page.show_dialog(ft.SnackBar(texto("Cambios guardados.")))

        guardar_boton = boton_principal("Guardar", guardar)
        cancelar = secundario("Cancelar", lambda e: page.pop_dialog())
        page.show_dialog(dialogo(
            "Editar torneo" if torneo else "Nuevo torneo",
            [ft.ResponsiveRow([*campos.values(), estado], breakpoints={"xs": 0, "sm": 420}), aviso],
            [cancelar, guardar_boton],
        ))

    def confirmar(torneo):
        aviso = aviso_formulario()

        async def eliminar(evento):
            eliminar_boton.disabled = cancelar.disabled = True
            page.update()
            try:
                await pedir("DELETE", f"/torneos/{torneo['id']}")
            except ErrorAPI as error:
                mostrar_aviso(aviso, str(error))
                eliminar_boton.disabled = cancelar.disabled = False
                page.update()
                return
            page.pop_dialog()
            await cargar()
            page.show_dialog(ft.SnackBar(texto("Torneo eliminado.")))

        eliminar_boton = ft.Button("Eliminar", bgcolor=ERROR, color=FONDO, on_click=eliminar)
        cancelar = secundario("Cancelar", lambda e: page.pop_dialog())
        page.show_dialog(dialogo(
            "Eliminar torneo",
            [texto(f"¿Eliminar «{torneo['nombre']}»?"), aviso],
            [cancelar, eliminar_boton],
        ))

    def tarjeta(torneo):
        deporte = torneo["deporte"].capitalize()
        estado = torneo["estado"]
        etiqueta, color, fondo = ESTADOS.get(estado, (estado, SUAVE, CAMPO))

        async def editar(evento):
            try:
                datos = await pedir("GET", f"/torneos/{torneo['id']}")
            except ErrorAPI as error:
                page.show_dialog(ft.SnackBar(texto(str(error))))
                return
            await editor(datos)

        return ft.Container(
            col={"xs": 12, "sm": 6, "lg": 4}, bgcolor=PANEL, border=ft.Border.all(1, BORDE),
            border_radius=18, padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Icon(ICONOS.get(deporte.lower(), ft.Icons.EMOJI_EVENTS), color=AZUL, size=20),
                    texto(deporte, 14, SUAVE),
                    ft.Container(
                        bgcolor=fondo, border_radius=20,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                        content=texto(etiqueta, 14, color, ft.FontWeight.W_600),
                    ),
                ], wrap=True, spacing=8, run_spacing=6),
                texto(torneo["nombre"], 22, weight=ft.FontWeight.BOLD),
                detalle(ft.Icons.LOCATION_ON_OUTLINED, torneo["sede"]),
                detalle(ft.Icons.CALENDAR_TODAY_OUTLINED, f'{torneo["fecha_inicio"]} al {torneo["fecha_fin"]}'),
                ft.Divider(height=12, color=BORDE),
                ft.Row([
                    texto(f'{torneo["equipos_participantes"]} equipos', 15, SUAVE),
                    texto(f'${torneo["premio"]:,} MXN', 15, TEXTO, ft.FontWeight.W_600),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True, run_spacing=6),
                ft.Row([
                    secundario("Editar", editar, ft.Icons.EDIT_OUTLINED, destacado=True),
                    ft.IconButton(
                        ft.Icons.DELETE_OUTLINE, tooltip=f'Eliminar {torneo["nombre"]}',
                        icon_color=SUAVE, on_click=lambda e: confirmar(torneo),
                    ),
                ], alignment=ft.MainAxisAlignment.END, wrap=True),
            ], spacing=11),
        )

    def mostrar_estado(titulo, descripcion=None, accion=None, icono=None):
        indicador = ft.Icon(icono, size=26, color=AZUL) if icono else ft.ProgressRing(
            width=24, height=24, stroke_width=2, color=AZUL,
        )
        contenido = [indicador, texto(titulo, 19, weight=ft.FontWeight.W_600)]
        if descripcion:
            contenido.append(texto(descripcion, 15, SUAVE))
        if accion:
            contenido.append(accion)
        mensaje.content = ft.Column(contenido, spacing=9)

    async def cargar(evento=None):
        nonlocal consulta
        consulta += 1
        turno = consulta
        deporte = (filtro.value or "").strip()
        cuenta.value = ""
        tarjetas.controls.clear()
        mensaje.visible = True
        mostrar_estado("Cargando torneos…")
        page.update()

        try:
            torneos = await pedir("GET", "/torneos", params={"deporte": deporte} if deporte else {})
        except ErrorAPI as error:
            if turno == consulta:
                mostrar_estado("No se pudieron cargar los torneos", str(error),
                               secundario("Reintentar", cargar, destacado=True), ft.Icons.CLOUD_OFF)
                page.update()
            return

        if turno != consulta:
            return
        tarjetas.controls = [tarjeta(torneo) for torneo in torneos]
        cuenta.value = f"{len(torneos)} resultado" if len(torneos) == 1 else f"{len(torneos)} resultados"
        mensaje.visible = not torneos
        if not torneos and deporte:
            mostrar_estado("Sin coincidencias", f'No hay torneos de «{deporte}».',
                           secundario("Limpiar filtro", limpiar, destacado=True), ft.Icons.SEARCH_OFF)
        elif not torneos:
            mostrar_estado("Aún no hay torneos", "Agrega un torneo para que aparezca en la cartelera.",
                           icono=ft.Icons.EMOJI_EVENTS_OUTLINED)
        page.update()

    async def nuevo(evento):
        await editor()

    async def limpiar(evento):
        filtro.value = ""
        await cargar()

    filtro.on_submit = cargar
    mensaje.bgcolor = PANEL
    mensaje.border = ft.Border.all(1, BORDE)
    mensaje.border_radius = 16
    mensaje.padding = 20
    cuerpo = ft.Column([
        ft.Container(
            gradient=ft.LinearGradient(
                begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                colors=[PANEL, "#1B365B"],
            ),
            border=ft.Border.all(1, BORDE), border_radius=20, padding=18,
            content=ft.Stack([
                ft.Container(right=-25, top=8, content=lineas_cancha(), opacity=0.45),
                ft.ResponsiveRow([
                    ft.Column([
                        texto("Cancha", 36, weight=ft.FontWeight.W_800),
                        texto("Torneos deportivos", 17, SUAVE),
                    ], spacing=0, col={"xs": 12, "sm": 6}),
                    ft.Container(
                        col={"xs": 12, "sm": 6}, alignment=ft.Alignment.CENTER_RIGHT,
                        content=boton_principal("Nuevo torneo", nuevo, ft.Icons.ADD),
                    ),
                ], breakpoints={"xs": 0, "sm": 320}, spacing=4, run_spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ], clip_behavior=ft.ClipBehavior.HARD_EDGE),
        ),
        ft.Container(
            bgcolor=PANEL, border=ft.Border.all(1, BORDE), border_radius=14, padding=12,
            content=ft.ResponsiveRow([
                filtro,
                ft.Row([
                    secundario("Buscar", cargar, destacado=True),
                    secundario("Limpiar", limpiar),
                ], col={"xs": 12, "sm": 5, "md": 4}, wrap=True, spacing=8),
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER, run_spacing=8),
        ),
        ft.Row([
            texto("Torneos", 27, weight=ft.FontWeight.W_800),
            cuenta,
        ], spacing=12, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        mensaje,
        tarjetas,
    ], spacing=16, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    page.add(ft.Container(
        alignment=ft.Alignment.TOP_CENTER,
        padding=ft.Padding.symmetric(vertical=28, horizontal=16),
        content=ft.Container(width=1120, content=cuerpo),
    ))
    await cargar()


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, host="127.0.0.1", port=8550, no_cdn=True)
