# Explicación de las estructuras de datos

Simulador de la ruta **FB28 de TransMilenio** (Portal Américas ↔ Portal Norte) en la Fase 2, que
en la Fase 3 crece a la **red troncal completa** (140 estaciones, 90 servicios). Todas las
estructuras están implementadas a mano en `estructuras/`, sin librerías que las sustituyan
(`heapq`, `bisect`, `networkx`, etc.). `estructuras/` no sabe nada de buses ni de pasajeros: el
dominio vive en `simulador/`, que las usa.

- **Sección 1:** las estructuras lineales de la Fase 1 y cómo siguen trabajando en la Fase 2.
- **Sección 2:** las premisas con las que el equipo decidió dónde usar cada estructura nueva.
- **Sección 3:** las tres estructuras nuevas de la Fase 2 (AVL, montículo y árbol de segmentos).
- **Sección 4:** resumen de complejidades.
- **Sección 5:** el grafo de la Fase 3 y sus algoritmos (BFS, DFS, Dijkstra).
- **Sección 6:** para qué se usa cada uno en la red troncal (decisiones firmadas el 9-dic-2026).

---

## 1. Estructuras de la Fase 1 y su uso en la Fase 2

En la Fase 1 el simulador era una línea circular de 8 paradas en Tkinter. En la Fase 2 la ruta
es real (13 estaciones, 26 andenes) y **ninguna estructura de la Fase 1 se quitó**: todas
siguen haciendo su trabajo, ahora a mayor escala.

### 1.1 Nodo

- **Idea:** una cajita con un dato y una referencia al siguiente nodo.
- **Uso:** es la pieza con la que se construyen la `Pila` y la `Cola` (listas enlazadas).
- **Por qué:** permite crecer sin reservar espacio de antemano: agregar o quitar en un extremo
  es O(1).

### 1.2 Arreglo dinámico

- **Idea:** elementos en posiciones consecutivas (0, 1, 2…) con acceso por índice en O(1), que
  crece solo cuando se llena.
- **Funcionamiento:** al llenarse crea un arreglo **1,618 veces más grande** (número áureo) y
  copia todo. Copiar cuesta O(n), pero pasa tan pocas veces que agregar sale **O(1) amortizado**.
  `bajar_en` recorre el arreglo **al revés** para que, al quitar a alguien, los demás no se
  corran y nadie quede sin revisar.
- **Analogía:** los asientos de un bus; en cada parada se levanta *cualquiera*, no solo el
  primero ni el último.
- **Uso en la Fase 1:** pasajeros a bordo, la flota, las paradas y las series de estadísticas.
- **Uso en la Fase 2 (se multiplicó):**
  - pasajeros a bordo de cada bus (ahora con capacidad real de 250);
  - la flota (46 buses en la mañana, hasta 52 con la reserva) y los 26 andenes;
  - la **tabla de tramos**: la posición *i* guarda cuántos ticks dura el tramo que sale del andén *i*;
  - las fichas de alerta de cada andén (versión, última severidad publicada, tick de detección);
  - por dentro del **montículo** y del **árbol de segmentos**, que guardan sus datos en un
    `ArregloDinamico`;
  - los resultados del AVL (`rango` y `en_orden` devuelven un `ArregloDinamico`).

  Regla del equipo: dentro de la capa 1 solo se usan estructuras propias; las listas de Python
  solo aparecen para entregar datos a la API.

### 1.3 Pila (LIFO)

- **Idea:** *Last In, First Out*: el último en entrar es el primero en salir.
- **Analogía:** una pila de platos.
- **Uso en la Fase 1:** historial del operador para **deshacer** (agregar bus, pausar).
- **Uso en la Fase 2:** el mismo historial, ahora con la acción **despachar un bus expreso**.
  Deshacer saca la última acción; si el expreso todavía va vacío se retira y el andén vuelve a
  alertar. Si ya subió gente, se rechaza y la acción se queda en la pila.

### 1.4 Cola (FIFO)

