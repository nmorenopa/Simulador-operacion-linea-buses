# Guía de Nicolás: Dijkstra con montículo de mínimos

> Tu `caminos_minimos.py` solo importa `ArregloDinamico` y `Monticulo`, y se prueba con el `GrafoFalso`. No necesitas el código de Pablo ni el de Santiago.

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
| `dijkstra(grafo, fuentes)` | Calcula el menor tiempo desde una o varias estaciones de partida hasta todas las demás | O(E log V) |
| Relajar una arista | Si por u llego más rápido a v, actualizo la distancia de v | O(1) |
| Borrado perezoso | El montículo no puede «bajar» una clave: meto una tupla nueva y descarto las viejas al sacarlas | — |
| Varias fuentes | Con todos los portales como fuentes, `dist[v]` es el tiempo desde el portal más cercano | — |

### B.2 Paso 1: crea `estructuras/caminos_minimos.py` (boceto)

```
from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.monticulo import Monticulo

INFINITO = float("inf")

def _crear_arreglo(n, valor):
    ...  # n posiciones llenas con `valor` (for + agregaralfinal)

def dijkstra(grafo, fuentes):
    """Menor peso desde las fuentes. Devuelve (dist, pred). `fuentes`: ArregloDinamico de enteros."""
    # 1) dist = _crear_arreglo(V, INFINITO); pred = _crear_arreglo(V, -1)
    # 2) monticulo = Monticulo("minimos")
    # 3) for cada s en fuentes: dist[s] = 0; monticulo.insertar((0, s))
    # 4) mientras el montículo no esté vacío:
    #      d, u = monticulo.extraer_raiz()
    #      si d > dist[u]: continue            # tupla vieja: se descarta ANTES de relajar
    #      for cada (v, peso) en grafo.vecinos(u):
    #          nueva = d + peso
    #          si nueva < dist[v]:             # relajar
    #              dist[v] = nueva
    #              pred[v] = u
    #              monticulo.insertar((nueva, v))
    # 5) devolver dist, pred
    ...
```

### B.3 Paso 2: pruebas de `tests/test_caminos_minimos.py` (con `GrafoFalso`)

| Caso | Esperado |
|---|---|
| Ejemplo con fuentes `[0]` | dist `[0,3,2,8,10,12]`, pred `[-1,2,0,1,3,4]` |
| Camino a F (sigue `pred` a mano en el test, sin usar código de Santiago) | `[0,2,1,3,4,5]` |
| Fuentes `[0,3]` | dist `[0,3,2,0,2,4]`, pred `[-1,2,0,-1,3,4]` |
| Vértice aislado | dist `inf`, pred `-1` |
| Dos aristas 0→1 con pesos 5 y 2 | dist[1] = 2 |
| Arista de peso 0 | funciona |
| Un solo vértice sin aristas | dist `[0]`, pred `[-1]` |
| Fuente inexistente | `IndexError` |

### B.4 Paso 3: documentación y cierre

- `docs/grafos_nicolas.md`: por qué Dijkstra necesita el montículo de mínimos, cómo funciona el borrado perezoso (igual que la invalidación de las alertas), y por qué O(E log V).
- Anota tu uso de IA en `registro_uso_ia.md`. Después haz el acople final (sección D).

### B.5 Cuidado con esto

- Las tuplas se comparan por distancia y, si empatan, por id (D = 3 antes que E = 4). Es correcto.
- Descarta la tupla vieja (`d > dist[u]`) **antes** de relajar, o recalculas de más.
- Marca todas las fuentes con distancia 0 y mételas al montículo.
- Para saber de qué portal viene un vértice, se sigue `pred` hasta llegar a uno con `pred = -1`.
- Pesos negativos: ya los rechaza `Grafo.agregar_arista` (Pablo); tú no los revisas.
- Usa `v` y `u` como enteros; no uses `if u:` (el 0 es válido).

### B.6 Cuándo estás «listo»

<div class="check" markdown="1">

- `test_caminos_minimos.py` en verde (incluidas varias fuentes)
- Docstring con O(E log V) y explicación del borrado perezoso
- `docs/grafos_nicolas.md` subido y registro de IA al día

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

- ¿Cómo hacen Dijkstra sin «disminuir clave»? (borrado perezoso, igual que las alertas).
- ¿Por qué no admite pesos negativos?
- ¿Cómo se modela un transbordo? (bajar + abordar, con peso de medio intervalo).

## F. Anexo: teoría de la guía de grafos

> **Nota:** esta teoría viene de la guía original. Donde diga `esta_vacia` o `longitud`, usa los nombres reales de la tabla A.1 (`esta_vacio()` y `tamano()`).

## 7. Dijkstra — camino de menor peso (`dijkstra`)

### 7.1 La idea

**Analogía:** el agua que se riega desde el origen por tubos, cada tubo tarda un tiempo distinto.
El agua llega a cada estación **primero por el camino más rápido**. Dijkstra simula eso: en cada
paso toma, de todas las estaciones "mojadas" pero no cerradas, **la de menor tiempo**, la da por
definitiva y riega a sus vecinos.

"Tomar la de menor tiempo" una y otra vez es exactamente lo que hace un **montículo de mínimos**:
el `Monticulo("minimos")` de la Fase 2, que hoy está probado pero sin uso.

