# Explicación de las estructuras de datos

Este documento explica, con palabras sencillas, **cada estructura de datos del simulador**: qué es,
cómo funciona por dentro, dónde la usamos y por qué es la adecuada.

Todas están hechas a mano por el equipo en la carpeta `estructuras/`. No se usó ninguna librería que
las reemplace (ni `heapq`, ni `bisect`, ni `networkx`). Además, `estructuras/` no sabe nada de buses
ni de pasajeros: son piezas genéricas. El que las usa para TransMilenio es `simulador/`.

---

## 0. Antes de empezar: dos ideas que se repiten

**Estructura de datos.** Es una forma de **guardar y organizar** información para que ciertas
preguntas se respondan rápido. Ninguna es "la mejor" para todo. Cada una sirve para un tipo de
pregunta, y el trabajo del equipo fue elegir la correcta para cada parte del simulador.

**Costo de una operación (notación O grande).** Dice cómo crece el trabajo cuando crecen los datos
(n = cantidad de elementos):

| Notación | Se lee | Qué significa en la práctica |
|---|---|---|
| O(1) | constante | Tarda lo mismo con 10 o con 10 millones de datos |
| O(log n) | logarítmico | Con el doble de datos, apenas un paso más (1.000 datos ≈ 10 pasos) |
| O(n) | lineal | Con el doble de datos, el doble de trabajo (recorrer todo) |
| O(n log n) | casi lineal | Un poco más que recorrer todo |
| O(n²) | cuadrático | Con el doble de datos, cuatro veces el trabajo |

---

## 1. Mapa general: qué estructura hace qué

| Estructura | En una frase | Dónde se ve en el simulador |
|---|---|---|
| **Nodo** | Una cajita con un dato y una flecha al siguiente | Por dentro de la Pila y la Cola |
| **Arreglo dinámico** | Una fila de casillas numeradas que crece sola | Buses, andenes, pasajeros a bordo y casi todo lo demás |
| **Pila** | El último que entra es el primero que sale | Botón **Deshacer**, DFS y reconstruir caminos |
| **Cola** | El primero que llega es el primero que sale | Fila de cada nivel de prioridad, BFS e itinerario del pasajero |
| **Cola con prioridad** | Fila preferencial: primero los prioritarios | La fila de pasajeros de cada andén |
| **Cola circular** | Una fila cuyo final se une con el comienzo | El recorrido de cada bus, que va y vuelve sin fin |
| **Árbol AVL** | Un árbol ordenado que se mantiene equilibrado solo | Panel **Esperas largas** y buscador de estaciones |
| **Montículo** (de máximos y de mínimos) | Un árbol que siempre tiene el mayor (o el menor) arriba | Panel **Atender ahora** (máximos) y Dijkstra (mínimos) |
| **Árbol de segmentos** | Un árbol que resume rangos de una lista | Panel **Panorama por sector** |
| **Grafo** | Puntos unidos por flechas | La red troncal completa: mapa, viajes y alcance |
| **BFS** (algoritmo) | Explorar por ondas, de lo cercano a lo lejano | Viaje con **menos buses** y pestaña **Alcance** |
| **DFS** (algoritmo) | Explorar hasta el fondo y devolverse | Comprobar que la red está bien conectada |
| **Dijkstra** (algoritmo) | Encontrar el camino de menor tiempo | Viaje **más rápido** |

---

## 2. Estructuras lineales (vienen de la Fase 1 y siguen todas en uso)

En la Fase 1 el simulador era una línea circular de 8 paradas. Desde entonces creció a una ruta real
y luego a la red completa, y **ninguna de estas estructuras se quitó**: todas siguen trabajando.

### 2.1 Nodo

- **Qué es:** una cajita con dos cosas: un **dato** y una referencia (una "flecha") al **siguiente**
  nodo.
- **Analogía:** los vagones de un tren. Cada vagón sabe cuál va detrás de él.
- **Para qué sirve:** encadenando nodos se arma una **lista enlazada**, que crece de a un elemento
  sin reservar espacio de antemano.
