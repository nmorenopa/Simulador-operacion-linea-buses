# Guía de Santiago: BFS + reconstruir camino + integración

> Tu `recorridos.py` solo importa `ArregloDinamico`, `Cola` y `Pila`, y se prueba con el `GrafoFalso`. Además escribes la prueba de integración y unes la documentación al final.

## A. Contrato único (los tres lo siguen tal cual)

Raíz del repo: `Simulador-operacion-linea-buses/`. Los imports son por módulo (`from estructuras.pila import Pila`). **Nadie edita `estructuras/__init__.py`.** Regla de oro: ningún archivo tuyo importa el archivo de otro; solo usa estructuras que ya existen.

### A.1 Nombres reales de lo que ya existe (corrige la guía de teoría)

| Estructura | Usa estos nombres | Ojo |
|---|---|---|
| `ArregloDinamico` | `agregaralfinal(x)`, `posicion(k)`, `cambiarposicion(k, x)`, `tamano()`, `esta_vacio()` | **No uses `insertar` ni `borrarposicion`**: ahora cambian el orden. El orden de los vecinos depende de `agregaralfinal`. |
| `Cola` | `agregar`, `borrar`, `esta_vacio()`, `tamano()` | `borrar()` devuelve `None` si está vacía: revisa `esta_vacio()` antes. |
| `Pila` | `apilar`, `desapilar`, `esta_vacio()`, `tamano()` | Igual: `desapilar()` devuelve `None` si está vacía. |
| `Monticulo("minimos")` | `insertar(x)`, `extraer_raiz()`, `esta_vacio()`, `tamano()` | Compara tuplas: `(distancia, id)` funciona porque ambos son números. |

Los vértices son enteros desde 0, y **0 es un vértice válido**: nunca escribas `if u:`; compara con `-1` o con `is not None`.

### A.2 Quién crea qué

| Dueño | Archivos (solo él los toca) |
|---|---|
| **Pablo** | `estructuras/grafo.py`, `estructuras/conectividad.py`, `tests/test_grafo.py`, `tests/test_conectividad.py`, `docs/grafos_pablo.md` |
| **Santiago** | `estructuras/recorridos.py`, `tests/test_recorridos.py`, `tests/test_integracion_grafos.py`, `docs/grafos_santiago.md` |
| **Nicolás** | `estructuras/caminos_minimos.py`, `tests/test_caminos_minimos.py`, `docs/grafos_nicolas.md` |

### A.3 Qué es un «grafo» para los algoritmos

| Método | Qué hace (simple) | Lo usan |
|---|---|---|
| `cantidad_vertices()` | Cuántas estaciones hay (V) | BFS, DFS, Dijkstra |
| `vecinos(u)` | `ArregloDinamico` de tuplas `(destino, peso)`: a dónde puedo ir desde u. **No se modifica.** | BFS, DFS, Dijkstra |
| `invertido()` | Grafo nuevo con las flechas al revés | solo `es_fuertemente_conexo` |

### A.4 Firmas y qué devuelve cada función

| Función | Archivo | Devuelve (simple) |
|---|---|---|
| `bfs(grafo, origen, limite=None)` | `recorridos.py` | `(distancia, predecesor)`: dos `ArregloDinamico` de tamaño V. `distancia[v]` = cuántas aristas hay hasta v; `predecesor[v]` = de dónde llegué a v. |
| `reconstruir_camino(pred, dist, destino)` | `recorridos.py` | `ArregloDinamico` con el camino de la fuente al destino; vacío si no se puede llegar. |
| `dfs(grafo, origen)` | `conectividad.py` | `ArregloDinamico` con los vértices en el orden en que se visitaron. |
| `es_fuertemente_conexo(grafo)` | `conectividad.py` | `True` o `False`. |
| `dijkstra(grafo, fuentes)` | `caminos_minimos.py` | `(dist, pred)`. `fuentes` es un `ArregloDinamico` de enteros, incluso con una sola fuente. |

Reglas comunes: cada archivo define su propia `INFINITO = float("inf")` y su propio helper privado `_crear_arreglo(n, valor)`; sin predecesor vale `-1`; un origen inexistente lanza `IndexError` (sale solo al usar `posicion` o `cambiarposicion` con un índice fuera de rango).

### A.5 Grafo de ejemplo (el de §5.3): aristas **en este orden exacto**

`ARISTAS_EJEMPLO = [(0,1,4), (0,2,2), (1,3,5), (2,1,1), (2,3,8), (2,4,10), (3,4,2), (3,5,6), (4,5,2)]` con A=0, B=1, C=2, D=3, E=4, F=5.

