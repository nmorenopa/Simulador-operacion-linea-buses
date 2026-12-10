"""
Capa 2: la API (la "ventanilla" del simulador).

Esta capa SOLO traduce: recibe una petición del navegador, llama a UN método
del Simulador y devuelve su resultado como JSON. Aquí nunca va lógica de
negocio (si aparece un "if" sobre buses o pasajeros, está en el lugar
equivocado: eso pertenece a simulador/). Lo único que hace además es
traducir los errores del Simulador (ValueError) a errores HTTP (4xx).

Endpoints:
    GET  /api/salud             -> comprueba que navegador, servidor y Python se hablan
    GET  /api/estado            -> Simulador.estado()      (foto del momento, para dibujar)
    GET  /api/reporte           -> Simulador.reporte()     (resumen con promedios)
    GET  /api/ruta              -> Simulador.ruta()        (andenes y tramos; se pide una vez)
    GET  /api/rutas             -> las rutas que se pueden simular y cuál corre ahora (Fase 3)
    GET  /api/alertas?limite=N  -> Simulador.alertas_urgentes(N)        (montículo)
    GET  /api/esperas?minimo=N  -> Simulador.consultar_esperas(N, ...)  (AVL)
    GET  /api/sector?desde&hasta-> Simulador.consultar_sector(...)      (árbol de segmentos)
    POST /api/avanzar?ticks=N   -> Simulador.avanzar_ticks(N) y devuelve el estado (N = 1 por defecto)
    POST /api/pausar            -> Simulador.pausar()        y devuelve el estado
    POST /api/reanudar          -> Simulador.reanudar()      y devuelve el estado
    POST /api/atender           -> Simulador.atender()       y devuelve el despacho + estado
    POST /api/deshacer          -> Simulador.deshacer()      y devuelve mensaje + estado
    POST /api/reiniciar         -> crea un Simulador nuevo (escenario, ruta y, opcional, porcentaje de flota)

Red troncal completa (Fase 3; ids de estación de datos/red_troncal.json):
    GET  /api/red                          -> Simulador.red()       (estaciones, servicios y tramos; una vez)
    GET  /api/estaciones?buscar&limite     -> Simulador.buscar_estaciones(...)  (AVL de nombres)
    GET  /api/camino?origen&destino&criterio -> Simulador.camino(...)  (Dijkstra "tiempo" o BFS "transbordos")
    GET  /api/alcance?origen&paradas       -> Simulador.alcance(...)            (BFS con límite)

Cómo arrancarla (desde la raíz del proyecto, con el .venv activo):
    fastapi dev
"""

# --- 1. Importaciones -------------------------------------------------------

# platform: módulo estándar de Python. Lo usamos solo para devolver la versión
# de Python que corre el servidor (un dato real, no inventado).
import platform

# threading: módulo estándar de Python para trabajar con hilos. De aquí sale
# el candado (Lock) que hace que las peticiones usen el Simulador de a una.
import threading

# Path: para armar rutas de carpetas sin preocuparnos por "/" o "\".
from pathlib import Path

# FastAPI: la aplicación web. HTTPException: la forma de responder con un
# error HTTP (por ejemplo 400) en vez de un 200.
from fastapi import FastAPI, HTTPException

# StaticFiles: sirve archivos "tal cual" (html, css, js, imágenes).
from fastapi.staticfiles import StaticFiles

# BaseModel (de Pydantic, que viene con FastAPI): describe la forma del JSON
# que llega en el cuerpo de un POST. FastAPI lo valida solo.
from pydantic import BaseModel

# La capa de abajo: el Simulador y el cargador de las rutas reales. La API nunca
# importa nada de estructuras/ directamente.
from simulador.ruta import RUTA_INICIAL, cargar_ruta_por_id, rutas_disponibles
from simulador.simulador import Simulador


# --- 2. Ubicación de la carpeta web/ ----------------------------------------

# Path(__file__) es la ubicación de ESTE archivo (api/main.py).
# .resolve() la vuelve una ruta completa; .parent sube una carpeta (a api/)
# y el segundo .parent sube otra (a la raíz del proyecto).
CARPETA_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_WEB = CARPETA_PROYECTO / "web"


# --- 3. Crear la aplicación -------------------------------------------------

# "app" es el nombre que aparece en pyproject.toml (api.main:app).
# title y description se muestran en la página automática /docs.
app = FastAPI(
    title="Simulador TransMilenio",
    description="API del simulador de una ruta de TransMilenio (la B28/F28 de la Fase 2 u otra de "
                "las 38 de la red) y consultas sobre la red troncal completa con grafos (Fase 3).",
)


# --- 4. El único Simulador en memoria ---------------------------------------

