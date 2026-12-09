# Grafos · Pablo — TDA Grafo, DFS y conectividad

Archivos: `estructuras/grafo.py` y `estructuras/conectividad.py` · Pruebas: `tests/test_grafo.py`
y `tests/test_conectividad.py`

> **Nota (9-dic-2026):** los cuatro archivos llegaron vacíos a `main`. Por decisión de Nicolás, la IA
> los escribió siguiendo al pie de la letra `docs/guias_TDA_Fase final/guia_pablo.md`, y también este
> documento (queda anotado en `registro_uso_ia.md`). Pablo los estudia para la sustentación.

## 1. Qué hace

| Pieza | Qué hace (en simple) | Complejidad |
|---|---|---|
| `Grafo(dirigido=True)` | Crea un grafo vacío | O(1) |
| `agregar_vertice()` | Agrega una estación y devuelve su número (0, 1, 2…) | O(1) amortizado |
| `agregar_arista(u, v, peso=1)` | Anota que de u se puede ir a v (y de v a u si no es dirigido) | O(1) amortizado |
| `vecinos(u)` | Lista de `(destino, peso)` que salen de u, en orden de inserción | O(1) |
| `grado_salida(u)` | Cuántas aristas salen de u | O(1) |
| `existe_arista(u, v)` | ¿Hay un tramo directo de u a v? | O(grado(u)) |
| `cantidad_vertices()`, `cantidad_aristas()`, `esta_vacio()` | Tamaños | O(1) |
| `invertido()` | Grafo nuevo con todas las flechas al revés | O(V + E) |
| `dfs(grafo, origen)` | Explora hasta el fondo y dice a qué se puede llegar, en orden de visita | O(V + E) |
| `es_fuertemente_conexo(grafo)` | ¿De cualquier estación se llega a cualquier otra? | O(V + E) |

El `Grafo` es **genérico**: los vértices son enteros `0 … V-1` y no sabe de estaciones ni de buses.
Los nombres y datos de cada vértice los guarda el Simulador aparte, en un `ArregloDinamico` con
posición = id (igual que el árbol de segmentos no sabe de alertas).

**Errores** (se deciden en un solo lugar, el `Grafo`):

- `IndexError` si un vértice no existe (también con `-1`, que significa "sin predecesor").
- `ValueError` si el peso es negativo: Dijkstra no funciona con pesos negativos, así que se
  rechazan al construir el grafo y Dijkstra no tiene que revisarlos.
- `agregar_arista` valida todo **antes** de tocar el grafo: si hay error, no queda nada a medias.

Detalles que conviene saber decir:

- Una arista **no dirigida** guarda dos entradas (en u y en v), pero cuenta **una sola vez**.
- `vecinos(u)` devuelve el arreglo **interno**, no una copia (O(1) en vez de O(grado)). Quien lo usa
  solo lo lee: BFS, DFS y Dijkstra nunca lo modifican (hay pruebas que lo comprueban).
- El orden de los vecinos es el de inserción (`agregaralfinal`). Por eso no se usan `insertar` ni
  `borrarposicion` del arreglo dinámico: cambian el orden.
- Las aristas repetidas u → v se permiten: Dijkstra se queda sola con la de menor peso.

## 2. Por qué lista de adyacencia y no matriz

| | Matriz V × V | Lista de adyacencia ← **la nuestra** |
|---|---|---|
| ¿Vecinos de u? | O(V): recorrer toda la fila | O(1) para obtener la lista; O(grado(u)) para recorrerla |
| ¿Existe u → v? | O(1) | O(grado(u)) |
| Memoria | O(V²), aunque casi todo esté vacío | O(V + E) |
| BFS, DFS o Dijkstra completos | O(V²) | O(V + E) (más el montículo en Dijkstra) |

BFS, DFS y Dijkstra hacen todo el tiempo lo mismo: "dame los vecinos de u". Con lista eso es
directo y cada arista se mira una sola vez. Con matriz, cada pregunta cuesta una fila entera.