- **Idea:** *First In, First Out*: se agrega por el final y se saca por el frente.
- **Analogía:** la fila de un banco.
- **Uso (Fase 1 y 2):** cada nivel de la cola con prioridad es una `Cola`, así que dentro de un
  mismo nivel los pasajeros suben **por orden de llegada**.

### 1.5 Cola con prioridad (arreglo de colas)

- **Idea:** una `Cola` por nivel de prioridad; sale primero el del nivel más alto y, entre
  iguales, el que llegó antes.
- **Analogía:** la fila preferencial.
- **Uso (Fase 1 y 2):** la fila de cada andén, con **2 niveles fijos**: prioritario y normal. Si
  no caben todos en el bus, los que sobran se quedan en la fila. En la Fase 2 la probabilidad de
  pasajero prioritario pasó a 8 %, con fuente.
- **Por qué no un montículo aquí:** con pocos niveles fijos, un arreglo de colas es más simple y
  atiende en tiempo constante. El montículo se reservó para las alertas, donde la prioridad es
  continua (ver 3.2).

### 1.6 Cola circular

- **Idea:** una cola cuyo final se conecta con el inicio: avanzar es **rotar**.
- **Uso en la Fase 1:** la ruta de cada bus, A → B → C → A…
- **Uso en la Fase 2:** la ruta del FB28 se sigue modelando como un ciclo de **26 andenes**: los
  13 de ida (B28, hacia Portal Norte) y los 13 de vuelta (F28, hacia Portal Américas). Cada bus
  tiene su propia `ColaCircular` y rota cada vez que **llega** a un andén. La letra B o F no se
  guarda en el bus: se deduce del sentido del andén donde está, así que el bus "cambia de letra"
  solo al pasar por el portal.

```
 posición:  0 ............ 12 | 13 ............ 25
 andén:    P.Américas → P.Norte | P.Norte → P.Américas
 sentido:  B28 (al norte)       | F28 (al sur)        → y vuelve a empezar
```

---

## 2. Premisas para elegir cada estructura nueva

El equipo no metió las estructuras nuevas "porque sí". Cada uso tuvo que pasar estas premisas:

1. **Dinamismo.** Una estructura avanzada **no** conviene si la colección es pequeña o
   estática: ahí un arreglo ordenado, un contador o un hash rinden igual o mejor. Conviene
   cuando los datos **cambian durante la simulación** y hay que consultarlos muchas veces.
2. **Relevancia.** De nada sirve acelerar una consulta que no aporta al objetivo del simulador:
   **apoyar decisiones logísticas del operador ante colapsos en hora pico**.
3. **Premisa propia de cada estructura:**
   - **AVL:** el conjunto crece durante la ejecución y hay que mantener el orden para búsquedas
     o rangos que el operador elige en el momento.
   - **Montículo:** las prioridades son amplias, continuas o calculadas en ejecución (si fueran
     pocas y fijas bastaría un arreglo de colas).
   - **Árbol de segmentos:** hay una secuencia indexada, una operación **asociativa** de resumen
     y los datos cambian poco por tick, con consultas de rangos arbitrarios.
4. **No quitar nada de la Fase 1** y que **cada estructura tenga un trabajo propio**.

**Honestidad sobre la escala:** con unas decenas de andenes, recorrer una lista también sería
rápido. El argumento es de **diseño y escala**: el costo de estas estructuras no crece
linealmente si la red se amplía (más rutas y troncales en la siguiente fase).

---

## 3. Estructuras nuevas de la Fase 2

Las tres responden a preguntas distintas del operador y se conectan en un solo punto (3.3 e):

| Estructura | Pregunta que responde | En la interfaz |
|---|---|---|
| AVL | ¿Quiénes esperaron N minutos o más, y en qué andén? | Panel "Esperas largas" |
| Montículo de máximos | ¿Qué andén atiendo primero? | Panel "Atender ahora" |
| Árbol de segmentos | ¿Cómo está este sector: cuántos pendientes y cuál es el peor? | Panel "Panorama por sector" |