- **Dónde lo usamos:** es la pieza con la que están hechas la **Pila** y la **Cola**.

### 2.2 Arreglo dinámico

- **Qué es:** casillas numeradas (0, 1, 2…) una al lado de la otra. Se puede ir directo a cualquier
  casilla por su número, en O(1).
- **Cómo crece:** cuando se llena, crea un arreglo **1,618 veces más grande** (el número áureo) y
  copia todo. Copiar es caro, pero pasa tan pocas veces que, en promedio, agregar al final sigue
  costando O(1) (se dice "O(1) amortizado").
- **Analogía:** los asientos numerados de un bus. En cada parada puede bajarse **cualquiera**, no
  solo el primero o el último.
- **Dónde lo usamos:** en casi todo.
  - Los pasajeros a bordo de cada bus (capacidad real: 250).
  - La flota de buses y los andenes de la ruta.
  - La tabla de tramos: la casilla *i* dice cuánto dura el viaje que sale del andén *i*.
  - Por dentro del montículo, del árbol de segmentos y del grafo, que guardan sus datos en arreglos
    dinámicos.
- **Por qué:** necesitamos acceso por posición rápido y una colección que crezca durante la
  simulación.

### 2.3 Pila (LIFO)

- **Qué es:** una colección donde **el último en entrar es el primero en salir** (en inglés, *Last
  In, First Out*). Solo se trabaja por arriba: `apilar` y `desapilar`, ambos en O(1).
- **Analogía:** una pila de platos. Se pone y se quita siempre el de encima.
- **Dónde la usamos:**
  - **Botón Deshacer.** Cada despacho de un bus expreso se apila. Deshacer saca el último. Si el
    expreso todavía va vacío, se retira; si ya subió gente, no se puede deshacer.
  - **DFS** (sección 4.3): guarda los caminos que faltan por explorar.
  - **Reconstruir un camino** (sección 4.5): da la vuelta a la lista de estaciones para que quede en
    orden.

### 2.4 Cola (FIFO)

- **Qué es:** una colección donde **el primero en llegar es el primero en salir** (*First In, First
  Out*). Se agrega por detrás y se saca por delante, ambos en O(1).
- **Analogía:** la fila de un banco.
- **Dónde la usamos:**
  - Dentro de la cola con prioridad: en cada nivel, los pasajeros suben **en orden de llegada**.
  - **BFS** (sección 4.2): garantiza que se exploren primero las estaciones cercanas.
  - El **itinerario** de un pasajero en la red: la lista de tramos "toma este bus y bájate aquí", en
    el orden en que los va a hacer.

### 2.5 Cola con prioridad (arreglo de colas)

- **Qué es:** una **Cola por cada nivel** de prioridad. Siempre sale primero alguien del nivel más
  alto y, entre iguales, el que llegó antes.
- **Analogía:** la fila preferencial de un banco.
- **Dónde la usamos:** en la **fila de cada andén**, con dos niveles fijos: prioritarios (8 % de los
  pasajeros) y normales. Cuando llega un bus, suben primero los prioritarios. Si no caben todos, los
  demás se quedan esperando el siguiente. En la ficha de estación se ve: **los puntos azules suben
  primero**.
- **Por qué no un montículo aquí:** con solo dos niveles fijos, un arreglo de colas es más simple y
  atiende en O(1). El montículo se reservó para las alertas, donde la prioridad es un número que
  cambia todo el tiempo (sección 3.2).

### 2.6 Cola circular

- **Qué es:** una cola cuyo final está unido con el comienzo. Avanzar es **rotar**: el que sale por
  delante vuelve a entrar por detrás.
- **Analogía:** una rueda de la fortuna.
- **Dónde la usamos:** en el **recorrido de cada bus**. Una ruta de ida y vuelta es un ciclo de
  andenes: los de ida (por ejemplo, B28 hacia Portal Norte) y los de vuelta (F28 hacia Portal
  Américas). Cada bus tiene su propia cola circular y rota cada vez que llega a un andén. Al pasar por
  el portal "cambia de letra" solo, porque la letra se deduce del sentido del andén.