### 7.2 Relajar una arista

La operación básica. Si conozco un camino a u de `dist[u]` y hay arista u → v con peso p:

```
si dist[u] + p < dist[v]:      # encontré una forma más rápida de llegar a v
    dist[v] = dist[u] + p
    pred[v] = u
```

### 7.3 Pseudocódigo (con borrado perezoso)

Nuestro montículo no tiene "disminuir la clave de un elemento". La solución estándar: cuando
`dist[v]` mejora, se **inserta otra tupla** `(nueva_dist, v)` y, al sacar, se **descarta la tupla
vieja** si ya no coincide con `dist[v]`. Es la **misma idea de la invalidación perezosa** que ya
usan en las alertas del montículo de máximos (`_alerta_valida`): conviene decirlo así en la sustentación.

```
dijkstra(grafo, fuentes):                 # fuentes: uno o varios vértices de partida
    dist = arreglo de V con INFINITO
    pred = arreglo de V con -1
    monticulo = Monticulo("minimos")
    para cada s en fuentes:
        dist[s] = 0
        monticulo.insertar( (0, s) )      # las tuplas se comparan primero por distancia

    mientras el montículo no esté vacío:
        (d, u) = monticulo.extraer_raiz()
        si d > dist[u]: continuar         # tupla vieja (obsoleta): se descarta
        para cada (v, peso) en grafo.vecinos(u):
            si d + peso < dist[v]:        # relajar
                dist[v] = d + peso
                pred[v] = u
                monticulo.insertar( (dist[v], v) )

    devolver dist, pred
```

**Complejidad:** cada arista puede meter una tupla → como máximo E tuplas; cada inserción o
extracción cuesta O(log E) → **O(E log E)**, que es lo mismo que **O(E log V)** (porque E ≤ V² y
log V² = 2 log V). Se escribe así en `explicacion_estructuras.md`.

**Varias fuentes:** con todos los portales en `fuentes`, `dist[v]` es el tiempo desde **el portal
más cercano** a v. Eso reemplaza a `_portal_mas_cercano` de la Fase 2 (que recorría el anillo) con
un solo cálculo. Para saber **cuál** portal fue, se sigue `pred` hasta llegar a un vértice con `pred = -1`.

### 7.4 Ejemplo para seguir a mano (grafo de §5.3, desde A)

| Paso | Sale del montículo | ¿Válida? | Relaja | dist después (A B C D E F) |
|---|---|---|---|---|
| 0 | — | — | inserta (0, A) | 0 ∞ ∞ ∞ ∞ ∞ |
| 1 | (0, A) | sí | B = 4, C = 2 | 0 4 2 ∞ ∞ ∞ |
| 2 | (2, C) | sí | B = 3 (mejora), D = 10, E = 12 | 0 3 2 10 12 ∞ |
| 3 | (3, B) | sí | D = 8 (mejora) | 0 3 2 8 12 ∞ |
| 4 | (4, B) | **no** (4 > 3) | — | igual |
| 5 | (8, D) | sí | E = 10 (mejora), F = 14 | 0 3 2 8 10 14 |
| 6 | (10, D) | **no** (10 > 8) | — | igual |
| 7 | (10, E) | sí | F = 12 (mejora) | 0 3 2 8 10 12 |
| 8 | (12, E) | **no** | — | igual |
| 9 | (12, F) | sí | (sin vecinos) | igual |
| 10 | (14, F) | **no** | — | final |

(En los pasos 6 y 7 hay dos tuplas con distancia 10: `(10, D)` sale primero porque, si empatan en
distancia, la tupla compara el id y D = 3 < E = 4. Lo mismo pasa en los pasos 8 y 9 con 12.)

Camino a F: F ← E ← D ← B ← C ← A → **A → C → B → D → E → F**, 5 aristas y **12 minutos**.

**Comparación con BFS:** BFS dio A → B → D → F, 3 aristas pero 15 minutos. **Menos paradas no es lo
mismo que menos tiempo.** Esa diferencia es la que mostrará el planificador de la web: "menos
transbordos" (BFS) frente a "menor tiempo" (Dijkstra).

### 7.5 Por qué no admite pesos negativos

Dijkstra da por definitivo un vértice cuando lo saca. Si existiera una arista negativa más adelante,
podría aparecer después un camino más corto a un vértice ya cerrado, y el algoritmo no lo corregiría.
Tiempos de viaje y esperas nunca son negativos, por eso el `Grafo` lo prohíbe desde `agregar_arista`.


### 8.1 Guardar el resultado una sola vez (decisión D4)

Un Dijkstra desde el origen `o` resuelve el camino de `o` a **todos** los destinos a la vez: `pred`
forma un **árbol de caminos mínimos** con raíz en `o`. Por eso basta correrlo **una vez por estación
de origen** y guardar su `pred` en un `ArregloDinamico` donde la posición = estación de origen
(`None` mientras no se ha calculado). Todos los pasajeros que nazcan después en esa estación
reutilizan el árbol: el costo baja de "un Dijkstra por pasajero" a "como máximo uno por estación".
Esta tabla vive en el Simulador; el TDA no sabe de ella.
