# Guía de Pablo: TDA Grafo + DFS + conectividad

> Tu `grafo.py` solo importa `ArregloDinamico`; tu `conectividad.py` solo importa `Pila` y `ArregloDinamico`. No necesitas nada de Santiago ni de Nicolás.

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
| `agregar_vertice()` | Agrega una estación nueva y te dice su número | O(1) |
| `agregar_arista(u, v, peso=1)` | Anota que desde u se puede ir a v (y de v a u si el grafo no es dirigido) | O(1) |
| `vecinos(u)` | Te da la lista de a dónde puedes ir desde u | O(1) |
| `existe_arista(u, v)` | Responde si hay un tramo directo de u a v | O(grado) |
| `invertido()` | Copia del grafo con todas las flechas al revés | O(V+E) |
| `dfs` | Explora hasta el fondo y dice a qué se puede llegar | O(V+E) |
| `es_fuertemente_conexo` | Responde si de cualquier estación se llega a cualquier otra | O(V+E) |

### B.2 Paso 1: crea `estructuras/grafo.py` (boceto)

```
from estructuras.arreglo_dinamico import ArregloDinamico

class Grafo:
    """Grafo con lista de adyacencia. Vértices = enteros 0..V-1."""
    def __init__(self, dirigido: bool = True) -> None:
        self.dirigido = dirigido
        self.adyacencia = ArregloDinamico()   # posición u -> ArregloDinamico de (destino, peso)
        self.num_aristas = 0

    def agregar_vertice(self) -> int:
        # 1) agregaralfinal( ArregloDinamico() )
        # 2) devolver tamano() - 1
        ...

    def agregar_arista(self, u, v, peso=1) -> None:
        # 1) validar u y v con self._validar -> IndexError si no existen
        # 2) si peso < 0 -> ValueError
        # 3) adyacencia.posicion(u).agregaralfinal((v, peso))
        # 4) si NO es dirigido y u != v: lo mismo al revés (v -> u)
        # 5) num_aristas += 1   (una arista no dirigida cuenta UNA vez)
        ...

    def vecinos(self, u): ...           # validar u y devolver adyacencia.posicion(u)
    def grado_salida(self, u): ...      # vecinos(u).tamano()
    def existe_arista(self, u, v): ...  # for sobre vecinos(u); comparar destino con v
    def cantidad_vertices(self): ...
    def cantidad_aristas(self): ...
    def esta_vacio(self): ...           # cantidad_vertices() == 0
    def invertido(self):
        # g = Grafo(dirigido=True); crear V vértices
        # para cada u y cada (v, peso) en vecinos(u): g.agregar_arista(v, u, peso)
        ...

    def _validar(self, u) -> None:
        # si u < 0 o u >= cantidad_vertices(): raise IndexError("Vértice inexistente")
        ...
```

### B.3 Paso 2: pruebas de `tests/test_grafo.py` (usa tu `Grafo` real)

| Caso | Esperado |
|---|---|
| Grafo vacío | `esta_vacio()` es `True` |
| `agregar_vertice` tres veces | devuelve 0, 1, 2 |
| Arista dirigida 0→1 | `existe_arista(0,1)` es `True`; `existe_arista(1,0)` es `False` |
| Arista no dirigida 0–1 | existen las dos; `cantidad_aristas()` es 1 |
| Vértice inexistente | `IndexError` |
| Peso negativo | `ValueError` |
| `invertido()` del ejemplo A.5 | `existe_arista(1,0)` es `True`; `existe_arista(0,1)` es `False` |

### B.4 Paso 3: crea `estructuras/conectividad.py` (boceto)

```
from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.pila import Pila

def _crear_arreglo(n, valor):
    ...  # ArregloDinamico con n posiciones llenas con `valor` (for + agregaralfinal)

def dfs(grafo, origen):
    """Visita en profundidad con Pila (sin recursión). Devuelve el orden de visita."""
    # 1) visitado = _crear_arreglo(V, False); orden = ArregloDinamico(); pila = Pila()
    # 2) apilar el origen
    # 3) mientras la pila no esté vacía:
    #      u = desapilar
    #      si visitado[u]: continue            (pudo apilarse dos veces)
    #      marcar visitado[u] = True y agregar u a `orden`
    #      vecs = grafo.vecinos(u)
    #      for i in range(vecs.tamano()):
    #          v, peso = vecs.posicion(i)
    #          si v no está visitado: apilar v
    # 4) devolver orden
    ...

def es_fuertemente_conexo(grafo) -> bool:
    # 1) si V == 0: True
    # 2) si dfs(grafo, 0) no visita los V vértices (orden.tamano() != V): False
    # 3) si dfs(grafo.invertido(), 0) no visita los V: False
    # 4) True
    ...
```

### B.5 Paso 4: pruebas de `tests/test_conectividad.py`

| Caso | Esperado |
|---|---|
| `dfs` desde 0 en el ejemplo A.5 | `[0,2,4,5,3,1]` |
| `es_fuertemente_conexo` del ejemplo | `False` |
| Ciclo 0→1→2→0 | `True` |
| Grafo vacío | `True` |
| Un vértice aislado más | `False` |

