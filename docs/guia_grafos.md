# Guía de grafos para la Fase 3 — de cero hasta el simulador

> Para el equipo (Pablo, Nicolás y Santiago). Explica la teoría básica de grafos con analogías de
> TransMilenio y cómo implementar **cada TDA nuevo** en `estructuras/`. Como en las fases
> anteriores, aquí hay **pseudocódigo y pistas, no el código final**: el código lo escriben
> ustedes, para poder defenderlo. La IA escribe las pruebas de cada pieza antes de que la empiecen.
>
> Orden de lectura: §1–§3 (teoría), §4 (el TDA `Grafo`), §5–§8 (algoritmos), §9 (cómo se usa en
> el simulador), §10 (opcional), §11 (lista de tareas y preguntas de sustentación).

---

## 1. ¿Por qué un grafo?

En la Fase 2 había **un** servicio que daba vueltas: Portal Américas → … → Portal Norte → … →
Portal Américas. Para eso bastaba una **cola circular**: cada andén tiene **un solo** siguiente.

En la red completa eso deja de ser cierto:

- de Ricaurte salen buses hacia el norte, el sur, la Calle 26 y la NQS;
- un expreso va de Portal Américas a Banderas **sin parar** en las estaciones de en medio;
- para ir de Portal Usme a Portal Suba puede que haya que **cambiar de bus** (transbordo).

Cuando un punto puede tener **varios** siguientes, la estructura natural es un **grafo**. Un grafo
es, literalmente, el mapa de TransMilenio visto por un matemático: puntos y flechas.

---

## 2. Vocabulario básico (con su equivalente en TransMilenio)

| Término | Definición | En TransMilenio |
|---|---|---|
| **Vértice** (o nodo) | Un punto del grafo | Una estación (Calle 76, Ricaurte…) |
| **Arista** | Una conexión entre dos vértices | "Hay un bus que va de Calle 76 a Calle 72 sin parar en medio" |
| **Grafo dirigido** | Las aristas tienen sentido (son flechas: u → v no implica v → u) | El B28 va hacia el norte y el F28 hacia el sur: son flechas distintas |
| **Grafo no dirigido** | Las aristas van en ambos sentidos | Un pasillo peatonal entre dos vagones |
| **Peso** | Un número asociado a la arista | Los segundos que tarda el tramo (del GTFS) |
| **Grafo ponderado** | Grafo cuyas aristas tienen peso | La red con tiempos de viaje |
| **Vecinos de u** | Los vértices a los que llega una arista que sale de u | Las estaciones a las que puedo llegar desde u en un solo tramo |
| **Grado de salida** | Cuántas aristas salen de u | Cuántas conexiones directas salen de esa estación |
| **Camino** | Secuencia de vértices v₀ → v₁ → … → vₖ, unidos por aristas | Un recorrido posible de un pasajero |
| **Longitud de un camino** | Número de aristas (sin pesos) o suma de pesos (con pesos) | Paradas recorridas, o minutos de viaje |
| **Ciclo** | Camino que vuelve a su inicio | El recorrido completo de un bus B28 + F28 |
| **Alcanzable** | Existe un camino de u a v | "Desde Portal Usme se puede llegar a Calle 100" |
| **Fuertemente conexo** (dirigido) | Desde cualquier vértice se alcanza cualquier otro | Desde cualquier estación se llega a cualquier otra |
| **Componente** | Grupo máximo de vértices alcanzables entre sí | Si se cierra una estación clave, la red se parte en pedazos |
| **Grafo disperso** | Muchas menos aristas que el máximo posible (V²) | La red: 144 estaciones y 774 conexiones, frente a 144² = 20.736 posibles |

**Notación:** V = número de vértices, E = número de aristas. Las complejidades se escriben con V y E.

---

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

---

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

---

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

---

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

---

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

---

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

---

## 9. Cómo se aplica en el simulador (resumen para la etapa 2)

### 9.1 Grafo físico (vértice = estación)

- Vértices: las 144 estaciones atendidas por algún servicio troncal.
- Arista u → v: algún servicio va de u a v **sin parar en medio**; peso = segundos del tramo (GTFS).
  Si varios servicios hacen el mismo tramo, se guarda una arista con el menor tiempo.
- Usos: dibujar la red, `es_fuertemente_conexo` al cargar, BFS limitado para el alcance.

### 9.2 Grafo de servicios (vértice = estación + servicio)

En el grafo físico no se ve que para seguir hay que **cambiar de bus**. Por eso se arma un segundo
grafo con el mismo TDA, donde cada vértice es "estar en la estación X **dentro del servicio S**".

Ejemplo de juguete (estaciones X, Y, Z, W; **tiempos de ejemplo**): el servicio S1 va X → Y → Z
(120 s y 180 s) y pasa cada 300 s; el S2 va Y → W (150 s) y pasa cada 600 s.

```
Vértices de estación:  0 = X   1 = Y   2 = Z   3 = W
Vértices de servicio:  4 = (X,S1)  5 = (Y,S1)  6 = (Z,S1)  7 = (Y,S2)  8 = (W,S2)

Aristas:
  viaje   4 → 5  (120)    5 → 6  (180)    7 → 8  (150)
  abordar 0 → 4  (150)    1 → 5  (150)    1 → 7  (300)    # medio intervalo entre buses
  bajar   5 → 1  (0)      6 → 2  (0)      8 → 3  (0)
```