**Con las cifras de nuestra red** (`datos/red_troncal.json`, medidas el 9-dic con este mismo `Grafo`):
el grafo de servicios de la mañana tiene **1.448 vértices y 3.660 aristas**. Una matriz tendría
1.448² ≈ **2,1 millones de celdas** para 3.660 aristas: el **0,17 %** lleno. El grafo de transbordos es
el más denso (6.449 aristas de 19.600 celdas, 33 %); ahí una matriz no sería un desastre, pero se
usa la misma lista para tener **un solo TDA**, y BFS sigue en O(V + E).

*Analogía:* la matriz es una tabla gigante con todas las combinaciones de estaciones; la lista es el
letrero de cada estación que dice "desde aquí puede ir a…".

## 3. DFS con pila (recorrido en profundidad)

*Analogía:* explorar un laberinto con un hilo. Se avanza por un pasillo **hasta el fondo**; cuando no
hay más salida, se devuelve hasta la última bifurcación y se prueba otro camino.

La clave es la **Pila** (LIFO, de la Fase 1): lo último que se descubrió es lo primero que se
explora, y eso hace que el recorrido "se hunda" antes de abrirse.

```
dfs(grafo, origen):
    visitado = arreglo de V posiciones con False;  orden = ArregloDinamico()
    pila.apilar(origen)
    mientras la pila no esté vacía:
        u = pila.desapilar()
        si visitado[u]: continuar          # pudo apilarse dos veces: se ignora
        visitado[u] = True;  orden.agregaralfinal(u)
        para cada (v, peso) en grafo.vecinos(u):
            si no visitado[v]: pila.apilar(v)
    devolver orden
```

**Por qué sin recursión:** Python corta la recursión cerca de 1.000 niveles y el grafo de servicios
tiene 1.448 vértices. Una prueba recorre un camino de 3.000 vértices sin problema.

### Traza a mano (grafo de ejemplo, desde A)

Aristas en este orden: `A→B 4, A→C 2, B→D 5, C→B 1, C→D 8, C→E 10, D→E 2, D→F 6, E→F 2`
(A=0, B=1, C=2, D=3, E=4, F=5). La pila se escribe con el tope a la derecha.

| Paso | Sale | ¿Ya visitado? | Apila | Pila | Orden |
|---|---|---|---|---|---|
| 0 | — | — | A | [A] | — |
| 1 | A | no | B, C | [B, C] | A |
| 2 | C | no | B, D, E | [B, B, D, E] | A C |
| 3 | E | no | F | [B, B, D, F] | A C E |
| 4 | F | no | (sin vecinos) | [B, B, D] | A C E F |
| 5 | D | no | (E y F ya visitados) | [B, B] | A C E F D |
| 6 | B | no | (D ya visitado) | [B] | A C E F D B |
| 7 | B | **sí** → se ignora | — | [] | final |

Resultado: `dfs(grafo, 0) = [0, 2, 4, 5, 3, 1]` (A, C, E, F, D, B). B se apiló dos veces (desde A y
desde C), pero se visitó una sola.

**Complejidad: O(V + E).** Un vértice puede apilarse varias veces, pero cada arista se mira una sola
vez (cuando su origen se visita), así que la pila nunca recibe más de E + 1 elementos. Crear
`visitado` cuesta O(V).

## 4. ¿La red está conectada? (`es_fuertemente_conexo`)

En un grafo dirigido, "conectado" quiere decir **fuertemente conexo**: de cualquier vértice se llega
a cualquier otro. Desde A se alcanza todo el ejemplo, pero a A no le llega ninguna flecha: desde F
no se puede volver. **No** es fuertemente conexo.

La prueba sencilla, con dos DFS desde el vértice 0:

```
es_fuertemente_conexo(grafo):
    si el grafo está vacío: True
    si dfs(grafo, 0) no visita los V vértices: False             # 0 no llega a todos
    si dfs(grafo.invertido(), 0) no visita los V vértices: False  # no todos llegan a 0
    True
```

**Por qué funciona:** si 0 llega a todos y todos llegan a 0, entonces cualquier u llega a cualquier
v pasando por 0 (u → 0 → v). "Todos llegan a 0" es lo mismo que "0 llega a todos con las flechas al
revés", y eso es justo lo que da `invertido()`.