### B.6 Paso 5: documentación y cierre

- `docs/grafos_pablo.md`: por qué lista de adyacencia y no matriz, cómo funciona DFS con pila, cómo se sabe que la red está conectada, y las complejidades.
- Anota tu uso de IA en `registro_uso_ia.md`. Después haz el acople final (sección D).

### B.7 Cuidado con esto

- Una arista **no dirigida** crea dos entradas pero cuenta **una sola vez**.
- `vecinos(u)` devuelve el arreglo interno (no copia): documenta que no se modifica desde afuera.
- No uses `insertar` ni `borrarposicion` del arreglo: cambian el orden.
- En DFS un vértice puede apilarse dos veces: ignóralo si ya fue visitado.

### B.8 Cuándo estás «listo»

<div class="check" markdown="1">

- `test_grafo.py` y `test_conectividad.py` en verde
- Docstrings con complejidad en cada método
- DFS sin recursión
- `docs/grafos_pablo.md` subido y registro de IA al día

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

- ¿Por qué lista de adyacencia y no matriz? (O(V+E) frente a O(V²) en un grafo disperso).
- ¿Cómo saben que la red está conectada? (DFS en el grafo y en el invertido).
- ¿Por qué DFS usa pila? ¿Qué pasa si se cambia por cola?

## F. Anexo: teoría de la guía de grafos

> **Nota:** esta teoría viene de la guía original. Donde diga `esta_vacia` o `longitud`, usa los nombres reales de la tabla A.1 (`esta_vacio()` y `tamano()`).

## 3. Dos formas de guardar un grafo en memoria

### 3.1 Matriz de adyacencia

Una tabla V × V: en la celda [u][v] va el peso de la arista u → v, o "nada".

```
        A    B    C
   A    –    4    2
   B    –    –    –
   C    –    1    –
```

- ¿Existe u → v? **O(1)**, se mira la celda.
- ¿Quiénes son los vecinos de u? **O(V)**: hay que recorrer toda la fila.
- Memoria: **O(V²)**, aunque casi todas las celdas estén vacías.

### 3.2 Lista de adyacencia ← **la que usaremos**

Un arreglo con una posición por vértice. En cada posición, la lista de aristas que **salen** de
ese vértice, como parejas `(destino, peso)`.

```
   0 (A) → [(1, 4), (2, 2)]
   1 (B) → []
   2 (C) → [(1, 1)]
```

- ¿Vecinos de u? **O(1)** para obtener la lista, y se recorre en O(grado(u)).
- ¿Existe u → v? O(grado(u)), recorriendo la lista de u.
- Memoria: **O(V + E)**.

**Por qué esta (lo tienen que poder decir en la sustentación):** BFS, DFS y Dijkstra hacen todos lo
mismo una y otra vez: "dame los vecinos de u". Con lista de adyacencia eso es directo, y en total
recorren cada arista una sola vez → O(V + E). Con matriz, cada "dame los vecinos" cuesta O(V) y el
total sube a O(V²). Además, el grafo de servicios (§9) tiene unos 2.500 vértices: la matriz tendría
2.500² ≈ **6,25 millones** de celdas, casi todas vacías.

**Analogía:** la matriz es una tabla gigante con todas las combinaciones de estaciones; la lista de
adyacencia es el letrero de cada estación que dice "desde aquí puede ir a…".


## 4. TDA `Grafo` — `estructuras/grafo.py`

### 4.1 Qué es (el contrato)

Un grafo **genérico**: los vértices son enteros `0, 1, 2, …, V-1` y no sabe nada de estaciones ni
de buses (igual que el árbol de segmentos no sabe de alertas). Los nombres y datos de cada vértice
los guarda el Simulador **aparte**, en un `ArregloDinamico` donde la posición = id del vértice.

| Operación | Qué hace | Complejidad |
|---|---|---|
| `Grafo(dirigido=True)` | Crea un grafo vacío | O(1) |
| `agregar_vertice() -> int` | Agrega un vértice y devuelve su id (el siguiente entero libre) | O(1) amortizado |
| `agregar_arista(u, v, peso=1)` | Agrega u → v (y v → u si no es dirigido) | O(1) amortizado |
| `vecinos(u) -> ArregloDinamico` | Lista de `(destino, peso)` que salen de u | O(1) |
| `grado_salida(u) -> int` | Cuántas aristas salen de u | O(1) |
| `existe_arista(u, v) -> bool` | ¿Hay arista u → v? | O(grado(u)) |
| `cantidad_vertices()`, `cantidad_aristas()` | Tamaños | O(1) |
| `invertido() -> Grafo` | Grafo con todas las flechas al revés (lo usa §6.3) | O(V + E) |
| `esta_vacio()` | ¿V = 0? | O(1) |

**Errores que debe lanzar** (las pruebas los van a revisar):

- `IndexError` si `u` o `v` no son vértices existentes.
- `ValueError` si el peso es negativo (Dijkstra no funciona con pesos negativos, §7.5). Se decide
  aquí, en un solo lugar.

### 4.2 Cómo se implementa