### 3.1 Árbol AVL: índice de esperas de los pasajeros que ya abordaron

**Idea.** Un árbol binario de búsqueda (menores a la izquierda, mayores a la derecha) que **se
reequilibra solo**: en cada nodo, la altura de sus dos lados difiere a lo más en 1, y si una
inserción lo desbalancea, una **rotación** lo arregla. Su altura es siempre O(log n).
*Analogía:* un archivador que se reacomoda solo; cada carpeta entra directo en su lugar y siempre
se puede pedir "desde la etiqueta X hasta la Y".

**Qué guarda.** Cada pasajero que **aborda** se inserta con la clave
`(tiempo_espera, id_pasajero)` y como valor la **referencia** al `Pasajero` (origen, destino,
prioridad, horas). El `id` hace la clave única: sin él, dos pasajeros con la misma espera
chocarían y el segundo reemplazaría al primero. Python compara tuplas posición por posición, así
que `(5, 12) < (5, 40) < (6, 3)`.

**Por qué un AVL.**
- Un **arreglo ordenado** obligaría a correr elementos en cada inserción, O(n), porque las
  esperas llegan desordenadas.
- Un **hash** encuentra una clave exacta, pero no responde rangos ("entre 15 y 30 minutos").
- Un **contador** responde preguntas fijas, pero no dice *quiénes* ni *dónde*, ni sirve para un
  umbral que el operador elige en el momento.
- El AVL inserta en O(log n) sin reordenar todo y devuelve los registros de cualquier rango.

**Operaciones** (n = pasajeros que abordaron, k = registros devueltos):

- registrar a quien aborda: `insertar`, O(log n);
- ¿quiénes esperaron N minutos o más?: `rango`, O(log n + k);
- peor espera: `maximo()`, O(log n).

**En el simulador.** `consultar_esperas(minimo)` recibe minutos, los convierte a ticks
(1 tick = 10 s) con un techo hecho solo con enteros y devuelve un resumen por andén y prioridad.
En la web, el control deslizante de "Esperas largas" llama a `GET /api/esperas?minimo=N`.

**Frase para la defensa:** *"Un contador responde preguntas fijas. El AVL mantiene ordenados los
registros de los pasajeros que ya abordaron y permite responder, con cualquier umbral, quiénes
esperaron más y dónde, insertando en O(log n)."*

**Limitaciones.** Solo están los que ya abordaron (una fila sin bus no aparece hasta que suben);
contar un rango cuesta O(log n + k) porque arma la lista; el AVL del equipo no tiene `eliminar`.

### 3.2 Montículo de máximos: cola de atención del operador

**Idea.** Un árbol binario casi completo guardado en un arreglo (padre en `(i-1)//2`, hijos en
`2i+1` y `2i+2`). En uno de **máximos** cada padre es mayor o igual que sus hijos, así que la
**raíz es siempre el mayor**. No ordena todo: solo garantiza quién va arriba.
*Analogía:* el *triage* de urgencias atiende primero al más grave, no al que llegó primero.

**Qué guarda.** Alertas de **saturación de andén**, con la tupla
`(severidad, -tick_deteccion, -secuencia, (id_andén, versión))`:

- `severidad = esperando / capacidad_bus` (×1,5 = gente para 1,5 buses llenos); un andén se
  satura cuando llega a 1,0;
- entre iguales gana la alerta más antigua (`-tick_deteccion`);
- `-secuencia` es un desempate único y reproducible con la semilla.

**Por qué un montículo.** La severidad es **continua y se calcula en ejecución**: no hay niveles
fijos, así que la `ColaPrioridad` de la Fase 1 no sirve aquí (por eso conviven: `ColaPrioridad`
para pasajeros con 2 niveles, montículo para alertas). Un arreglo ordenado costaría O(n) por
inserción. El montículo da la más urgente en O(1) e inserta o extrae en O(log n).