Las dos mitades se prueban por separado: con `0→1, 0→2, 1→0` el primer DFS pasa y el del invertido
detecta que desde 2 no se vuelve; con `1→0, 2→0, 0→1` falla el primero.

**En la red real** (comprobado el 9-dic con este código): el grafo físico (140 estaciones) y el de
servicios (1.448 vértices en la mañana, 1.400 en la tarde) son **fuertemente conexos** en los dos
escenarios. Cada comprobación tarda unos 15 ms.

**Uso en el simulador (etapa 3):** `validar_red` lo corre al cargar, sobre el grafo físico y el de
servicios. Si da `False`, lanza `ValueError` con las estaciones que no aparecen en el `orden` de `dfs`
del grafo o del invertido. Así un error en los datos (una estación sin servicio de vuelta, un nombre
mal cruzado) aparece antes de que un pasajero nazca con un destino sin camino.

## 5. Complejidades

| Operación | Complejidad | Por qué |
|---|---|---|
| `agregar_vertice`, `agregar_arista` | O(1) amortizado | `agregaralfinal` del arreglo dinámico |
| `vecinos`, `grado_salida`, tamaños | O(1) | acceso por índice |
| `existe_arista(u, v)` | O(grado(u)) | recorre la lista de u |
| `invertido()` | O(V + E) | crea V vértices y voltea cada arista |
| `dfs` | O(V + E) | cada vértice se visita una vez y cada arista se mira una vez |
| `es_fuertemente_conexo` | O(V + E) | dos DFS y un invertido |

## 6. Preguntas de sustentación

**¿Por qué lista de adyacencia y no matriz?**
Porque los algoritmos preguntan todo el tiempo por los vecinos: con lista eso da O(V + E) en total, y
con matriz O(V²). Además la red es dispersa: el grafo de servicios llenaría 0,17 % de una matriz de
2,1 millones de celdas.

**¿Cómo saben que la red está conectada?**
Con dos DFS desde el vértice 0: uno en el grafo (0 llega a todos) y otro en el invertido (todos
llegan a 0). Si los dos visitan los V vértices, cualquier u llega a cualquier v pasando por 0.

**¿Por qué DFS usa pila? ¿Qué pasa si se cambia por cola?**
La pila saca lo último que se descubrió, y por eso el recorrido avanza hasta el fondo antes de
retroceder. Con una cola saldría lo más antiguo primero: el recorrido iría por ondas y se volvería
**BFS** (en el ejemplo: A, B, C, D, E, F). El **conjunto** de vértices alcanzables sería el mismo, así
que `es_fuertemente_conexo` seguiría funcionando; lo que cambia es el **orden** de visita.

**¿Por qué rechazar los pesos negativos en el grafo y no en Dijkstra?**
Para decidirlo en un solo lugar. Dijkstra da por definitivo un vértice al sacarlo del montículo, y
una arista negativa podría mejorarlo después. En el sistema no hay tiempos negativos.

## 7. Pruebas

`tests/test_grafo.py` (16) y `tests/test_conectividad.py` (15) usan el `Grafo` real.

| Caso | Esperado |
|---|---|
| Grafo vacío | `esta_vacio()` es `True`, 0 vértices y 0 aristas |
| `agregar_vertice` tres veces | 0, 1, 2 |
| Arista dirigida 0→1 | existe 0→1, no existe 1→0 |
| Arista no dirigida 0–1 | existen las dos y cuenta 1 |
| Vértice inexistente (incluido `-1`) | `IndexError` |
| Peso negativo | `ValueError`, y el grafo no cambia |
| `invertido()` del ejemplo | mismas 9 aristas al revés, con su peso; el original no cambia |
| Vecinos del ejemplo | tuplas `(destino, peso)` en orden de inserción |
| `dfs` desde 0 en el ejemplo | `[0, 2, 4, 5, 3, 1]` |
| `dfs` con origen inexistente | `IndexError` |
| `es_fuertemente_conexo` | ejemplo `False`; ciclo `True`; vacío `True`; vértice aislado de más `False` |
| Las dos mitades de la prueba | cada una detecta su caso |
| Camino de 3.000 vértices | DFS sin recursión lo recorre entero |