| Prueba | Resultado esperado |
|---|---|
| `bfs` desde 0 | distancia `[0,1,1,2,2,3]`, pred `[-1,0,0,1,2,3]` |
| camino a F con BFS | `[0,1,3,5]` (3 aristas) |
| `bfs` desde 0 con `limite=1` | distancia `[0,1,1,inf,inf,inf]` |
| `dijkstra` fuentes `[0]` | dist `[0,3,2,8,10,12]`, pred `[-1,2,0,1,3,4]` |
| camino a F con Dijkstra | `[0,2,1,3,4,5]` (12 min) |
| `dijkstra` fuentes `[0,3]` | dist `[0,3,2,0,2,4]`, pred `[-1,2,0,-1,3,4]` |
| `dfs` desde 0 | `[0,2,4,5,3,1]` |
| `es_fuertemente_conexo` del ejemplo | `False` |
| `es_fuertemente_conexo` de 0→1, 1→2, 2→0 | `True` |

### A.6 Grafo falso para pruebas (cópialo en tu archivo de tests; Pablo no lo necesita)

```
from estructuras.arreglo_dinamico import ArregloDinamico

ARISTAS_EJEMPLO = [(0,1,4),(0,2,2),(1,3,5),(2,1,1),(2,3,8),(2,4,10),(3,4,2),(3,5,6),(4,5,2)]

class GrafoFalso:
    """Solo para pruebas: cumple el contrato mínimo."""
    def __init__(self, n, aristas):
        self._ady = ArregloDinamico()
        for _ in range(n):
            self._ady.agregaralfinal(ArregloDinamico())
        for u, v, peso in aristas:
            self._ady.posicion(u).agregaralfinal((v, peso))
    def cantidad_vertices(self):
        return self._ady.tamano()
    def vecinos(self, u):
        return self._ady.posicion(u)
```

Para comparar resultados usa `.mostrar()` (lista de Python): `assert dist.mostrar() == [0,1,1,2,2,3]`. Copia el estilo de `tests/test_pila.py` (unittest o pytest).

### A.7 Git (sin pisarse en main)

- `git add` solo de tus archivos, nunca `git add .`.
- `git pull --rebase origin main` antes de cada push; commits chicos.
- No toques archivos de otro ni `explicacion_estructuras.md` (solo Santiago, al final).
- Anota tu uso de IA en `docs/registro_uso_ia.md` en tu último commit (si hay conflicto, se dejan las dos líneas).


## B. Tu guía paso a paso

### B.1 Qué haces (en simple)

| Pieza | Qué hace | Complejidad |
|---|---|---|
| `bfs` | Explora por «ondas»: primero lo que está a 1 tramo, luego a 2… Da el camino con **menos aristas** | O(V+E) |
| `bfs` con `limite=k` | Igual, pero no se aleja más de k tramos | O(V+E) |
| `reconstruir_camino` | Arma el camino de la fuente al destino siguiendo `pred` hacia atrás y lo voltea con una pila | O(largo del camino) |
| Prueba de integración | Comprueba que las tres piezas reales encajan (BFS 15 min frente a Dijkstra 12 min) | — |

### B.2 Paso 1: crea `estructuras/recorridos.py` (boceto)

```
from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.cola import Cola
from estructuras.pila import Pila

INFINITO = float("inf")

def _crear_arreglo(n, valor):
    ...  # n posiciones llenas con `valor` (for + agregaralfinal)

def bfs(grafo, origen, limite=None):
    """Recorrido por anchura. Devuelve (distancia, predecesor)."""
    # 1) distancia = _crear_arreglo(V, INFINITO); predecesor = _crear_arreglo(V, -1)
    # 2) distancia[origen] = 0   (origen inexistente -> cambiarposicion lanza IndexError)
    # 3) cola = Cola(); agregar origen
    # 4) mientras la cola no esté vacía:
    #      u = cola.borrar()
    #      si limite no es None y distancia[u] >= limite: continue   (no se expande más)
    #      for cada (v, peso) en grafo.vecinos(u):                   (el peso se ignora)
    #          si distancia[v] == INFINITO:     # "descubrir" = marcar al ENCOLAR
    #              distancia[v] = distancia[u] + 1
    #              predecesor[v] = u
    #              cola.agregar(v)
    # 5) devolver distancia, predecesor
    ...

def reconstruir_camino(pred, dist, destino):
    """Camino de la fuente al destino; vacío si no es alcanzable."""
    # 1) si dist[destino] == INFINITO: devolver ArregloDinamico() vacío
    # 2) pila = Pila(); v = destino
    #    mientras v != -1: apilar v; v = pred[v]
    # 3) pasar la pila a un ArregloDinamico (el último apilado, la fuente, sale primero)
    # 4) devolver ese arreglo
    ...
```