**Atributos:**

```
dirigido   : bool
adyacencia : ArregloDinamico   # posición u -> ArregloDinamico de tuplas (destino, peso)
num_aristas: int
```

**Pseudocódigo:**

```
agregar_vertice():
    adyacencia.agregaralfinal( ArregloDinamico() )   # lista vacía de aristas del nuevo vértice
    devolver adyacencia.tamano() - 1                 # su id

agregar_arista(u, v, peso = 1):
    validar que u y v estén entre 0 y cantidad_vertices() - 1   (si no: IndexError)
    validar peso >= 0                                            (si no: ValueError)
    adyacencia.posicion(u).agregaralfinal( (v, peso) )
    si no es dirigido y u != v:
        adyacencia.posicion(v).agregaralfinal( (u, peso) )
    num_aristas += 1          # una arista no dirigida cuenta UNA vez

vecinos(u):
    validar u
    devolver adyacencia.posicion(u)

existe_arista(u, v):
    para cada (destino, peso) en vecinos(u):
        si destino == v: devolver True
    devolver False

invertido():
    g = Grafo(dirigido = True)
    repetir cantidad_vertices() veces: g.agregar_vertice()
    para cada u, para cada (v, peso) en vecinos(u):
        g.agregar_arista(v, u, peso)        # la flecha al revés
    devolver g
```

**Pistas:**

- Ya tienen todo lo necesario: es un `ArregloDinamico` de `ArregloDinamico`. No hace falta ninguna
  estructura nueva por dentro.
- `vecinos(u)` devuelve el arreglo interno para no copiar (O(1)). Documenten que **no se debe
  modificar desde afuera**.
- ¿Aristas repetidas u → v? Para la red real no pasan (el script de datos deja una por pareja, con
  el menor tiempo). El TDA no las prohíbe: Dijkstra se queda sola con la mejor.

### 4.3 Pruebas que van a recibir (para que sepan qué se espera)

Grafo vacío; agregar vértices devuelve 0, 1, 2…; arista dirigida no crea la inversa; no dirigida sí,
y cuenta una sola vez; `IndexError` con vértice inexistente; `ValueError` con peso negativo;
`invertido()` del grafo de §5.3 tiene las mismas aristas al revés.


## 6. DFS — recorrido en profundidad (`dfs`)

### 6.1 La idea

**Analogía:** explorar un laberinto con un hilo. Se avanza por un pasillo **hasta el fondo**; cuando
no hay más salida, se devuelve (por el hilo) hasta la última bifurcación y prueba otro camino.

La clave es una **Pila** (LIFO, la de la Fase 1): lo último que se descubrió es lo primero que se
explora, y eso hace que el recorrido "se hunda" antes de abrirse. DFS **no** da caminos mínimos;
sirve para responder **"¿a qué puedo llegar?"**.

### 6.2 Pseudocódigo (versión con Pila, sin recursión)

Se usa la Pila en vez de recursión porque Python corta la recursión cerca de 1.000 niveles, y el
grafo de servicios tiene recorridos más largos.

```
dfs(grafo, origen):
    visitado = arreglo de V posiciones con False
    orden    = ArregloDinamico()          # vértices en el orden en que se visitan
    pila = Pila();  pila.apilar(origen)

    mientras la pila no esté vacía:
        u = pila.desapilar()
        si visitado[u]: continuar           # pudo apilarse dos veces: se ignora
        visitado[u] = True
        orden.agregaralfinal(u)
        para cada (v, peso) en grafo.vecinos(u):
            si no visitado[v]:
                pila.apilar(v)

    devolver orden
```

**Complejidad:** **O(V + E)**. Un vértice puede apilarse más de una vez, pero cada arista se mira
una sola vez (cuando su origen se visita), así que la pila nunca recibe más de E + 1 elementos.

### 6.3 Ejemplo y uso: ¿la red está conectada?

DFS desde A en el grafo de §5.3: se apila A → sale A, apila B y C → sale **C** (estaba encima),
apila B, D, E → sale **E**, apila F → sale **F** → sale **D** → sale **B** → el B repetido se
ignora. Orden de visita: **A, C, E, F, D, B**. Desde A se alcanza todo.

Pero ¿desde F se puede volver a A? No: a A no le llega ninguna flecha. El grafo **no** es
fuertemente conexo. La prueba sencilla para un grafo dirigido:

```
es_fuertemente_conexo(grafo):
    si grafo está vacío: devolver True
    si dfs(grafo, 0) no visita los V vértices: devolver False      # 0 no llega a todos
    si dfs(grafo.invertido(), 0) no visita los V: devolver False    # no todos llegan a 0
    devolver True
```

**Por qué funciona:** si 0 llega a todos y todos llegan a 0, entonces cualquier u llega a cualquier
v pasando por 0 (u → 0 → v).

**Uso en el proyecto:** al cargar la red (`validar_red`), un error en los datos (una estación sin
servicio de vuelta, un nombre mal cruzado) aparece como "la red no es fuertemente conexa", con la
lista de estaciones que faltan. Y en el opcional "cerrar estación": se quita y DFS dice quién queda aislado.

