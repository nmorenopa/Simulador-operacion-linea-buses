# Recorridos en grafos: BFS, DFS y reconstrucción de caminos

## 1. Recorrido BFS (búsqueda por anchura)

BFS permite recorrer un grafo comenzando desde un vértice de origen y visitando primero los vértices que están más cerca de él en cantidad de aristas. Es decir, primero revisa las estaciones a una conexión del origen, después las que están a dos conexiones, luego las que están a tres y así sucesivamente.

### ¿Por qué BFS utiliza una cola?

BFS utiliza una **cola**, que trabaja con la regla FIFO (*First In, First Out*): el primer elemento que entra es el primero que sale.

Esto es importante porque los vértices se deben explorar por niveles o por ondas. Cuando se descubre un vecino, se agrega al final de la cola. Después se procesa el vértice que llevaba más tiempo esperando. De esta manera se revisan primero las estaciones que tienen menor cantidad de aristas desde el origen.

En el código se utilizan los métodos `agregar()`, `borrar()` y `esta_vacio()` de la clase `Cola`.

### ¿Qué información devuelve BFS?

La función `bfs(grafo, origen, limite=None)` devuelve dos arreglos dinámicos:

- `distancia`: guarda la cantidad de aristas desde el origen hasta cada vértice. Si un vértice no es alcanzable, su valor queda en `INFINITO`.
- `predecesor`: guarda el vértice desde el que se llegó a cada vértice. El predecesor del origen es `-1`, porque el origen no tiene un vértice anterior dentro del recorrido.

BFS **ignora el peso** de las aristas. Por eso, la distancia que calcula representa el número de conexiones recorridas y no el tiempo que se demora el viaje.

### ¿Por qué se marca un vértice al encolarlo?

Cuando BFS encuentra por primera vez un vecino, actualiza su distancia y su predecesor, y luego lo agrega a la cola. Se marca como descubierto **al encolarlo y no al sacarlo**.

Esto evita que otro vértice lo encuentre antes de que sea procesado y lo agregue otra vez a la cola. Así, cada vértice se incorpora como máximo una vez.

### BFS con límite

La función también puede recibir el parámetro `limite`. Este indica hasta cuántas aristas desde el origen se permite llegar.

Si se extrae de la cola un vértice cuya distancia es igual o mayor que el límite, ese vértice no se expande: no se revisan sus vecinos. Por eso, los vértices que solo podrían alcanzarse pasando por él permanecen con distancia `INFINITO` si todavía no habían sido descubiertos.

Por ejemplo, con `limite=1`, BFS desde el vértice `0` descubre los vértices que están a una arista de distancia, pero no continúa desde ellos hacia los siguientes niveles.

La complejidad de BFS es **O(V + E)**, donde `V` es la cantidad de vértices y `E` la cantidad de aristas: cada vértice se encola una vez y se revisan las aristas de los vértices que se expanden.

## 2. Recorrido DFS (búsqueda en profundidad)

DFS recorre un grafo avanzando por un camino todo lo posible antes de regresar para explorar otras alternativas. Cuando llega a un vértice que no tiene vecinos nuevos por visitar, retrocede y continúa desde un punto anterior.

### ¿Por qué DFS utiliza una pila?

DFS utiliza una **pila**, que trabaja con la regla LIFO (*Last In, First Out*): el último elemento que entra es el primero que sale.

La pila permite recordar los vértices pendientes y regresar al más reciente cuando ya no se puede seguir avanzando por el camino actual. Por eso DFS explora primero en profundidad.

En cambio, BFS utiliza una cola porque necesita terminar de explorar un nivel antes de pasar al siguiente. Si se intercambiaran estas estructuras, cambiaría el orden de exploración: una cola no mantendría el comportamiento de profundidad de DFS y una pila no mantendría el recorrido por niveles de BFS.

## 3. ¿Por qué BFS no encuentra necesariamente el menor tiempo?

BFS encuentra un camino con la menor cantidad de aristas, pero no necesariamente el camino que tarda menos tiempo. Esto sucede porque BFS ignora los pesos de las conexiones.

En el grafo de ejemplo de la guía, desde el vértice `0` hasta el vértice `5`:

- BFS encuentra el camino `[0, 1, 3, 5]`. Tiene **3 aristas** y tarda `4 + 5 + 6 = 15` minutos.
- Dijkstra encuentra el camino `[0, 2, 1, 3, 4, 5]`. Tiene **5 aristas**, pero tarda **12 minutos**.

Por lo tanto, BFS elige el camino con menos conexiones, mientras que Dijkstra puede elegir uno con más conexiones si el peso total es menor. Para buscar el menor tiempo cuando las aristas tienen pesos, se utiliza Dijkstra y no BFS.

## 4. Reconstrucción del camino

BFS y Dijkstra calculan distancias y guardan los predecesores, pero no devuelven directamente la secuencia completa de vértices que forma el camino. Para obtenerla se utiliza la función `reconstruir_camino(pred, dist, destino)`.

La función trabaja de la siguiente manera:

1. Comprueba si `dist[destino]` es `INFINITO`. Si lo es, significa que no se puede llegar al destino y devuelve un `ArregloDinamico` vacío.
2. Si el destino es alcanzable, comienza desde él y consulta su predecesor.
3. Va siguiendo los predecesores hacia atrás hasta encontrar `-1`, que indica que llegó al origen.
4. Como este recorrido queda en orden inverso, utiliza una pila para invertirlo.
5. Finalmente, pasa los vértices de la pila a un `ArregloDinamico` y devuelve el camino desde el origen hasta el destino.

Por ejemplo, si los predecesores indican que para llegar a `5` se pasó por `3`, luego por `1` y finalmente se comenzó en `0`, al retroceder se obtiene `5 → 3 → 1 → 0`. La pila permite devolverlo en el orden correcto: `[0, 1, 3, 5]`.

Si el destino es el mismo origen, el camino devuelto contiene solamente ese vértice, por ejemplo `[0]`.

La complejidad de reconstruir el camino es **O(L)**, donde `L` es la cantidad de vértices que contiene el camino reconstruido.

## 5. Cuidados importantes de la implementación

- **BFS ignora el peso:** `distancia` cuenta aristas, no minutos ni otros costos.
- **Marcar al encolar:** un vértice se registra como descubierto cuando se agrega a la cola, no cuando se extrae. Así se evita agregarlo varias veces.
- **Respetar el límite:** si un vértice no se expande porque alcanzó el límite, sus vecinos no se descubren a través de él y pueden permanecer con distancia `INFINITO`.
- **Destino no alcanzable:** `reconstruir_camino` devuelve un arreglo dinámico vacío cuando `dist[destino]` es `INFINITO`.
- **El origen tiene predecesor `-1`:** este valor indica cuándo debe terminar el retroceso al reconstruir el camino.
- **Comprobar que la cola no esté vacía:** `Cola.borrar()` devuelve `None` cuando la cola está vacía. Por eso el recorrido utiliza `while not cola.esta_vacio()` antes de extraer un elemento.