```
 posición:  0 ............ 12 | 13 ............ 25
 andén:    P.Américas → P.Norte | P.Norte → P.Américas
 sentido:  B28 (al norte)       | F28 (al sur)        → y vuelve a empezar
```

Con cualquiera de las 38 rutas que se pueden simular pasa lo mismo: la C17/H17, por ejemplo, es un
ciclo de 44 andenes.

---

## 3. Árboles (llegaron en la Fase 2)

Un **árbol** organiza los datos en niveles: un elemento de arriba (la **raíz**) y, debajo de cada uno,
sus **hijos**. Si cada elemento tiene como máximo dos hijos, es un **árbol binario**. Los árboles
sirven para que muchas operaciones cuesten O(log n) en lugar de O(n): en vez de revisar todo, se baja
por una sola rama.

Las tres estructuras de esta sección responden **tres preguntas distintas del operador**:

| Estructura | Pregunta que responde | Panel |
|---|---|---|
| Montículo de máximos | ¿Qué andén atiendo primero? | Atender ahora |
| Árbol de segmentos | ¿Cómo está este tramo de la ruta que elegí? | Panorama por sector |
| Árbol AVL | ¿Quiénes esperaron más de N minutos, y dónde? | Esperas largas |

### 3.1 Árbol AVL (árbol de búsqueda que se equilibra solo)

- **Qué es:** un árbol binario de búsqueda: los menores van a la izquierda y los mayores a la
  derecha. Lo especial del AVL es que **se mantiene equilibrado**: si una rama crece demasiado, una
  **rotación** lo reacomoda. Así su altura siempre es pequeña (O(log n)) y nunca se vuelve una lista
  larga.
- **Analogía:** un archivador que se reorganiza solo. Cada carpeta entra directo en su lugar y se
  puede pedir "todo lo que hay desde la etiqueta X hasta la Y".
- **Operaciones:** insertar en O(log n); pedir un rango en O(log n + k), con k = cuántos resultados
  salen; mínimo y máximo en O(log n).

**Uso 1: índice de esperas (panel Esperas largas).**
- Cada pasajero que **sube a un bus** se guarda con la clave `(minutos que esperó, id del pasajero)`.
  El id evita que dos pasajeros con la misma espera choquen.
- El operador mueve un control ("esperaron 15 min o más") y el AVL entrega a todos los que cumplen,
  agrupados por andén y separando normales y prioritarios.
- **Por qué AVL:** las esperas llegan desordenadas. Un arreglo ordenado tendría que correr elementos
  en cada inserción (O(n)). Un diccionario (hash) encuentra un valor exacto, pero no responde "entre
  15 y 30 minutos". Un contador da un número, pero no dice quiénes ni dónde.

**Uso 2: buscador de estaciones (Fase 3).**
- Las 140 estaciones se guardan con el **nombre** como clave. Al escribir "portal a", el AVL entrega
  todas las que empiezan así con una consulta de rango.
- Lo decimos con honestidad: son nombres fijos que no cambian, y un arreglo ordenado con búsqueda
  binaria rendiría igual. Reutilizamos el AVL porque ya teníamos la búsqueda por rango.

**Límites:** solo aparecen los pasajeros que ya abordaron, y nuestro AVL no tiene "eliminar" (no lo
necesitamos).

### 3.2 Montículo (de máximos y de mínimos)

- **Qué es:** un árbol binario casi completo guardado dentro de un arreglo: el padre de la posición
  *i* está en `(i - 1) // 2` y sus hijos en `2i + 1` y `2i + 2`. En un montículo de **máximos**, cada
  padre es mayor o igual que sus hijos, así que **el mayor siempre está en la raíz**. En uno de
  **mínimos**, al revés: arriba está el menor.
- **Lo importante:** no ordena todo. Solo garantiza quién va primero, y eso lo hace barato:
  - ver el primero, O(1);
  - insertar o sacar el primero, O(log n).