### B.3 Paso 2: pruebas de `tests/test_recorridos.py` (con `GrafoFalso(6, ARISTAS_EJEMPLO)`)

| Caso | Esperado |
|---|---|
| `bfs` desde 0 | distancia `[0,1,1,2,2,3]`, pred `[-1,0,0,1,2,3]` |
| camino a F | `[0,1,3,5]` |
| `bfs` con `limite=1` | distancia `[0,1,1,inf,inf,inf]` |
| `reconstruir_camino` al propio origen | `[0]` |
| Vértice aislado | distancia `inf`; camino hacia él vacío |
| Origen inexistente | `IndexError` |

### B.4 Paso 3: prueba de integración `tests/test_integracion_grafos.py` (boceto)

La escribes desde el principio. **Va a fallar hasta que los tres hayan subido su parte**, y es normal.

```
from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.grafo import Grafo
from estructuras.recorridos import bfs, reconstruir_camino
from estructuras.caminos_minimos import dijkstra
from estructuras.conectividad import dfs, es_fuertemente_conexo

# 1) construir un Grafo REAL (dirigido) con 6 vértices y ARISTAS_EJEMPLO
# 2) bfs desde 0: camino a F = [0,1,3,5]
# 3) dijkstra con fuentes [0] (ArregloDinamico): dist[5] == 12 y camino [0,2,1,3,4,5]
# 4) comparar: BFS tiene menos aristas (3 frente a 5), Dijkstra menos tiempo (12 frente a 15)
# 5) dfs desde 0 == [0,2,4,5,3,1]  y  es_fuertemente_conexo(grafo) es False
# 6) dijkstra con fuentes [0,3]: dist == [0,3,2,0,2,4]
```

### B.5 Paso 4: documentación y cierre

- `docs/grafos_santiago.md`: por qué BFS usa cola y DFS pila, por qué BFS no da el menor tiempo, y para qué sirve reconstruir el camino.
- **Al final eres el único que pasa** los tres `docs/grafos_*.md` a `explicacion_estructuras.md`.
- Anota tu uso de IA en `registro_uso_ia.md`. Después haz el acople final (sección D).

### B.6 Cuidado con esto

- BFS ignora el peso: la distancia cuenta aristas.
- Marca como descubierto al **encolar**, no al sacar (si no, un vértice entra varias veces).
- Con `limite`, un vértice que no se expande deja a sus vecinos en `INFINITO`.
- `reconstruir_camino`: destino no alcanzable (`dist = INFINITO`) devuelve arreglo **vacío**.
- `pred` de la fuente es `-1`: es la condición de parada del bucle.
- `Cola.borrar()` devuelve `None` si está vacía: el `while not cola.esta_vacio()` te protege.

### B.7 Cuándo estás «listo»

<div class="check" markdown="1">

- `test_recorridos.py` en verde (incluida la variante `limite`)
- Docstrings con complejidad O(V+E) y O(largo del camino)
- `test_integracion_grafos.py` en verde después del acople
- `explicacion_estructuras.md` con la sección de grafos completa

</div>


## D. Acople final (cuando los tres hayan subido)

1. Todos: `git pull --rebase origin main`.
2. Corran todas las pruebas, incluida `test_integracion_grafos.py`.
3. Si algo falla, revisa según el síntoma:

| Síntoma | Quién revisa |
|---|---|
| `ImportError` en la integración | Nombre de archivo o de función distinto al contrato (A.2 y A.4) |
| `bfs` o `dijkstra` fallan solo con el `Grafo` real | Pablo: ¿`vecinos(u)` devuelve tuplas `(destino, peso)` en orden de inserción? |
| `es_fuertemente_conexo` falla | Pablo: `invertido()` |
| Caminos al revés o con `-1` dentro | Santiago: `reconstruir_camino` |
| Distancias distintas a A.5 | Nicolás: borrado perezoso y relajación |

4. Santiago une los tres `docs/grafos_*.md` en `explicacion_estructuras.md`.


## E. Preguntas de sustentación que te tocan

- ¿Por qué BFS usa cola y DFS usa pila? ¿Qué pasa si se cambian?
- ¿Por qué BFS no sirve para el menor tiempo? (15 frente a 12 minutos).
- ¿Cuánto cuesta calcular el itinerario de cada pasajero? (un Dijkstra por origen, guardado).

## F. Anexo: teoría de la guía de grafos

> **Nota:** esta teoría viene de la guía original. Donde diga `esta_vacia` o `longitud`, usa los nombres reales de la tabla A.1 (`esta_vacio()` y `tamano()`).