**Invalidación perezosa.** El montículo no puede modificar un elemento del medio. Cuando la
severidad de un andén cambia un 20 % o más, se publica una alerta nueva (versión + 1) y la vieja
se **descarta cuando llega a la raíz**: si su versión no es la actual, si el andén ya no está
saturado o si ya tiene un bus en camino.

**Atender.** `POST /api/atender` saca la primera alerta válida y **despacha un bus expreso y
vacío** desde el portal más cercano en tiempo. `GET /api/alertas?limite=5` muestra las 5 más
urgentes: las extrae y vuelve a insertar las mismas tuplas.

**Frase para la defensa:** *"La `ColaPrioridad` sirve cuando las prioridades son pocas y fijas.
La severidad de un andén es un número continuo que cambia en cada tick; el montículo nos da en
O(1) el andén más crítico y registra cada alerta nueva en O(log n)."*

**Limitaciones.** Las alertas obsoletas ocupan espacio hasta que se extraen; el orden refleja la
severidad publicada (error acotado al 20 %); el montículo de mínimos está implementado y probado
pero sin uso en esta fase (se reserva para una agenda de eventos).

### 3.3 Árbol de segmentos: panorama de alertas por sector

> Un **tramo** es el trayecto entre dos andenes consecutivos; un **sector** es un rango de
> andenes que el operador elige en el momento.

**(a) Idea.** Un árbol binario donde cada hoja es una posición y cada nodo guarda el **resumen**
de las hojas que tiene debajo. Para consultar un rango se combinan unos pocos nodos que lo cubren
exactamente. *Analogía:* un torneo por llaves; para saber el mejor entre los jugadores 5 y 12
basta juntar las dos o tres llaves que los cubren, sin repetir todos los partidos.

**(b) Qué guarda.** Las 26 posiciones de la ruta (B28 en la primera mitad, F28 en la segunda).
La hoja del andén *i* es `(severidad, i, pendiente)`: la severidad de su alerta vigente y 1 si
está **pendiente** (saturado y sin bus en camino), o `(0.0, i, 0)` si no.
`combinar(a, b)`: gana la severidad mayor (en empate, el índice menor) y los pendientes se
**suman**. Es **asociativa** (elegir el mejor y sumar no dependen de cómo se agrupe), y el neutro
`(-inf, inf, 0)` no altera nada.

**(c) Por qué un árbol de segmentos.**
- Recorrer el sector cuesta O(k); el árbol, O(log n).
- Un contador por zona solo sirve para zonas **fijas**; el operador elige el sector en el momento.
- Las sumas acumuladas no dan el máximo y cada cambio obliga a recalcular O(n).
- Se descartó guardar "pasajeros esperando por andén": casi todas las hojas cambiarían en cada
  tick y el árbol no ahorraría nada. Con las alertas, **solo cambian unas pocas hojas por tick**.

**(d) Operaciones:** panorama de un sector `consultar(desde, hasta)` en O(log n); total de la
ruta `consultar_todo()` en O(1); cambiar una hoja `actualizar` en O(log n). En la web:
`GET /api/sector?desde=ID&hasta=ID`.

**(e) Un solo punto de publicación.** El árbol es una copia derivada del montículo. Para que nunca
se contradigan, un único método del `Simulador` actualiza los dos juntos, y solo en 5 momentos:
se publica una alerta, el andén sale de saturación, se despacha un bus, se deshace un despacho y
se reinicia la simulación.

**Frase para la defensa:** *"El montículo dice qué atender primero en toda la ruta; el árbol de
segmentos da el panorama de cualquier sector que el operador elija, cuántos andenes están
pendientes y cuál es el peor, en O(log n)."*

**Limitaciones.** Usa la severidad publicada, no el conteo exacto; para sectores fijos bastaría un
contador; agregar andenes exige reconstruirlo (no tiene "agregar posición").

---

## 4. Resumen de complejidades

