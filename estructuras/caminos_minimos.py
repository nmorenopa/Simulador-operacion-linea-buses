from typing import Any

from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.monticulo import Monticulo


INFINITO = float("inf")   # Distancia de un vértice al que (todavía) no se llega


def _crear_arreglo(n: int, valor: Any) -> ArregloDinamico:
    """Crea un ArregloDinamico de n posiciones, todas con 'valor'. O(n)."""
    arreglo = ArregloDinamico()
    for _ in range(n):
        arreglo.agregaralfinal(valor)
    return arreglo


def dijkstra(grafo: Any, fuentes: ArregloDinamico) -> tuple[ArregloDinamico, ArregloDinamico]:
    """
    Camino de menor peso (menor tiempo) desde una o varias fuentes hasta todos
    los vértices, usando un Monticulo("minimos"). Devuelve (dist, pred):
      - dist[v]: menor peso para llegar a v desde la fuente más cercana;
                 INFINITO si no se puede llegar.
      - pred[v]: vértice desde el que se llega a v en ese camino; -1 si v es
                 una fuente o si no se puede llegar.

    Contrato del grafo (no importa ninguna clase Grafo, solo la usa):
      - cantidad_vertices(): cuántos vértices hay (V), numerados desde 0.
      - vecinos(u): ArregloDinamico de tuplas (destino, peso). No se modifica.
      - Pesos >= 0: los negativos ya los rechaza Grafo.agregar_arista.

    fuentes: ArregloDinamico de enteros, incluso si es una sola fuente.
      - Vacío: ValueError.
      - Una fuente que no existe: IndexError (lo lanza cambiarposicion).
    Con varias fuentes (p. ej. todos los portales), dist[v] es el tiempo desde
    la fuente más cercana; para saber cuál fue, se sigue pred hasta un -1.

    Borrado perezoso: el montículo no sabe "disminuir la clave" de un elemento.
    Cuando dist[v] mejora se inserta una tupla nueva (nueva_dist, v) y la vieja
    se queda adentro; al sacarla, si d > dist[u] ya no sirve y se descarta
    ANTES de relajar. Es la misma idea de la invalidación de las alertas.

    Empates: las tuplas (distancia, id) se comparan primero por distancia y,
    si empatan, por id (ambos números, así que nunca hay TypeError).

    Complejidad: O(E log V).
      Cada arista relajada mete a lo sumo una tupla: como máximo E + (fuentes)
      tuplas, y cada insertar/extraer_raiz cuesta O(log E). Total O(E log E),
      que es O(E log V) porque E <= V² y log V² = 2 log V.
      Crear dist y pred cuesta O(V).
    """
    if fuentes.esta_vacio():
        raise ValueError("Dijkstra necesita al menos una fuente")

    cantidad = grafo.cantidad_vertices()
    dist = _crear_arreglo(cantidad, INFINITO)
    pred = _crear_arreglo(cantidad, -1)
    monticulo = Monticulo("minimos")

    # Todas las fuentes arrancan en 0 y entran al montículo
    for i in range(fuentes.tamano()):
        s = fuentes.posicion(i)
        dist.cambiarposicion(s, 0)          # IndexError si s no es un vértice
        monticulo.insertar((0, s))

    while not monticulo.esta_vacio():
        d, u = monticulo.extraer_raiz()     # El vértice "mojado" de menor tiempo

        if d > dist.posicion(u):
            continue                        # Tupla vieja (obsoleta): se descarta sin relajar

        vecinos = grafo.vecinos(u)
        for j in range(vecinos.tamano()):
            v, peso = vecinos.posicion(j)
            nueva = d + peso
            if nueva < dist.posicion(v):     # Relajar: por u se llega más rápido a v
                dist.cambiarposicion(v, nueva)
                pred.cambiarposicion(v, u)
                monticulo.insertar((nueva, v))   # La tupla vieja de v queda y se descartará

    return dist, pred
