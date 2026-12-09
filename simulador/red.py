"""
Red troncal completa (Fase 3, etapa 3): carga datos/red_troncal.json y arma sus tres grafos.

Igual que ruta.py, este archivo es la "puerta de entrada" de los datos: el JSON llega como
diccionarios y listas de Python, y la clase Red los convierte de inmediato en estructuras
propias (Grafo, ArregloDinamico, ArbolAVL). Ninguna estructura de Python queda guardada adentro.

Los tres grafos (decisión E2.1 de docs/plan_fase3.md), todos con el mismo TDA Grafo:

    grafo_fisico      vértice = estación (140).            u -> v si algún servicio va de u a v
                      sin parar; peso = segundos del tramo (el menor si hay varios).
    grafo_servicios   vértices 0..139 = estaciones; después, un vértice por (estación, servicio).
                      Aristas: VIAJE (s, k) -> (s, k+1) con los segundos del tramo;
                      ABORDAR estación -> (estación, s) con medio intervalo del servicio;
                      BAJAR (estación, s) -> estación con peso 0.
                      Un transbordo = bajar + abordar otro servicio (paga la espera).
    grafo_transbordos vértice = estación. u -> v si algún servicio pasa por u y DESPUÉS por v,
                      aunque pare en medio (peso 1). BFS aquí cuenta buses.

Quién escribe qué:
    IA       cargar_red, la construcción de los grafos, buscar (AVL), alcance y menos_buses (BFS).
    Nicolás  validar (DFS), itinerario (Dijkstra + reconstruir camino) y despacho (Dijkstra con
             varias fuentes). Están marcados con "TE TOCA".
"""

import json
import os
import unicodedata

from estructuras.arbol_balanceado import ArbolAVL
from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.caminos_minimos import dijkstra
from estructuras.cola import Cola
from estructuras.conectividad import dfs, es_fuertemente_conexo
from estructuras.grafo import Grafo
from estructuras.recorridos import INFINITO, bfs, reconstruir_camino

RAIZ_REPOSITORIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO_RED = os.path.join(RAIZ_REPOSITORIO, "datos", "red_troncal.json")

SIN_SERVICIO = -1   # servicio de los vértices "estación" de grafo_servicios (info_vertice)


# ------------------------------------------------------------
# Carga del JSON (puerta de entrada)
# ------------------------------------------------------------

def cargar_red(archivo: str = ARCHIVO_RED) -> dict:
    """
    Lee el JSON de la red y revisa su forma. Devuelve el diccionario. O(tamaño del archivo).
    Lanza FileNotFoundError si no existe y ValueError si le falta algo (ver validar_forma).
    """
    with open(archivo, encoding="utf-8") as f:
        datos = json.load(f)
    validar_forma(datos)
    return datos


def validar_forma(datos: dict) -> None:
    """
    Revisa lo que Red necesita del JSON. O(estaciones + servicios).
      - claves "estaciones", "servicios" y "escenarios";
      - ids 0, 1, 2... en orden (el id es la posición: así se usa como vértice);
      - en cada escenario, una entrada por servicio, en el mismo orden.
    Lanza ValueError con lo que falló.
    """
    for clave in ("estaciones", "servicios", "escenarios"):
        if clave not in datos:
            raise ValueError(f"La red no tiene la clave '{clave}'")
    for i, estacion in enumerate(datos["estaciones"]):
        if estacion["id"] != i:
            raise ValueError(f"La estación en la posición {i} tiene id {estacion['id']}")
    for i, servicio in enumerate(datos["servicios"]):
        if servicio["id"] != i:
            raise ValueError(f"El servicio en la posición {i} tiene id {servicio['id']}")
    for nombre, escenario in datos["escenarios"].items():
        lista = escenario["servicios"]
        if len(lista) != len(datos["servicios"]):
            raise ValueError(f"El escenario '{nombre}' no trae todos los servicios")
        for i, s in enumerate(lista):
            if s["servicio"] != i:
                raise ValueError(f"Escenario '{nombre}': posición {i} es del servicio {s['servicio']}")