| Estructura | Operación principal | Complejidad |
|---|---|---|
| Arreglo dinámico | agregar al final / acceso por índice | O(1) amortizado / O(1) |
| Pila, Cola | apilar-desapilar / encolar-desencolar | O(1) |
| Cola con prioridad | encolar / desencolar (2 niveles) | O(1) |
| Cola circular | rotar al siguiente andén | O(1) |
| AVL | insertar / rango / máximo | O(log n) / O(log n + k) / O(log n) |
| Montículo | ver raíz / insertar / extraer | O(1) / O(log n) / O(log n) |
| Árbol de segmentos | consultar rango / actualizar / total | O(log n) / O(log n) / O(1) |
| Grafo (lista de adyacencia) | agregar vértice o arista / vecinos / ¿existe u → v? | O(1) amortizado / O(1) / O(grado(u)) |
| BFS, DFS | recorrer desde un origen | O(V + E) |
| Fuertemente conexo | dos DFS y el grafo invertido | O(V + E) |
| Dijkstra (montículo de mínimos) | menor peso desde una o varias fuentes | O((V + E) log V) |
| Reconstruir camino | seguir `pred` con una pila | O(largo del camino) |

---

## 5. Grafos (Fase 3): el TDA y sus algoritmos

> Une los documentos de cada integrante, que tienen el detalle, las trazas a mano y las preguntas de
> sustentación: `grafos_pablo.md` (TDA `Grafo`, DFS y conectividad), `grafos_santiago.md` (BFS y
> reconstrucción del camino) y `grafos_nicolas.md` (Dijkstra). El contrato común está en
> `guias_TDA_Fase final/`.

### 5.1 Qué es un grafo y por qué hace falta

Un **grafo** es un conjunto de **vértices** (puntos) unidos por **aristas** (flechas). Si las flechas
tienen sentido es **dirigido**; si llevan un número (segundos, metros) es **ponderado**.

Con una sola ruta bastaba una `ColaCircular`: cada andén tiene **un** siguiente. En la red troncal una
estación tiene **varios** siguientes (más de 100 servicios que se cruzan, comparten estaciones y se
saltan paradas), y la pregunta "¿cómo llega este pasajero de A a B?" ya no tiene una sola respuesta.
Eso es un grafo: **la premisa propia del grafo es que la pregunta es por caminos**.

| Archivo | Qué tiene | Estructura propia que usa |
|---|---|---|
| `grafo.py` | TDA `Grafo` (lista de adyacencia) | `ArregloDinamico` de `ArregloDinamico` |
| `recorridos.py` | `bfs` y `reconstruir_camino` | `Cola` y `Pila` |
| `conectividad.py` | `dfs` y `es_fuertemente_conexo` | `Pila` |
| `caminos_minimos.py` | `dijkstra` (una o varias fuentes) | `Monticulo("minimos")`: **por fin en uso** |

Los tres archivos de algoritmos **no importan** la clase `Grafo`: solo le piden `cantidad_vertices()` y
`vecinos(u)` (y `invertido()` la conectividad). Por eso cada uno se probó primero con un grafo falso y
después, juntos, con el real (`tests/test_integracion_grafos.py`).

### 5.2 TDA `Grafo`: lista de adyacencia

**Idea.** Un `ArregloDinamico` con una posición por vértice; en la posición u, otro `ArregloDinamico`
con las aristas que **salen** de u, como tuplas `(destino, peso)` en orden de inserción. Los vértices
son enteros `0 … V-1` (el 0 es válido: nunca `if u:`). El grafo es genérico: los datos de cada
vértice los guarda el Simulador en un arreglo aparte con posición = id.

```
   0 (A) → [(1, 4), (2, 2)]
   1 (B) → [(3, 5)]
   2 (C) → [(1, 1), (3, 8), (4, 10)]
```

**Por qué lista y no matriz.** BFS, DFS y Dijkstra preguntan una y otra vez por los vecinos de u: con
lista cuesta O(grado(u)) y en total O(V + E); con matriz cada pregunta recorre una fila, O(V), y el
total sube a O(V²). La red es **dispersa**: el grafo de servicios de la mañana tiene 1.448 vértices y
3.660 aristas, y una matriz tendría 1.448² ≈ 2,1 millones de celdas, el 0,17 % llenas.

