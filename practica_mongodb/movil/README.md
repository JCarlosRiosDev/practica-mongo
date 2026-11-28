# Práctica 3 — Cancha móvil

App de Android hecha con Python y Flet. Consume JSON de FastAPI para comprobar la conexión, listar torneos, filtrar por deporte, buscar por ID, crear, editar y eliminar torneos en Atlas.

La pantalla de acceso solicita un usuario, una contraseña y la dirección de la API. Pulsa **Crear cuenta** la primera vez y **Entrar** en las siguientes. Usa una contraseña exclusiva para la práctica. La API guarda su hash en la colección `usuarios` de Atlas y las rutas `/movil/torneos` requieren una sesión válida.

## Emulador de Android Studio

1. En Android Studio, abre **Device Manager** e inicia un emulador.
2. Desde la carpeta `practica_mongodb`, inicia FastAPI con el `.env` de Atlas:

   ```bash
   .venv/bin/python -m uvicorn api:app
   ```

3. Instala el APK en el emulador. Puedes arrastrarlo a la ventana del emulador o usar `adb install -r /ruta/al/archivo.apk`.
4. Abre Cancha y usa `http://10.0.2.2:8000` como dirección de la API.

## Celular Android por Wi-Fi

Conecta el celular y la computadora a la misma red privada. Desde `practica_mongodb`, ejecuta:

```bash
.venv/bin/python -m uvicorn api:app --host 0.0.0.0 --port 8000
ip -br -4 addr
```

Busca la IP de red local de tu computadora. Si es `192.168.1.15`, abre `http://192.168.1.15:8000/salud` desde el navegador del celular y comprueba que devuelve `{"estado":"ok"}`. En Cancha, escribe `http://192.168.1.15:8000`. Si el navegador no alcanza la API, revisa el firewall de la PC y que la red permita comunicación entre dispositivos. Usa HTTP en una red de confianza y reinicia FastAPI después de actualizar el código.

Al cambiar de red, usa la nueva IP local de la computadora en Cancha. Si cambia la IP pública con la que la computadora sale a Internet, puede ser necesario autorizarla en Atlas. Usa la misma base de datos para conservar tus cuentas y torneos.

## Operaciones

La app usa `GET /salud`, `POST /auth/registro` y `POST /auth/login`. Con la sesión iniciada usa `GET /movil/torneos` para listar y filtrar, `POST /movil/torneos` para crear y `GET`, `PUT` y `DELETE /movil/torneos/{torneo_id}` para consultar, editar y eliminar. Puedes copiar el ID desde la pantalla de detalle.

El cable USB es opcional. Con depuración USB y el móvil autorizado en `adb devices`, puedes ejecutar `adb reverse tcp:8000 tcp:8000` y usar `http://127.0.0.1:8000` en Cancha. En este modo basta el comando de arranque del apartado del emulador. Si Linux no encuentra `adb`, usa `~/Android/Sdk/platform-tools/adb`.

## Generar el APK

Instala Android Studio con su SDK. Desde `practica_mongodb`, ejecuta:

```bash
source .venv/bin/activate
python -m pip install flet-cli==0.86.5
cd movil
flet build apk
```

Flet requiere Flutter, el SDK de Android y JDK 17. La primera compilación puede descargar el entorno. El APK queda en `movil/build/apk/`. Transfiérelo al celular e instálalo, o usa Android Debug Bridge. La configuración de Android permite HTTP para la demostración local. El código móvil se empaqueta desde `movil/src`; las credenciales de Atlas permanecen en el servidor. [Compilación Android con Flet](https://flet.dev/docs/publish/android/)

## Probar en Android con el cliente de Flet

Instala la app de Flet en el celular y mantenlo en la misma red que la computadora. Deja FastAPI en ejecución y, desde `practica_mongodb`, ejecuta:

```bash
.venv/bin/flet run --android --host 0.0.0.0 --port 8551 movil/src/main.py
```

Escanea el QR. En la pantalla de acceso de Cancha usa `http://127.0.0.1:8000`, porque en esta modalidad Python realiza las consultas desde la computadora. Este modo sirve para hacer la demostración mientras preparas el APK. [Pruebas en Android con Flet](https://flet.dev/docs/getting-started/testing-on-mobile/)

## Evidencias para Teams

- Captura de la pantalla de acceso, la cartelera, un detalle y el formulario.
- Captura de `/salud` desde el celular o emulador, y del torneo registrado en Atlas.
- Código de `movil/src/main.py` y `movil/pyproject.toml`.
- Video breve donde entras, filtras, abres un detalle, guardas un torneo y compruebas que aparece al volver al listado.