## 5. BFS — recorrido por anchura (`bfs`)

### 5.1 La idea

**Analogía:** una noticia que se riega por la red. Primero se enteran las estaciones a **1** tramo
del origen, luego todas las que están a **2**, luego a **3**… como las ondas cuando una piedra cae
en un charco. Por eso BFS encuentra el camino con **menos aristas** (no el más rápido: no mira los pesos).

La clave es una **Cola** (FIFO, la de la Fase 1): lo primero que se descubre es lo primero que se
explora, y así se respeta el orden por "ondas".

### 5.2 Pseudocódigo

```
bfs(grafo, origen):
    V = grafo.cantidad_vertices()
    distancia    = arreglo de V posiciones con INFINITO   # aristas desde el origen
    predecesor   = arreglo de V posiciones con -1         # de dónde llegué a cada vértice
    distancia[origen] = 0
    cola = Cola();  cola.agregar(origen)

    mientras la cola no esté vacía:
        u = cola.borrar()
        para cada (v, peso) en grafo.vecinos(u):        # el peso se ignora
            si distancia[v] == INFINITO:                # aún no descubierto
                distancia[v]  = distancia[u] + 1
                predecesor[v] = u
                cola.agregar(v)

    devolver distancia, predecesor
```

**Complejidad:** cada vértice entra a la cola **una vez** y cada arista se mira **una vez** →
**O(V + E)**.

**Pista:** "arreglo de V posiciones con INFINITO" = un `ArregloDinamico` al que se le hace
`agregaralfinal(float("inf"))` V veces, y luego `cambiarposicion(i, valor)` para actualizarlo.

**Variante para el simulador:** `bfs(grafo, origen, limite)` deja de meter vértices a la cola cuando
`distancia[u] == limite`. Responde "¿qué estaciones quedan a ≤ k paradas?" (endpoint `/api/alcance`).

### 5.3 Ejemplo para seguir a mano

Usaremos este grafo dirigido en §5, §6 y §7 (pesos en minutos, **de ejemplo**, no son datos reales):

```
A(0) → B(1) 4     A(0) → C(2) 2
B(1) → D(3) 5
C(2) → B(1) 1     C(2) → D(3) 8     C(2) → E(4) 10
D(3) → E(4) 2     D(3) → F(5) 6
E(4) → F(5) 2
```

BFS desde A (los vecinos se miran en el orden en que se agregaron):

| Paso | Sale de la cola | Descubre | Cola después |
|---|---|---|---|
| 1 | A | B (dist 1), C (dist 1) | B, C |
| 2 | B | D (dist 2) | C, D |
| 3 | C | E (dist 2) — B y D ya estaban | D, E |
| 4 | D | F (dist 3) — E ya estaba | E, F |
| 5 | E | — (F ya estaba) | F |
| 6 | F | — | vacía |

Resultado: A 0, B 1, C 1, D 2, E 2, F 3. Camino a F siguiendo predecesores: F ← D ← B ← A, o sea
**A → B → D → F** (3 aristas, pero 4 + 5 + 6 = **15 minutos**). Guarden este número para §7.


## 8. Reconstruir el camino (`reconstruir_camino`)

BFS y Dijkstra no devuelven el camino, sino `pred`: "a v llegué desde pred[v]". Para armarlo se va
del destino hacia atrás, lo que da el camino **al revés**. Una **Pila** lo voltea (lo último que se
apila es el origen, que sale primero):

```
reconstruir_camino(pred, destino):
    si destino no es alcanzable (dist = INFINITO): devolver arreglo vacío
    pila = Pila()
    v = destino
    mientras v != -1:
        pila.apilar(v)
        v = pred[v]
    camino = ArregloDinamico()
    mientras la pila no esté vacía:
        camino.agregaralfinal( pila.desapilar() )
    devolver camino           # de la fuente al destino
```

**Complejidad:** O(longitud del camino).

### 8.1 Guardar el resultado una sola vez (decisión D4)

Un Dijkstra desde el origen `o` resuelve el camino de `o` a **todos** los destinos a la vez: `pred`
forma un **árbol de caminos mínimos** con raíz en `o`. Por eso basta correrlo **una vez por estación
de origen** y guardar su `pred` en un `ArregloDinamico` donde la posición = estación de origen
(`None` mientras no se ha calculado). Todos los pasajeros que nazcan después en esa estación
reutilizan el árbol: el costo baja de "un Dijkstra por pasajero" a "como máximo uno por estación".
Esta tabla vive en el Simulador; el TDA no sabe de ella.