def normalizar(texto: str) -> str:
    """'Portal Américas' -> 'portal americas': sin tildes, en minúsculas y con un solo espacio."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto)
                         if unicodedata.category(c) != "Mn")
    return " ".join(sin_tildes.lower().split())


def crear_red(escenario: str = "manana", archivo: str = ARCHIVO_RED) -> "Red":
    """Carga el JSON, arma la red del escenario y la valida con DFS (validar). Lo usa el Simulador."""
    red = Red(cargar_red(archivo), escenario)
    red.validar()
    return red


def _arreglo(n: int, valor) -> ArregloDinamico:
    """ArregloDinamico con n posiciones iguales a 'valor' (valor inmutable: número, None, tupla)."""
    arreglo = ArregloDinamico()
    for _ in range(n):
        arreglo.agregaralfinal(valor)
    return arreglo


def _desde_lista(valores) -> ArregloDinamico:
    """Copia una lista del JSON en un ArregloDinamico (solo al construir)."""
    arreglo = ArregloDinamico()
    for valor in valores:
        arreglo.agregaralfinal(valor)
    return arreglo


# ------------------------------------------------------------
# La red
# ------------------------------------------------------------

class Red:
    """
    La red troncal de UN escenario ("manana" o "tarde"): solo con los servicios activos
    de esa franja (88 en la mañana y 84 en la tarde). La red no cambia durante la
    simulación (R6): se arma una vez y se consulta muchas veces.
    """

    def __init__(self, datos: dict, escenario: str = "manana") -> None:
        """Arma los tres grafos y el índice de nombres. O(V + E) más los pares de grafo_transbordos."""
        if escenario not in datos["escenarios"]:
            raise ValueError(f"Escenario desconocido: {escenario}")
        self.escenario = escenario
        self.num_estaciones = len(datos["estaciones"])

        # Color de cada zona (R12). Diccionario TEMPORAL: solo se lee aquí, no se guarda.
        color_zona = {z["codigo"]: z["color"] for z in datos.get("zonas", [])}

        # --- Estaciones: posición = id de la estación ---
        self._nombres = ArregloDinamico()
        self._dibujo_estacion = ArregloDinamico()     # estación -> (lat, lon, zona, color, es_portal)
        self.portales = ArregloDinamico()             # ids de los portales (fuentes del despacho)
        for estacion in datos["estaciones"]:
            self._nombres.agregaralfinal(estacion["nombre"])
            zona = estacion.get("zona")
            self._dibujo_estacion.agregaralfinal((estacion.get("lat"), estacion.get("lon"), zona,
                                                  color_zona.get(zona), estacion["es_portal"]))
            if estacion["es_portal"]:
                self.portales.agregaralfinal(estacion["id"])

        # --- Servicios: posición = id del servicio (None en los inactivos) ---
        self._codigos = ArregloDinamico()
        self._dibujo_servicio = ArregloDinamico()     # servicio -> (nombre, color, color_texto)
        self._paradas = ArregloDinamico()             # servicio -> ArregloDinamico de estaciones
        self._segundos = ArregloDinamico()            # servicio -> segundos de cada tramo
        self._intervalo = ArregloDinamico()           # servicio -> segundos entre buses
        self.activos = ArregloDinamico()              # ids de los servicios activos, en orden
        franja = datos["escenarios"][escenario]["servicios"]
        for servicio in datos["servicios"]:
            s = servicio["id"]
            self._codigos.agregaralfinal(servicio["codigo"])
            self._dibujo_servicio.agregaralfinal((servicio.get("nombre"), servicio.get("color"),
                                                  servicio.get("color_texto")))
            if franja[s]["activo"]:
                self._paradas.agregaralfinal(_desde_lista(servicio["paradas"]))
                self._segundos.agregaralfinal(_desde_lista(franja[s]["segundos_tramos"]))
                self._intervalo.agregaralfinal(franja[s]["intervalo_s"])
                self.activos.agregaralfinal(s)
            else:
                self._paradas.agregaralfinal(None)
                self._segundos.agregaralfinal(None)
                self._intervalo.agregaralfinal(None)

        self.grafo_fisico = self._crear_grafo_fisico()
        self.info_vertice = ArregloDinamico()         # vértice de grafo_servicios -> (estación, servicio)
        self.grafo_servicios = self._crear_grafo_servicios()
        self.grafo_transbordos = self._crear_grafo_transbordos()
        self._indice_nombres = self._crear_indice_nombres()

        # Memoria de Dijkstra (D4, perezoso): posición = estación de origen -> (dist, pred) o None
        self._arboles = _arreglo(self.num_estaciones, None)
        self._despacho = None                         # (dist, pred) del Dijkstra desde los portales

    # ------------------------------------------------------------
    # Consultas simples
    # ------------------------------------------------------------

    def nombre(self, estacion: int) -> str:
        """Nombre oficial de la estación. O(1)."""
        return self._nombres.posicion(estacion)

    def codigo(self, servicio: int) -> str:
        """Código del servicio (por ejemplo, 'B28'). O(1)."""
        return self._codigos.posicion(servicio)

    def dibujo_estacion(self, estacion: int) -> tuple:
        """(lat, lon, zona, color de la zona, es_portal) de la estación, para el mapa. O(1)."""
        return self._dibujo_estacion.posicion(estacion)

    def dibujo_servicio(self, servicio: int) -> tuple:
        """(nombre, color, color del texto) del servicio, para el mapa. O(1)."""
        return self._dibujo_servicio.posicion(servicio)

    def paradas(self, servicio: int) -> ArregloDinamico | None:
        """Estaciones del servicio en orden, o None si no está activo. No se modifica. O(1)."""
        return self._paradas.posicion(servicio)

    def buscar(self, texto: str) -> ArregloDinamico:
        """
        Estaciones cuyo nombre EMPIEZA por 'texto' (sin tildes ni mayúsculas), ordenadas por
        nombre. Con el AVL de nombres (D6): rango(prefijo, prefijo + el carácter más alto).
        O(log V + k), con k resultados.
        """
        prefijo = normalizar(texto)
        hallados = self._indice_nombres.rango(prefijo, prefijo + "￿")
        ids = ArregloDinamico()
        for i in range(hallados.tamano()):
            _clave, estacion = hallados.posicion(i)
            ids.agregaralfinal(estacion)
        return ids

    def alcance(self, origen: int, paradas: int) -> ArregloDinamico:
        """
        Estaciones a 'paradas' tramos o menos de 'origen' (BFS con límite en grafo_fisico).
        Devuelve un ArregloDinamico de (estación, tramos), en orden de id. Cuenta tramos, no
        minutos. O(V + E).
        """
        distancia, _pred = bfs(self.grafo_fisico, origen, limite=paradas)
        resultado = ArregloDinamico()
        for v in range(distancia.tamano()):
            if distancia.posicion(v) != INFINITO:
                resultado.agregaralfinal((v, distancia.posicion(v)))
        return resultado

    def menos_buses(self, origen: int, destino: int) -> tuple:
        """
        Itinerario con MENOS BUSES (BFS en grafo_transbordos). Devuelve (segundos, tramos):
          - tramos: Cola de (servicio, estación donde bajar); buses = tramos.tamano();
          - segundos: el tiempo de ESA opción (espera + viaje de cada tramo), para mostrarlo
            al lado del de menor tiempo. BFS no desempata por tiempo (E2.5, punto 4).
        Si no hay camino: (INFINITO, Cola vacía). O(V + E) más buscar el servicio de cada tramo.
        """
        distancia, pred = bfs(self.grafo_transbordos, origen)
        cambios = reconstruir_camino(pred, distancia, destino)   # estaciones donde se cambia de bus
        tramos = Cola()
        if cambios.esta_vacio():
            return INFINITO, tramos
        total = 0
        for i in range(cambios.tamano() - 1):
            u, v = cambios.posicion(i), cambios.posicion(i + 1)
            servicio, segundos = self._servicio_mas_rapido(u, v)
            tramos.agregar((servicio, v))
            total += segundos
        return total, tramos

    def _servicio_mas_rapido(self, u: int, v: int) -> tuple:
        """
        Entre los servicios activos que pasan por u y DESPUÉS por v, el de menor
        (medio intervalo + viaje de u a v). Devuelve (servicio, segundos). O(S · L).
        """
        mejor, mejor_segundos = SIN_SERVICIO, INFINITO
        for i in range(self.activos.tamano()):
            s = self.activos.posicion(i)
            paradas = self._paradas.posicion(s)
            iu, iv = paradas.buscar(u), paradas.buscar(v)
            if iu == -1 or iv == -1 or iu >= iv:
                continue
            segundos = self._intervalo.posicion(s) / 2
            for k in range(iu, iv):
                segundos += self._segundos.posicion(s).posicion(k)
            if segundos < mejor_segundos:
                mejor, mejor_segundos = s, segundos
        return mejor, mejor_segundos


    def validar(self) -> None:
        """
        Revisa que grafo_fisico y grafo_servicios sean FUERTEMENTE CONEXOS (de cualquier
        estación se llega a cualquier otra). Si alguno no lo es, lanza ValueError con los
        nombres de las estaciones que fallan. O(V + E).
        """
        for nombre_grafo, grafo in (
            ("fisico", self.grafo_fisico),
            ("de servicios", self.grafo_servicios)
        ):
            if es_fuertemente_conexo(grafo):
                continue
            
            ida = dfs(grafo, 0)
            vuelta = dfs(grafo.invertido(), 0)
            
            nombres_fallidos = []
            for e in range(self.num_estaciones):
                if not ida.contiene(e) or not vuelta.contiene(e):
                    nombres_fallidos.append(self.nombre(e))
            
            raise ValueError(
                f"El grafo {nombre_grafo} no es fuertemente conexo: "
                f"revisar {', '.join(nombres_fallidos)}"
            )


    def itinerario(self, origen: int, destino: int) -> tuple:
        """
        Itinerario de MENOR TIEMPO de 'origen' a 'destino' (estaciones), con Dijkstra en
        grafo_servicios. Devuelve (segundos, tramos):
          - segundos: tiempo total (esperas + viajes); INFINITO si no hay camino;
          - tramos: Cola de tuplas (servicio, estación donde bajar), en orden.
        """
        if self._arboles.posicion(origen) is None:
            fuentes = ArregloDinamico()
            fuentes.agregaralfinal(origen)
            self._arboles.cambiarposicion(origen, dijkstra(self.grafo_servicios, fuentes))
        
        dist, pred = self._arboles.posicion(origen)
        camino = reconstruir_camino(pred, dist, destino)
        
        tramos = Cola()
        servicio_actual = SIN_SERVICIO
        
        for i in range(camino.tamano()):
            w = camino.posicion(i)
            estacion, servicio = self.info_vertice.posicion(w)
            
            if servicio != SIN_SERVICIO:
                servicio_actual = servicio
            elif servicio_actual != SIN_SERVICIO:
                tramos.agregar((servicio_actual, estacion))
                servicio_actual = SIN_SERVICIO
        
        return dist.posicion(destino), tramos


    def despacho(self, estacion: int) -> tuple:
        """
        ¿Desde qué portal sale el expreso hacia 'estacion'? Dijkstra en grafo_fisico con
        TODOS los portales como fuentes: dist[v] = segundos desde el portal más cercano.
        Devuelve (portal, segundos). Si la estación es un portal: (ella misma, 0).
        """
        if self._despacho is None:
            self._despacho = dijkstra(self.grafo_fisico, self.portales)

        dist, pred = self._despacho

        v = estacion
        while pred.posicion(v) != -1:
            v = pred.posicion(v)

        return v, dist.posicion(estacion)

    # ------------------------------------------------------------
    # Construcción (IA)
    # ------------------------------------------------------------

    def _crear_grafo_fisico(self) -> Grafo:
        """
        grafo_fisico: una arista por pareja (u, v) con el MENOR tiempo entre los servicios
        activos que van de u a v sin parar. Primero se juntan los candidatos de cada u en un
        ArregloDinamico y después se agregan las aristas. O(E · grado).
        """
        candidatos = ArregloDinamico()                # u -> ArregloDinamico de (v, segundos)
        for _ in range(self.num_estaciones):
            candidatos.agregaralfinal(ArregloDinamico())
        for i in range(self.activos.tamano()):
            s = self.activos.posicion(i)
            paradas, segundos = self._paradas.posicion(s), self._segundos.posicion(s)
            for k in range(paradas.tamano() - 1):
                u, v, seg = paradas.posicion(k), paradas.posicion(k + 1), segundos.posicion(k)
                lista = candidatos.posicion(u)
                j = 0
                while j < lista.tamano() and lista.posicion(j)[0] != v:
                    j += 1
                if j == lista.tamano():
                    lista.agregaralfinal((v, seg))
                elif seg < lista.posicion(j)[1]:
                    lista.cambiarposicion(j, (v, seg))   # se queda el tramo más rápido

        grafo = Grafo()
        for _ in range(self.num_estaciones):
            grafo.agregar_vertice()
        for u in range(self.num_estaciones):
            lista = candidatos.posicion(u)
            for j in range(lista.tamano()):
                v, seg = lista.posicion(j)
                grafo.agregar_arista(u, v, seg)
        return grafo

    def _crear_grafo_servicios(self) -> Grafo:
        """
        grafo_servicios: primero las estaciones (mismo id) y luego un vértice por cada
        parada de cada servicio activo. Llena info_vertice. O(V + E).
        """
        grafo = Grafo()
        for e in range(self.num_estaciones):
            grafo.agregar_vertice()
            self.info_vertice.agregaralfinal((e, SIN_SERVICIO))
        for i in range(self.activos.tamano()):
            s = self.activos.posicion(i)
            paradas, segundos = self._paradas.posicion(s), self._segundos.posicion(s)
            espera = self._intervalo.posicion(s) / 2     # supuesto: medio intervalo
            primero = grafo.cantidad_vertices()          # id del vértice de la parada 0 de s
            for k in range(paradas.tamano()):
                grafo.agregar_vertice()
                self.info_vertice.agregaralfinal((paradas.posicion(k), s))
            ultimo = paradas.tamano() - 1
            for k in range(paradas.tamano()):
                estacion, vertice = paradas.posicion(k), primero + k
                if k < ultimo:
                    grafo.agregar_arista(vertice, vertice + 1, segundos.posicion(k))   # viaje
                    grafo.agregar_arista(estacion, vertice, espera)                     # abordar
                if k > 0:
                    grafo.agregar_arista(vertice, estacion, 0)                          # bajar
        return grafo

    def _crear_grafo_transbordos(self) -> Grafo:
        """
        grafo_transbordos: u -> v si algún servicio activo pasa por u y después por v.
        existe_arista evita parejas repetidas. O(Σ L² · grado).
        """
        grafo = Grafo()
        for _ in range(self.num_estaciones):
            grafo.agregar_vertice()
        for i in range(self.activos.tamano()):
            paradas = self._paradas.posicion(self.activos.posicion(i))
            for a in range(paradas.tamano()):
                for b in range(a + 1, paradas.tamano()):
                    u, v = paradas.posicion(a), paradas.posicion(b)
                    if u != v and not grafo.existe_arista(u, v):
                        grafo.agregar_arista(u, v, 1)
        return grafo

    def _crear_indice_nombres(self) -> ArbolAVL:
        """AVL con clave = nombre normalizado y valor = id (D6). O(V log V)."""
        indice = ArbolAVL()
        for e in range(self.num_estaciones):
            indice.insertar(normalizar(self.nombre(e)), e)
        return indice
