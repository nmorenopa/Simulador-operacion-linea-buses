from typing import Any

from estructuras.arreglo_dinamico import ArregloDinamico


class Grafo:
    """
    Grafo con lista de adyacencia. Los vértices son enteros 0, 1, ..., V-1.

    Es GENÉRICO: no sabe nada de estaciones ni de buses (igual que el árbol de
    segmentos no sabe de alertas). Los nombres y datos de cada vértice los
    guarda el Simulador aparte, en un ArregloDinamico donde posición = id.

    Representación (lista de adyacencia):
        adyacencia: ArregloDinamico con una posición por vértice. En la
        posición u hay otro ArregloDinamico con las aristas que SALEN de u,
        guardadas como tuplas (destino, peso), en el orden en que se agregaron.

            0 -> [(1, 4), (2, 2)]
            1 -> []
            2 -> [(1, 1)]

    Por qué lista y no matriz: BFS, DFS y Dijkstra preguntan una y otra vez
    "¿cuáles son los vecinos de u?". Con lista eso cuesta O(grado(u)) y en
    total O(V + E); con matriz cada pregunta recorre una fila entera, O(V), y
    el total sube a O(V²). Además la matriz gasta O(V²) de memoria aunque casi
    todas las celdas estén vacías (la red real es dispersa).

    Errores (se deciden aquí, en un solo lugar):
      - IndexError si un vértice no existe.
      - ValueError si el peso es negativo (Dijkstra no funciona con pesos
        negativos, así que se rechazan al construir el grafo).

    Ojo: 0 es un vértice válido. Nunca escribir "if u:"; comparar con -1 o
    con "is not None".
    """

    def __init__(self, dirigido: bool = True) -> None:
        """Crea un grafo vacío (V = 0, E = 0). O(1)."""
        self.dirigido = dirigido
        self.adyacencia = ArregloDinamico()   # posición u -> ArregloDinamico de (destino, peso)
        self.num_aristas = 0

    def agregar_vertice(self) -> int:
        """
        Agrega un vértice sin aristas y devuelve su id (el siguiente entero
        libre: 0, 1, 2, ...). O(1) amortizado (por agregaralfinal).
        """
        self.adyacencia.agregaralfinal(ArregloDinamico())   # su lista de aristas, vacía
        return self.adyacencia.tamano() - 1

    def agregar_arista(self, u: int, v: int, peso: Any = 1) -> None:
        """
        Agrega la arista u -> v con su peso (y v -> u si el grafo NO es
        dirigido). O(1) amortizado.

        Una arista no dirigida guarda dos entradas (una en u y otra en v),
        pero cuenta UNA sola vez en cantidad_aristas(). Un lazo u -> u no
        dirigido guarda una sola entrada.

        Se valida TODO antes de tocar el grafo: si hay error, no queda nada
        a medias.
          - IndexError si u o v no existen.
          - ValueError si el peso es negativo.
        """
        self._validar(u)
        self._validar(v)
        if peso < 0:
            raise ValueError("El peso de una arista no puede ser negativo")

        self.adyacencia.posicion(u).agregaralfinal((v, peso))
        if not self.dirigido and u != v:
            self.adyacencia.posicion(v).agregaralfinal((u, peso))   # la de vuelta
        self.num_aristas += 1

    def vecinos(self, u: int) -> ArregloDinamico:
        """
        Devuelve el ArregloDinamico de tuplas (destino, peso) que salen de u,
        en orden de inserción. O(1).

        Devuelve el arreglo INTERNO (no una copia, para no gastar O(grado)):
        quien lo use solo lo lee; NO debe modificarlo desde afuera.
        IndexError si u no existe.
        """
        self._validar(u)
        return self.adyacencia.posicion(u)

    def grado_salida(self, u: int) -> int:
        """Cuántas aristas salen de u. O(1). IndexError si u no existe."""
        return self.vecinos(u).tamano()

    def existe_arista(self, u: int, v: int) -> bool:
        """
        True si hay una arista u -> v. O(grado(u)): recorre la lista de u.
        IndexError si u o v no existen.
        """
        self._validar(v)
        aristas = self.vecinos(u)          # valida u
        for i in range(aristas.tamano()):
            destino, _peso = aristas.posicion(i)
            if destino == v:
                return True
        return False

    def cantidad_vertices(self) -> int:
        """Cantidad de vértices (V). O(1)."""
        return self.adyacencia.tamano()

    def cantidad_aristas(self) -> int:
        """Cantidad de aristas (E); una no dirigida cuenta una vez. O(1)."""
        return self.num_aristas

    def esta_vacio(self) -> bool:
        """True si el grafo no tiene vértices (V = 0). O(1)."""
        return self.cantidad_vertices() == 0

    def invertido(self) -> "Grafo":
        """
        Devuelve un grafo NUEVO con todas las flechas al revés: por cada
        u -> v (peso) del original, el nuevo tiene v -> u (peso). O(V + E).
        El original no cambia.

        Lo usa es_fuertemente_conexo: "¿todos llegan a 0?" es lo mismo que
        "¿0 llega a todos en el grafo invertido?".

        El resultado siempre es dirigido. Si el original no es dirigido, cada
        arista ya está guardada en los dos sentidos, así que el invertido tiene
        las mismas conexiones (pero cuenta 2 aristas por cada no dirigida).
        """
        g = Grafo(dirigido=True)
        for _ in range(self.cantidad_vertices()):
            g.agregar_vertice()

        for u in range(self.cantidad_vertices()):
            aristas = self.adyacencia.posicion(u)
            for i in range(aristas.tamano()):
                v, peso = aristas.posicion(i)
                g.agregar_arista(v, u, peso)        # la flecha al revés
        return g

    def _validar(self, u: int) -> None:
        """Lanza IndexError si u no es un vértice (0 <= u < V). O(1)."""
        if u < 0 or u >= self.cantidad_vertices():
            raise IndexError("Vértice inexistente")