- **Analogía:** el *triage* de urgencias. Se atiende primero al más grave, no al que llegó primero.

**Montículo de máximos: la cola de atención del operador (panel Atender ahora).**
- Cuando un andén se **satura**, se publica una alerta con su **severidad** = personas esperando ÷
  capacidad del bus. Por ejemplo, ×2,1 significa que hay gente para llenar más de dos buses.
- La alerta más grave queda arriba. **"Atender la más urgente"** la saca y despacha un **bus expreso
  vacío** desde el portal más cercano.
- **Por qué montículo:** la severidad es un número continuo que cambia todo el tiempo, no unos pocos
  niveles fijos. Un arreglo ordenado costaría O(n) por cada alerta nueva.
- **Truco de la "invalidación perezosa":** el montículo no puede cambiar un elemento del medio. Si la
  severidad de un andén cambia un 20 % o más, se publica una alerta nueva y la vieja se descarta
  cuando llega arriba (si ya no es la vigente, si el andén ya no está saturado o si ya va un bus en
  camino).

**Montículo de mínimos: el motor de Dijkstra (Fase 3).** Dijkstra necesita sacar una y otra vez "la
estación más cercana que falta por revisar". Eso es justo sacar la raíz de un montículo de mínimos
(sección 4.4).

### 3.3 Árbol de segmentos

- **Qué es:** un árbol binario donde cada hoja es una posición de una lista y cada nodo de arriba
  guarda el **resumen** de todas las hojas que tiene debajo. Para preguntar por un rango, se juntan
  unos pocos nodos que lo cubren exactamente, sin recorrer todas las posiciones.
- **Analogía:** un torneo por llaves. Para saber quién es el mejor entre los jugadores 5 y 12, basta
  con mirar las dos o tres llaves que los cubren.
- **Operaciones:** consultar un rango, O(log n); cambiar una posición, O(log n); resumen total, O(1).

**Dónde lo usamos (panel Panorama por sector):**
- Las hojas son los andenes de la ruta simulada (26 en el B28/F28). Cada hoja guarda la severidad de
  su alerta y si está **pendiente**, es decir, saturada y sin bus en camino.
- El resumen de un grupo de andenes es: **cuántos pendientes hay** (se suman) y **cuál es el más
  crítico** (gana la severidad mayor).
- El operador elige "desde" y "hasta" y el árbol responde al instante.
- **Por qué árbol de segmentos:** el operador elige el sector en el momento, así que un contador por
  zonas fijas no sirve. Recorrer el sector costaría O(n). Además se eligió guardar las alertas y no
  "cuánta gente espera", porque las alertas cambian pocas veces por segundo y la gente cambia en todos
  los andenes a la vez.

**Un solo punto de actualización.** El árbol de segmentos es una copia resumida de lo que dice el
montículo. Para que nunca se contradigan, un único método del simulador actualiza los dos juntos.

---

## 4. Grafos y sus algoritmos (llegaron en la Fase 3)

### 4.1 Grafo (lista de adyacencia)

- **Qué es:** un conjunto de **vértices** (puntos) unidos por **aristas** (flechas). Si las flechas
  tienen sentido, el grafo es **dirigido**. Si llevan un número (segundos, metros), es
  **ponderado**.
- **Por qué hace falta:** con una sola ruta bastaba la cola circular, porque cada andén tiene un solo
  "siguiente". En la red troncal, una estación tiene **muchos siguientes**: decenas de servicios se
  cruzan, comparten estaciones y algunos se saltan paradas (los expresos). Preguntar "¿cómo llego de
  A a B?" ya no tiene una sola respuesta. Eso es un grafo.
- **Cómo lo guardamos:** un arreglo dinámico con una casilla por vértice. En cada casilla, otro arreglo
  con las flechas que **salen** de ese vértice, como `(destino, peso)`.

```
   0 (A) → [(1, 4), (2, 2)]        de A se puede ir a B (4 min) o a C (2 min)
   1 (B) → [(3, 5)]
   2 (C) → [(1, 1), (3, 8), (4, 10)]
```