**Errores, en un solo lugar.** `IndexError` si un vértice no existe; `ValueError` si el peso es
negativo (Dijkstra no los admite). Una arista no dirigida guarda dos entradas pero cuenta una vez.
`vecinos(u)` devuelve el arreglo interno (O(1), sin copiar): los algoritmos solo lo leen.

### 5.3 BFS: el camino con menos aristas (Cola)

**Idea.** Explora por **ondas**: primero lo que está a 1 arista, luego a 2… La `Cola` (FIFO) garantiza
que se termine un nivel antes del siguiente. Devuelve `(distancia, predecesor)`: `distancia[v]` cuenta
**aristas** (ignora el peso) y vale `INFINITO` si no se llega; `predecesor` del origen es `-1`.

- Se marca un vértice **al encolarlo**, no al sacarlo: así entra a la cola una sola vez.
- Con `limite=k` no expande los vértices que ya están a k aristas: da "las estaciones a k paradas o
  menos" (sus vecinos quedan en `INFINITO`).
- **Complejidad:** O(V + E).

**BFS no da el menor tiempo.** En el ejemplo de las guías, de A a F: BFS da A → B → D → F (**3 aristas,
15 minutos**) y Dijkstra A → C → B → D → E → F (**5 aristas, 12 minutos**). Menos paradas no es lo mismo
que menos tiempo; por eso hay dos algoritmos y cada uno responde su pregunta.

### 5.4 DFS y conectividad fuerte (Pila)

**Idea.** Explora **hasta el fondo** antes de retroceder (el laberinto con un hilo). La `Pila` (LIFO)
saca lo último que se descubrió. Devuelve los vértices alcanzables en el orden en que se visitaron
(en el ejemplo, desde A: A, C, E, F, D, B). Un vértice puede apilarse dos veces: si ya fue visitado,
se ignora.

- **Sin recursión:** Python corta cerca de 1.000 niveles y el grafo de servicios tiene 1.448 vértices.
- **¿La red está conectada?** `es_fuertemente_conexo` corre un DFS desde 0 en el grafo (0 llega a todos)
  y otro en el **grafo invertido** (todos llegan a 0). Si los dos visitan los V vértices, cualquier u
  llega a cualquier v pasando por 0. En la red real los dos grafos que se validan lo son (9-dic).
- **Complejidad:** O(V + E) cada uno.

Si se cambia la pila por una cola, el recorrido se vuelve BFS: el **conjunto** alcanzable es el mismo,
pero cambia el **orden**.

### 5.5 Dijkstra: el camino de menor tiempo (Montículo de mínimos)

**Idea** (el agua por los tubos): de todos los vértices alcanzados y no cerrados, se toma el de
**menor tiempo**, se da por definitivo y se **relajan** sus vecinos (si por u se llega antes a v, se
actualizan `dist[v]` y `pred[v]`). "Tomar el menor una y otra vez" es justo `extraer_raiz()` del
`Monticulo("minimos")`, en O(log n). Sin montículo, buscar el mínimo cuesta O(V) cada vez: en el grafo
de servicios serían unos 2,1 millones de pasos frente a unos 54 mil.

- **Borrado perezoso:** el montículo no puede "bajar la clave" de un elemento. Cuando `dist[v]` mejora
  se inserta una tupla nueva `(dist, v)` y la vieja se queda; al salir, si `d > dist[u]`, está
  obsoleta y se descarta **antes** de relajar. Es la misma idea de la invalidación de las alertas.
- **Varias fuentes:** con todos los portales como fuentes, `dist[v]` es el tiempo desde el portal más
  cercano; siguiendo `pred` hasta un `-1` se sabe cuál.
- **Sin pesos negativos:** un vértice se da por definitivo al sacarlo; una arista negativa podría
  mejorarlo después. Los rechaza `Grafo.agregar_arista`.
- **Complejidad:** O((V + E) log V): O(V) para crear `dist` y `pred` y O(E log V) por las tuplas del
  montículo (como máximo una por arista relajada).