# Arranca con la ruta de la Fase 2 (B28/F28). Las demás salen de datos/rutas/ (Fase 3).
ESCENARIO_INICIAL = "manana"
SEMILLA = 42                    # con la misma semilla, la simulación se repite igual


def crear_simulador(id_ruta: str, escenario: str, semilla: int | None, porcentaje_flota: int = 100) -> Simulador:
    """
    Crea un Simulador sobre la ruta pedida (cargar_ruta_por_id lee su JSON y lo valida)
    con el escenario pedido. Todo lo demás (flota, tasas, tramos, reloj de 10 s) lo
    decide Simulador.desde_ruta: aquí no se elige ningún número del modelo.
    porcentaje_flota < 100 es el simulacro de colapso. Lanza ValueError si la ruta,
    el escenario o el porcentaje no son válidos.
    """
    return Simulador.desde_ruta(cargar_ruta_por_id(id_ruta), escenario, semilla=semilla,
                                porcentaje_flota=porcentaje_flota)


# Esta variable vive mientras el servidor esté encendido y todas las peticiones
# de todos los navegadores usan el mismo objeto: es "el" simulador. Solo
# /api/reiniciar la reemplaza por uno nuevo (con un AVL, un montículo y un
# árbol de segmentos nuevos).
#
# Ojo: vive en la memoria del servidor. Si el servidor se reinicia (con
# "fastapi dev" pasa cada vez que se guarda un archivo), vuelve al tick 0.
simulador = crear_simulador(RUTA_INICIAL, ESCENARIO_INICIAL, SEMILLA)

# El candado: como la llave del baño de una tienda. FastAPI atiende las
# funciones "def" con un grupo de hilos (threadpool), así que dos peticiones
# pueden estar dentro de la API al mismo tiempo. Cada endpoint que toca el
# Simulador lo hace dentro de "with candado:": toma la llave al entrar y la
# devuelve al salir (aunque haya un return o un error en medio). Si la llave
# está ocupada, la otra petición espera su turno.
#
# Ojo: dentro de un "with candado:" nunca se llama a otro endpoint (por ejemplo
# ver_estado()), porque ese también pide la llave y el hilo se quedaría
# esperando para siempre una llave que él mismo tiene.
candado = threading.Lock()


def error_http(error: ValueError, codigo: int = 400) -> HTTPException:
    """
    Traduce un ValueError del Simulador a un error HTTP con su mismo mensaje.
    400 = la petición trae datos inválidos; 409 = la orden no se puede cumplir
    en el estado actual (por ejemplo, no hay alertas que atender).
    El texto lo decide el Simulador; la API solo lo entrega.
    """
    return HTTPException(status_code=codigo, detail=str(error))


# --- 5. Endpoints (SIEMPRE antes del mount del paso 6) ----------------------

@app.get("/api/salud")
def salud():
    """Comprueba que la API está viva. Complejidad: O(1)."""
    # Devolvemos un diccionario normal de Python; FastAPI lo convierte
    # a JSON automáticamente antes de enviarlo al navegador.
    return {
        "estado": "ok",
        "mensaje": "La API del simulador está funcionando",
        "version_python": platform.python_version(),
    }


# --- Endpoints GET: solo CONSULTAN ---
# Pedirlos mil veces no cambia la simulación (lo comprueba la prueba
# test_consultar_no_cambia_nada). Igual usan el candado, para no leer una
# "foto a medias" mientras otra petición está avanzando el reloj.

@app.get("/api/estado")
def ver_estado():
    """
    Foto del momento: hora, pausa, andenes, buses (en estación o en tránsito,
    expresos), eventos del último tick, andenes pendientes e historial. Es lo
    que la web usa para dibujar. O(P + B).
    """
    with candado:
        return simulador.estado()


@app.get("/api/reporte")
def ver_reporte():
    """
    Resumen de lo ocurrido: pasajeros generados, abordados y esperando,
    espera promedio (minutos) y ocupación promedio. O(P + T).
    """
    with candado:
        return simulador.reporte()


@app.get("/api/ruta")
def ver_ruta():
    """
    Andenes (con coordenadas) y tramos (en ticks y segundos) de la ruta. La web
    lo pide una sola vez al cargar, y otra vez después de reiniciar. O(P).
    """
    with candado:
        return simulador.ruta()


@app.get("/api/rutas")
def ver_rutas():
    """
    Las rutas que se pueden simular (del índice datos/rutas/indice.json: id, desde,
    hasta, servicios con sus colores, troncales donde paran...) y el id de la que
    corre ahora. Para elegir otra: POST /api/reiniciar con {"ruta": id}. O(R).
    """
    with candado:
        return {"actual": simulador.id_ruta, "rutas": rutas_disponibles()}