Dijkstra de X (0) a W (3): 0 → 4 → 5 → 1 → 7 → 8 → 3, total **720 s = 12 min**
(esperar 150 + viajar 120 + bajar 0 + esperar el S2 300 + viajar 150 + bajar 0).

Leyendo el camino y agrupando los vértices seguidos del mismo servicio sale el **itinerario**:
`[(S1, bajar en Y), (S2, bajar en W)]`. Eso es lo que se guarda en el pasajero como una **Cola** de
tramos: al bajar en Y se saca el primer tramo y el pasajero entra a la fila del S2 en Y.

- **Transbordo** = bajar + abordar otro servicio. Pesa lo que se espera el siguiente bus, así que
  Dijkstra solo lo elige cuando de verdad conviene.
- **Peso de abordar = medio intervalo** entre buses de ese servicio en la franja: si pasa un bus
  cada 10 min y uno llega en un momento al azar, espera 5 min en promedio. Es un supuesto, se declara.
- **Tamaño real aproximado:** 144 vértices de estación + unos 2.400 de servicio; aristas del orden
  de 7.000. Es un grafo **disperso**: lista de adyacencia sin duda.

### 9.3 BFS para "menos transbordos"

En el grafo de servicios BFS contaría aristas (abordar, bajar, viajar), y eso no son transbordos.
Para esa pregunta se arma un tercer grafo, también con el mismo TDA, más simple: arista u → v si
**algún servicio** pasa por u y **después** por v (aunque haya paradas en medio). Así cada arista es
"un solo bus", y BFS da el mínimo de buses: **transbordos = buses − 1**. En el ejemplo de juguete:
X → Y (S1), X → Z (S1), Y → Z (S1), Y → W (S2); BFS de X a W = 2 buses → 1 transbordo.

### 9.4 Qué pasa con las estructuras de la Fase 2

| Estructura | Uso en la red |
|---|---|
| `ColaCircular` | Sigue siendo el recorrido de **cada servicio** (el bus no cambia: solo cambia de qué anillo es) |
| `Cola` | BFS e itinerario del pasajero |
| `Pila` | DFS, reconstruir camino y deshacer (igual que antes) |
| `Monticulo("minimos")` | **Dijkstra** (por fin en uso) |
| `Monticulo("maximos")` | Alertas de toda la red, con la misma regla |
| `ArbolAVL` | Esperas (se agrega el servicio al pasajero) y **nombres de estación → id** (búsqueda por prefijo con `rango`) |
| `ArbolSegmentos` | Uno por servicio activo (cada servicio es un recorrido lineal de andenes) |

---

## 10. Opcional (solo si sobra tiempo): conjuntos disjuntos y Kruskal

**Conjuntos disjuntos** (*union-find*): grupos que se van uniendo. `buscar(x)` dice el representante
del grupo de x y `unir(x, y)` junta dos grupos. Con "unión por tamaño" y "compresión de caminos",
casi O(1) por operación.

**Kruskal:** red mínima que conecta todas las estaciones (árbol de expansión mínima): ordenar las
aristas por peso (con el montículo de mínimos) y agregarlas de la más barata a la más cara, saltando
las que unan dos estaciones ya conectadas (eso lo responde `buscar`). Es un buen ejemplo de clase,
pero responde una pregunta de **diseño** de la red, no de operación. Por eso queda como extra.

---

## 11. Lista de tareas y preguntas de sustentación

### 11.1 Orden de implementación (etapa 1)

1. `estructuras/grafo.py` → pruebas `tests/test_grafo.py` en verde.
2. `bfs` y `reconstruir_camino` → probar con §5.3 (A → B → D → F).
3. `dfs` y `es_fuertemente_conexo` → probar con §6.3 (orden A, C, E, F, D, B; no fuertemente conexo).
4. `dijkstra` → probar con §7.4 (12 minutos, A → C → B → D → E → F) y con varias fuentes.
5. Escribir la sección de grafos en `explicacion_estructuras.md` (definición, uso, complejidad).

Dónde poner los algoritmos: `estructuras/recorridos.py`, como funciones que reciben un `Grafo`. Así
el TDA queda chico y cada algoritmo se explica por separado. Si prefieren métodos del grafo, también
vale: lo deciden ustedes y las pruebas se ajustan.

### 11.2 Preguntas que probablemente les hagan

- ¿Por qué lista de adyacencia y no matriz? (§3.2: O(V + E) frente a O(V²) en un grafo disperso).
- ¿Por qué BFS usa cola y DFS pila? ¿Qué pasa si se cambian? (§5.1, §6.1: el orden de exploración).
- ¿Por qué BFS no sirve para el menor tiempo? (§7.4: 15 frente a 12 minutos).
- ¿Cómo hacen Dijkstra sin "disminuir clave"? (§7.3: borrado perezoso, igual que las alertas).
- ¿Por qué no admite pesos negativos? (§7.5).
- ¿Cómo saben que la red está conectada? (§6.3: DFS en el grafo y en el invertido).
- ¿Cómo se modela un transbordo? (§9.2: bajar + abordar, con peso de medio intervalo).
- ¿Cuánto cuesta calcular el itinerario de cada pasajero? (§8.1: un Dijkstra por origen, guardado).