- **Por qué lista y no matriz:** una matriz guarda una casilla para cada pareja de vértices, haya
  flecha o no. Nuestro grafo más grande tiene 1.448 vértices: una matriz tendría unos 2,1 millones de
  casillas y solo el 0,17 % estarían llenas. Con la lista, preguntar por los vecinos de un vértice
  cuesta lo que tenga ese vértice, no lo que tenga todo el grafo.
- **Operaciones:** agregar un vértice o una flecha, O(1) amortizado; pedir los vecinos, O(1).

**Tres grafos con el mismo código.** Con el mismo TDA armamos tres grafos de la red, y cada uno
responde una pregunta:

| Grafo | Vértices | Una flecha significa… | Sirve para |
|---|---|---|---|
| **Físico** | Las 140 estaciones | Algún bus va de esta estación a la otra sin parar (peso: segundos) | Comprobar la red y calcular el alcance |
| **De servicios** | Cada estación y cada pareja (estación, servicio) | Viajar en un servicio, subirse (peso: la espera) o bajarse (peso 0) | El viaje más rápido, con sus transbordos |
| **De transbordos** | Las 140 estaciones | Algún servicio pasa por esta estación y después por la otra | El viaje con menos buses |

En el grafo de servicios, un **transbordo** es bajarse de un bus y subirse a otro, y cuesta la espera
del nuevo bus (medio intervalo entre buses). Así Dijkstra "sabe" que cambiar de bus tiene un precio.

### 4.2 BFS: recorrido por anchura (usa una Cola)

- **Qué hace:** explora **por ondas**. Primero todo lo que está a un paso, luego todo lo que está a
  dos pasos, y así. La **Cola** garantiza ese orden: se termina una onda antes de empezar la
  siguiente.
- **Analogía:** una piedra que cae al agua y forma anillos.
- **Qué responde:** el camino con **menos flechas**, sin importar cuánto pesen.
- **Dónde lo usamos:**
  - **Viaje con menos buses:** en el grafo de transbordos, cada flecha es "un bus". BFS encuentra el
    viaje con menos buses.
  - **Pestaña Alcance:** con un límite de k pasos, entrega las estaciones que quedan a k paradas o
    menos. Por ejemplo, desde Portal Norte hay 18 estaciones a 3 paradas o menos.
- **Costo:** O(V + E), con V vértices y E flechas: cada uno se mira una vez.

### 4.3 DFS: recorrido en profundidad (usa una Pila)

- **Qué hace:** sigue un camino **hasta el fondo** y solo se devuelve cuando no puede seguir. La
  **Pila** recuerda por dónde iba.
- **Analogía:** recorrer un laberinto con un hilo atado a la entrada.
- **Dónde lo usamos: comprobar que la red está bien conectada.** Al cargar la red se revisa que se
  pueda ir de **cualquier estación a cualquier otra**, con dos DFS: uno desde la estación 0 en el
  grafo normal (0 llega a todas) y otro en el grafo con las flechas al revés (todas llegan a 0). Si
  los dos recorridos visitan todo, la red es **fuertemente conexa**. Si no, el simulador avisa qué
  estaciones quedaron sueltas, en lugar de crear pasajeros con destinos imposibles.
- **Sin recursión:** usamos una pila propia en lugar de que la función se llame a sí misma, porque
  Python se detiene cerca de los 1.000 niveles y el grafo de servicios tiene 1.448 vértices.
- **Costo:** O(V + E).

### 4.4 Dijkstra: el camino de menor tiempo (usa un Montículo de mínimos)

- **Qué hace:** de todas las estaciones alcanzadas y todavía sin cerrar, toma **la de menor tiempo**,
  la da por definitiva y revisa sus vecinas: si pasando por ella se llega antes a una vecina, la
  actualiza. Repite hasta terminar.
- **Analogía:** agua que se riega por tubos desde el origen. Llega primero a lo que está más cerca
  en tiempo, no en número de tubos.