### 5.6 Reconstruir el camino (Pila)

BFS y Dijkstra no devuelven el camino, sino el árbol de predecesores. `reconstruir_camino(pred, dist,
destino)` sigue `pred` desde el destino hasta el `-1` (5 → 3 → 1 → 0), apilando cada vértice, y al
desapilar lo entrega en orden: `[0, 1, 3, 5]`. Si `dist[destino]` es `INFINITO` devuelve un arreglo
vacío. **Complejidad:** O(largo del camino).

### 5.7 Pruebas

Grafo de ejemplo de las guías, con resultados calculados a mano (A.5): 16 pruebas del `Grafo`, 15 de
DFS y conectividad, 6 de BFS, 13 de Dijkstra y la de integración, que arma el `Grafo` real y comprueba
que las cuatro piezas encajan (BFS 15 minutos frente a Dijkstra 12). Casos: grafo vacío, vértices
inalcanzables, ciclos, aristas repetidas, peso 0, peso negativo, origen inexistente, varias fuentes y
un camino de 3.000 vértices para DFS.

**Frase para la defensa:** *"Usamos un solo TDA, el grafo con lista de adyacencia, y cada algoritmo
reutiliza una estructura de la Fase 1 o 2: BFS la cola, DFS la pila y Dijkstra el montículo de mínimos,
que por fin tiene un uso. Cada uno responde una pregunta distinta: DFS si la red está conectada, BFS
con cuántos buses o paradas llego y Dijkstra en cuánto tiempo."*

---

## 6. Uso de los grafos en la red troncal (Fase 3, firmado el 9-dic-2026)

> Resumen de las decisiones E2.1–E2.5 de `plan_fase3.md` (etapa 2). Las cifras salen de
> `datos/red_troncal.json`; el tamaño de los grafos y su conectividad se comprobaron con el `Grafo` real.

### 6.1 Tres grafos con el mismo TDA

Se arman en `cargar_red` (etapa 3, bloque A), una vez por escenario y solo con los servicios activos de
esa franja (88 en la mañana y 84 en la tarde).

| Grafo | Vértice | Arista u → v (peso) | V / E (mañana) | Lo usan |
|---|---|---|---|---|
| **Físico** `G_F` | Estación | Algún servicio va de u a v sin parar (segundos del tramo; el menor si hay varios) | 140 / 687 | DFS (validar), BFS con límite (alcance), Dijkstra con varias fuentes (despacho), dibujo del mapa |
| **De servicios** `G_S` | Las 140 estaciones y un vértice por (estación, servicio) | **Viaje** (s, k) → (s, k+1): segundos del tramo. **Abordar** estación → (estación, s): medio intervalo del servicio. **Bajar** (estación, s) → estación: 0 | 1.448 / 3.660 | DFS (validar) y Dijkstra (itinerario de menor tiempo) |
| **De transbordos** `G_T` | Estación | Algún servicio pasa por u y **después** por v (peso 1) | 140 / 6.449 | BFS (itinerario con menos buses) |

En `G_S` un **transbordo** es bajar + abordar otro servicio, y queda castigado por su espera. Los datos de
cada vértice viven en el Simulador (`info_vertice`: posición = id → `(estación, servicio)`, con servicio
`-1` en los de estación), no en el TDA.

### 6.2 Un trabajo por algoritmo