@app.get("/api/alertas")
def ver_alertas(limite: int = 5):
    """
    Las `limite` alertas válidas más urgentes, sin atenderlas (montículo de
    máximos). Por dentro saca y reinserta las mismas alertas: es una lectura
    lógicamente pura, y por eso también va dentro del candado.
    "?limite=abc" lo rechaza FastAPI (422); un límite negativo, el Simulador (400).
    """
    with candado:
        try:
            return simulador.alertas_urgentes(limite)
        except ValueError as error:
            raise error_http(error)


@app.get("/api/esperas")
def ver_esperas(minimo: int = 10, limite: int = 20):
    """
    ¿Quiénes esperaron `minimo` minutos o más, y dónde? (índice AVL). Devuelve el
    resumen por andén y prioridad, y hasta `limite` registros, los peores primero.
    La conversión de minutos a ticks la hace el Simulador, no la API.
    """
    with candado:
        try:
            return simulador.consultar_esperas(minimo, limite)
        except ValueError as error:
            raise error_http(error)


@app.get("/api/sector")
def ver_sector(desde: int, hasta: int):
    """
    Panorama de un sector del corredor (árbol de segmentos): cuántos andenes
    están pendientes y cuál es el más crítico. Los dos andenes deben ser del
    mismo sentido y desde <= hasta (la web ordena los dos ids antes de llamar).
    """
    with candado:
        try:
            return simulador.consultar_sector(desde, hasta)
        except ValueError as error:
            raise error_http(error)


# --- Endpoints GET de la red troncal (Fase 3) ---
# Mismo molde que los de arriba. Los ids son de ESTACIÓN de datos/red_troncal.json
# (0 a 139), no andenes del FB28. La red se arma la primera vez que se consulta
# (Simulador._red_troncal), así que la primera petición tras reiniciar tarda un poco más.

@app.get("/api/red")
def ver_red():
    """
    Estaciones (con coordenadas y color de su zona), servicios activos (código, color
    y paradas) y tramos del grafo físico. La web lo pide una sola vez para dibujar el
    mapa de la red, y otra vez después de reiniciar (el escenario puede cambiar). O(V + E).
    """
    with candado:
        return simulador.red()


@app.get("/api/estaciones")
def buscar_estaciones(buscar: str = "", limite: int = 10):
    """
    Estaciones cuyo nombre empieza por `buscar` (sin importar tildes ni mayúsculas),
    en orden alfabético y como máximo `limite` (AVL de nombres). Sirve para
    autocompletar origen y destino en el planificador. O(log V + k).
    """
    with candado:
        return simulador.buscar_estaciones(buscar, limite)


@app.get("/api/camino")
def ver_camino(origen: int, destino: int, criterio: str = "tiempo"):
    """
    Itinerario entre dos estaciones: criterio "tiempo" (Dijkstra, menor tiempo) o
    "transbordos" (BFS, menos buses). Devuelve minutos (null si no hay camino), buses,
    transbordos y los tramos (servicio, desde, hasta). Estación inexistente o
    criterio inválido: 400.
    """
    with candado:
        try:
            return simulador.camino(origen, destino, criterio)
        except ValueError as error:
            raise error_http(error)


@app.get("/api/alcance")
def ver_alcance(origen: int, paradas: int = 3):
    """
    Estaciones a `paradas` tramos o menos de `origen` (BFS con límite), para pintar
    en el mapa "hasta dónde llego con k paradas". Cuenta tramos, no minutos.
    Estación inexistente o paradas negativas: 400.
    """
    with candado:
        try:
            return simulador.alcance(origen, paradas)
        except ValueError as error:
            raise error_http(error)


# --- Endpoints POST: CAMBIAN la simulación ---
# Todos siguen el mismo molde: tomar el candado, llamar a UN método del
# Simulador y devolver el estado nuevo, para que la web se redibuje con una
# sola petición. Desde la barra del navegador no se pueden probar: la barra
# siempre pide con GET, y como estas rutas solo aceptan POST, esa petición la
# termina atendiendo la web montada en "/", que responde 404 sin ejecutar
# nada (lo comprueba test_get_a_una_ruta_post_no_hace_nada). Se prueban en /docs.

@app.post("/api/avanzar")
def avanzar(ticks: int = 1):
    """
    Simula `ticks` ticks (por defecto 1 = 10 s; si está en pausa, no pasa nada) y
    devuelve el estado. Es el "reloj": la web lo llama una y otra vez. Con ?ticks=90
    salta 15 minutos (botón "+15 min"). Fuera de 1 a 1080, el Simulador responde 400.
    """
    with candado:
        try:
            simulador.avanzar_ticks(ticks)
        except ValueError as error:
            raise error_http(error)
        return simulador.estado()


@app.post("/api/pausar")
def pausar():
    """Detiene la simulación y devuelve el estado. O(1) + O(P + B) del estado."""
    with candado:
        simulador.pausar()
        return simulador.estado()