- **Por qué el montículo:** "tomar la de menor tiempo una y otra vez" es sacar la raíz de un
  **montículo de mínimos**, en O(log n). Sin él, buscar el mínimo cada vez costaría recorrer todo.
- **Dónde lo usamos:** en el **viaje más rápido** del planificador, sobre el grafo de servicios. El
  resultado dice qué bus tomar, dónde cambiar y cuántos minutos toma (espera más viaje). El árbol de
  caminos de cada estación de origen se calcula la primera vez que se pide y **se guarda** hasta
  reiniciar, para no repetir el cálculo.
- **Varias fuentes a la vez:** si se ponen todos los portales como punto de partida, Dijkstra dice
  qué portal está más cerca de cada estación. Esto quedó implementado y probado en la red para el
  despacho de expresos. En la simulación en vivo, el expreso elige el portal comparando los de su
  propia ruta.
- **Condición:** no admite pesos negativos (no existen tiempos negativos). El grafo los rechaza.
- **Costo:** O((V + E) log V).

**BFS y Dijkstra no se contradicen: responden preguntas distintas.** De Portal Usme a Portal Suba,
en la mañana:
- Dijkstra (más rápido): **84 min con 2 buses**.
- BFS (menos buses): **93 min con 1 bus**.

Menos paradas o menos buses no siempre es menos tiempo. Por eso la interfaz muestra los dos lado a
lado.

### 4.5 Reconstruir el camino (usa una Pila)

BFS y Dijkstra no devuelven el camino armado. Para cada estación devuelven de **qué estación se llegó
a ella** (su "predecesor"). Para armar el camino se sigue esa pista **desde el destino hacia atrás**
hasta el origen, apilando cada estación. Al desapilar, salen en el orden correcto: de origen a
destino. Cuesta O(largo del camino).

---

## 5. Resumen de costos

| Estructura | Operación principal | Costo |
|---|---|---|
| Arreglo dinámico | agregar al final / ir a una posición | O(1) amortizado / O(1) |
| Pila, Cola | meter y sacar | O(1) |
| Cola con prioridad (2 niveles) | meter y sacar | O(1) |
| Cola circular | rotar al siguiente andén | O(1) |
| Árbol AVL | insertar / rango / mínimo y máximo | O(log n) / O(log n + k) / O(log n) |
| Montículo | ver el primero / insertar / sacar el primero | O(1) / O(log n) / O(log n) |
| Árbol de segmentos | consultar rango / actualizar / total | O(log n) / O(log n) / O(1) |
| Grafo | agregar vértice o flecha / vecinos | O(1) amortizado / O(1) |
| BFS, DFS | recorrer desde un origen | O(V + E) |
| Dijkstra | menor tiempo desde una o varias fuentes | O((V + E) log V) |
| Reconstruir camino | seguir los predecesores | O(largo del camino) |

---

## 6. Cómo decidimos dónde usar cada estructura

No metimos estructuras "porque sí". Cada uso tuvo que cumplir estas reglas:

1. **Que los datos cambien.** Si una colección es pequeña y fija, un arreglo simple rinde igual. Una
   estructura avanzada se justifica cuando los datos cambian durante la simulación y se consultan
   muchas veces.
2. **Que sirva al operador.** El objetivo del simulador es **apoyar las decisiones del operador en
   hora pico**. Acelerar una consulta que nadie usa no aporta.
3. **Un trabajo propio por estructura.** Cada una responde una pregunta distinta. Por eso conviven,
   por ejemplo, la cola con prioridad (pasajeros, dos niveles fijos) y el montículo (alertas,
   prioridad continua).
4. **No quitar nada de lo anterior.** Todo lo de la Fase 1 sigue funcionando.

**Con honestidad sobre la escala:** con unas decenas de andenes, recorrer una lista también sería
rápido. El argumento es de diseño: el costo de estas estructuras crece muy despacio, y por eso el
mismo código pasó de una ruta de 13 estaciones a una red de 140 sin cambiar de estructura.