| Algoritmo | Pregunta | Dónde y cuándo |
|---|---|---|
| **DFS** + `es_fuertemente_conexo` | ¿Se puede ir de cualquier estación a cualquier otra? Si no, un pasajero podría nacer con un destino sin camino | `validar_red`, al reiniciar, sobre `G_F` y `G_S`. Si falla: `ValueError` con las estaciones que faltan |
| **BFS** en `G_T` | ¿Con cuántos buses llego? (transbordos = buses − 1; en la red actual el máximo es 3 buses) | Bajo pedido: planificador y `GET /api/camino?criterio=transbordos`. Sin desempate por tiempo: el tiempo de esa opción se muestra aparte |
| **BFS** con `limite=k` en `G_F` | ¿Qué estaciones quedan a k paradas o menos? | `GET /api/alcance` |
| **Dijkstra** en `G_S` (una fuente) | Itinerario de menor tiempo de cada pasajero | Un árbol por estación de origen (D4), calculado **perezosamente** con su primer pasajero y guardado hasta reiniciar: como máximo 140 cálculos de ≈ 11–19 ms (según la máquina). Sin guardarlo serían unos 604 Dijkstra por tick en la mañana |
| **Dijkstra** en `G_F` (9 portales como fuentes) | ¿Desde qué portal despacho el expreso y por dónde va? | Una vez al cargar (la red no cambia, R6). Reemplaza a `_portal_mas_cercano` |
| `reconstruir_camino` | El camino concreto | Después de cada BFS o Dijkstra: itinerario, planificador y recorrido del expreso |

**Las premisas de la sección 2, con honestidad:** la red **no cambia** durante la simulación; lo que
cambia son las preguntas (cientos de pasajeros por tick piden itinerario y el operador elige origen y
destino en el momento). Por eso se guarda lo que no cambia (árboles por origen y despacho) y se calcula
lo que sí. Supuesto nuevo que se declara: la espera al abordar es **medio intervalo** del servicio.

### 6.3 Cómo cambian las estructuras de la Fase 2

| Estructura | Uso en la red |
|---|---|
| `ColaCircular` | Un anillo por pareja de servicios (44 en la mañana, 42 en la tarde), como el FB28 |
| `ColaPrioridad` | Una fila por (estación, servicio): son los vértices de `G_S` donde se aborda. Solo en el nivel detalle |
| `Cola` | Tramos del itinerario del pasajero `(servicio, estación donde bajar)` y BFS |
| `Pila` | Deshacer, DFS y reconstruir camino |
| `Monticulo("minimos")` | Dijkstra |
| `Monticulo("maximos")` | Alertas de toda la red; la tupla identifica la fila `(estación, servicio)` |
| `ArbolAVL` (esperas) | Clave `(espera, id)` global; el pasajero guarda su servicio |
| `ArbolAVL` (nombres, D6) | Búsqueda por nombre y por prefijo con `rango`. **Declarado:** son 140 nombres que no cambian (choca con la premisa 1); un arreglo ordenado con búsqueda binaria rendiría igual. Se reutiliza el AVL por el prefijo |
| `ArbolSegmentos` | Uno por servicio activo en el nivel detalle |

### 6.4 Dónde quedó en el código (etapa 3, 9-dic)

| Pregunta | Método de `simulador/red.py` | Algoritmo | En el `Simulador` |
|---|---|---|---|
| ¿La red está bien conectada? | `validar` (lo llama `crear_red`) | DFS + fuertemente conexo | al armar la red, la primera vez que se consulta |
| ¿Cuál es el itinerario más rápido? | `itinerario` (árbol guardado por origen, D4) | Dijkstra + reconstruir camino | `camino(origen, destino, "tiempo")` |
| ¿Con cuántos buses llego? | `menos_buses` | BFS en `G_T` | `camino(origen, destino, "transbordos")` |
| ¿Hasta dónde llego con k paradas? | `alcance` | BFS con límite | `alcance(origen, paradas)` |
| ¿Desde qué portal sale el expreso? | `despacho` (calculado una vez) | Dijkstra con varias fuentes | listo para el bloque E |
| ¿Cómo se llama esa estación? | `buscar` | AVL de nombres (`rango` por prefijo) | `buscar_estaciones(texto)` |

**Dos niveles de detalle (§2.1 del plan):** el nivel **red** (todas las estaciones, flujos agregados)
siempre está activo; el nivel **detalle** (buses y pasajeros individuales, lo de la Fase 2) solo para
los servicios seleccionados. Un pasajero que hace transbordo a un servicio no activo pasa al nivel red,
y al activar una troncal sus filas arrancan con la espera que ya traía el nivel red.