@app.post("/api/reanudar")
def reanudar():
    """Reanuda la simulación y devuelve el estado. O(1) + O(P + B) del estado."""
    with candado:
        simulador.reanudar()
        return simulador.estado()


@app.post("/api/atender")
def atender():
    """
    Botón "Atender": despacha un bus expreso hacia el andén de la alerta válida
    más urgente (reemplaza a /api/agregar-bus de la Fase 1). Devuelve el id del
    bus, su andén destino y el estado.

    No se devuelve el objeto Bus: su ColaCircular es un ciclo de nodos y el
    conversor a JSON daría vueltas sin fin. Si no hay alertas válidas o la flota
    llegó a su tope, responde 409 (Conflicto) con el mensaje del Simulador.
    """
    with candado:
        try:
            bus = simulador.atender()
        except ValueError as error:
            raise error_http(error, 409)
        return {
            "bus": bus.id,
            "anden_destino": bus.anden_destino,
            "estado": simulador.estado(),
        }


@app.post("/api/deshacer")
def deshacer():
    """
    Deshace la última acción del operador. Devuelve el mensaje que da el
    Simulador (None, que llega a la web como null, si no había nada que
    deshacer) y el estado. O(1) + O(P + B) del estado.
    """
    with candado:
        # El texto lo decide el Simulador (también cuando se niega, por
        # ejemplo si el bus despachado ya subió pasajeros): la API solo lo
        # guarda en una variable y lo entrega tal cual.
        mensaje = simulador.deshacer()
        return {
            "mensaje": mensaje,
            "estado": simulador.estado(),
        }


class PedidoReinicio(BaseModel):
    """
    Cuerpo JSON de /api/reiniciar, por ejemplo {"escenario": "tarde"},
    {"escenario": "manana", "porcentaje_flota": 50} (simulacro de colapso) o
    {"ruta": "C17-H17"} (otra ruta; los ids salen de GET /api/rutas).
    Todos los campos son opcionales. Sin "ruta" se queda la que está corriendo; sin
    cuerpo se vuelve al inicio: B28/F28, la mañana y la semilla 42.
    """
    escenario: str = ESCENARIO_INICIAL
    semilla: int | None = SEMILLA
    porcentaje_flota: int = 100
    ruta: str | None = None


@app.post("/api/reiniciar")
def reiniciar(pedido: PedidoReinicio | None = None):
    """
    Reemplaza el Simulador por uno nuevo, en el tick 0 del escenario pedido (y de la
    ruta pedida, o la misma si no se pide otra), y devuelve el estado. Ruta o
    escenario desconocidos: 400 y el simulador no cambia.

    "global simulador" le dice a Python que vamos a cambiar la variable del
    módulo (la que usan todos los endpoints), no a crear una local.
    """
    global simulador
    if pedido is None:
        pedido = PedidoReinicio(ruta=RUTA_INICIAL)
    with candado:
        id_ruta = pedido.ruta if pedido.ruta is not None else simulador.id_ruta
        try:
            nuevo = crear_simulador(id_ruta, pedido.escenario, pedido.semilla, pedido.porcentaje_flota)
        except ValueError as error:
            raise error_http(error)
        simulador = nuevo
        return simulador.estado()


# --- 6. Servir la página web (SIEMPRE AL FINAL) -----------------------------

# app.mount conecta una "sub-aplicación" completa en una ruta. Aquí, todo lo
# que está en web/ queda disponible desde "/":
#   http://127.0.0.1:8000/            -> web/index.html
#   http://127.0.0.1:8000/js/main.js  -> web/js/main.js
# html=True: al pedir una carpeta (como "/") entrega su index.html.
#
# ¿Por qué al final? FastAPI revisa las rutas en el orden en que se
# registraron. "/" atrapa cualquier dirección, así que si estuviera antes
# se "comería" las peticiones a /api/... La prueba
# test_api_no_la_tapa_la_web (tests/test_api.py) comprueba este orden.
#
# ArchivosWeb es StaticFiles con UNA cabecera más: "Cache-Control: no-cache".
# Sin ella el navegador guarda los .js y a veces los reutiliza sin preguntar,
# y puede mezclar un main.js nuevo con un api.js viejo (la página falla).
# "no-cache" NO prohíbe guardar: obliga a preguntar antes de usar la copia.
# El servidor contesta 304 ("no cambió", sin contenido) o manda el archivo
# nuevo. No es lógica de negocio: solo dice cómo se entregan los archivos.
# file_response es el método de StaticFiles que arma la respuesta de cada archivo.
class ArchivosWeb(StaticFiles):
    def file_response(self, *args, **kwargs):
        respuesta = super().file_response(*args, **kwargs)
        respuesta.headers["Cache-Control"] = "no-cache"
        return respuesta


app.mount("/", ArchivosWeb(directory=CARPETA_WEB, html=True), name="web")
