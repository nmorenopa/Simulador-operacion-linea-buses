# Grafos · Nicolás — Dijkstra con montículo de mínimos

Archivo: `estructuras/caminos_minimos.py` · Pruebas: `tests/test_caminos_minimos.py`

## 1. Qué hace

`dijkstra(grafo, fuentes)` calcula el **menor tiempo** desde una o varias estaciones de
partida hasta todas las demás. Devuelve `(dist, pred)`, dos `ArregloDinamico` de tamaño V:

| Arreglo   | Qué guarda                                         | Si no se llega |
|-----------|----------------------------------------------------|----------------|
| `dist[v]` | Menor tiempo hasta `v` desde la fuente más cercana | `INFINITO`     |
| `pred[v]` | Vértice desde el que se llega a `v`                | `-1`           |

Las fuentes también tienen `pred = -1`.

Contrato:

- **Grafo:** solo usa `cantidad_vertices()` y `vecinos(u)`, que devuelve tuplas
  `(destino, peso)`. No importa ninguna clase `Grafo`.
- **`fuentes`:** es un `ArregloDinamico` de enteros, aunque sea una sola fuente.
- **Errores:** `fuentes` vacío lanza `ValueError`. Una fuente que no existe lanza
  `IndexError`, que sale solo de `cambiarposicion`, incluso con `-1`.

## 2. La idea (el agua por los tubos)

Desde el origen se riega agua por tubos, y cada tubo tarda un tiempo distinto. A cada estación
el agua llega primero por el camino más rápido. Dijkstra simula eso en cada paso:

1. De todas las estaciones "mojadas" pero no cerradas, toma la de **menor tiempo**.
2. La da por **definitiva**.
3. **Relaja** a sus vecinos.

**Relajar una arista** `u → v` con peso `p`:

```
si dist[u] + p < dist[v]:     # por u llego más rápido a v
    dist[v] = dist[u] + p
    pred[v] = u
```

## 3. Por qué necesita el montículo de mínimos

"Tomar la de menor tiempo" una y otra vez es justo lo que hace `Monticulo("minimos")`:
`extraer_raiz()` siempre entrega el menor, en O(log n).

Sin montículo habría que recorrer los V vértices en cada paso para buscar el mínimo, lo que
da O(V²). Con el montículo cada extracción cuesta O(log n).

Las tuplas `(distancia, id)` se comparan primero por distancia y, si empatan, por id. Los dos
son números, así que nunca hay `TypeError`. Por eso `(10, D)` sale antes que `(10, E)`, ya
que D = 3 < E = 4.

## 4. Borrado perezoso (Dijkstra sin "disminuir clave")

Nuestro montículo no tiene una operación para "bajarle la clave" a un elemento que ya está
adentro. La solución:

1. Cuando `dist[v]` mejora, **no se busca** la tupla vieja de `v`. Se **inserta una nueva**,
   `(nueva_dist, v)`.
2. La tupla vieja se queda en el montículo.
3. Cuando sale, se compara con lo que dice `dist`. Si `d > dist[u]`, ya está obsoleta: se
   **descarta antes de relajar**, porque relajar con ella haría trabajo de más.

Es la misma idea de la **invalidación perezosa de las alertas** del montículo de máximos
(`_alerta_valida`). En vez de sacar un elemento del medio del montículo, que es caro, se deja
adentro y se ignora cuando sale si ya no es válido.

### Traza a mano (grafo de ejemplo, desde A)

Aristas: `A→B 4, A→C 2, B→D 5, C→B 1, C→D 8, C→E 10, D→E 2, D→F 6, E→F 2`
(A=0, B=1, C=2, D=3, E=4, F=5).

| Paso | Sale     | ¿Válida?   | Relaja                    | dist (A B C D E F) |
|------|----------|------------|---------------------------|--------------------|
| 0    | —        | —          | inserta (0, A)            | 0 ∞ ∞ ∞ ∞ ∞        |
| 1    | (0, A)   | sí         | B = 4, C = 2              | 0 4 2 ∞ ∞ ∞        |
| 2    | (2, C)   | sí         | B = 3 (mejora), D = 10, E = 12 | 0 3 2 10 12 ∞ |
| 3    | (3, B)   | sí         | D = 8 (mejora)            | 0 3 2 8 12 ∞       |
| 4    | (4, B)   | no (4 > 3) | —                         | igual              |
| 5    | (8, D)   | sí         | E = 10 (mejora), F = 14   | 0 3 2 8 10 14      |
| 6    | (10, D)  | no (10 > 8)| —                         | igual              |
| 7    | (10, E)  | sí         | F = 12 (mejora)           | 0 3 2 8 10 12      |
| 8    | (12, E)  | no         | —                         | igual              |
| 9    | (12, F)  | sí         | (sin vecinos)             | igual              |
| 10   | (14, F)  | no         | —                         | final              |

Resultado: `dist = [0, 3, 2, 8, 10, 12]`, `pred = [-1, 2, 0, 1, 3, 4]`.
Camino a F: **A → C → B → D → E → F**, 5 aristas y 12 minutos.

Las tuplas descartadas (pasos 4, 6, 8 y 10) son las "viejas" del borrado perezoso.

**Comparación con BFS:** BFS da A → B → D → F, con 3 aristas pero 15 minutos. Menos paradas
no es lo mismo que menos tiempo. El planificador muestra las dos opciones: "menos transbordos"
(BFS) y "menor tiempo" (Dijkstra).

## 5. Complejidad: O(E log V)

- Crear `dist` y `pred`: O(V).
- Cada arista se relaja a lo sumo una vez por cada vez que su origen sale válido, y cada
  vértice sale válido una sola vez. Por eso entran **como máximo E tuplas**, más las fuentes.
- Cada `insertar` o `extraer_raiz` cuesta O(log E). En total: **O(E log E)**.
- Como E ≤ V², log E ≤ log V² = 2 log V. Entonces **O(E log E) = O(E log V)**.

## 6. Por qué no admite pesos negativos

Dijkstra da por **definitivo** un vértice cuando lo saca del montículo. Si hubiera una arista
negativa más adelante, podría aparecer después un camino más corto hacia un vértice ya cerrado,
y el algoritmo no lo corregiría.

Los tiempos de viaje y las esperas nunca son negativos. Por eso el `Grafo` los rechaza desde
`agregar_arista` (Pablo) y Dijkstra no los revisa.

## 7. Varias fuentes (portal más cercano)

Si todos los portales se ponen en `fuentes`:

- Todos arrancan con `dist = 0` y entran al montículo.
- `dist[v]` queda como el tiempo desde **el portal más cercano** a `v`.
- Para saber **cuál** portal fue, se sigue `pred` desde `v` hasta un vértice con `pred = -1`.

Esto reemplaza a `_portal_mas_cercano` de la Fase 2, que recorría el anillo, con un solo cálculo.

Ejemplo con fuentes `[0, 3]`: `dist = [0, 3, 2, 0, 2, 4]`, `pred = [-1, 2, 0, -1, 3, 4]`.
F llega desde D (D → E → F, 4 minutos).

## 8. Guardar el resultado una sola vez (decisión D4)

Un Dijkstra desde un origen `o` resuelve a la vez el camino de `o` a **todos** los destinos:
`pred` forma un árbol de caminos mínimos con raíz en `o`.

Por eso se corre **una vez por estación de origen** y su `pred` se guarda en un
`ArregloDinamico` donde la posición es la estación de origen (vale `None` mientras no se ha
calculado). Los pasajeros que nazcan después en esa estación reutilizan el árbol. El costo
baja de "un Dijkstra por pasajero" a "como máximo uno por estación".

Esa tabla vive en el Simulador, no en `caminos_minimos.py`: el TDA no sabe de ella.

## 9. Preguntas de sustentación

**¿Cómo hacen Dijkstra sin "disminuir clave"?**
Con borrado perezoso. Cuando una distancia mejora se inserta una tupla nueva y la vieja se
deja en el montículo. Al sacarla, si `d > dist[u]`, está obsoleta y se descarta antes de
relajar. Es lo mismo que hacen las alertas con `_alerta_valida`.

**¿Por qué no admite pesos negativos?**
Porque un vértice se da por definitivo al sacarlo del montículo. Una arista negativa podría
mejorarlo después y el algoritmo ya no lo revisaría. En el sistema no hay tiempos negativos y
`agregar_arista` los rechaza.

**¿Cómo se modela un transbordo?**
Como **bajar + abordar**. El pasajero se baja de una ruta y espera a la siguiente en la misma
estación. Esa espera es una arista cuyo peso es **medio intervalo** de la ruta a la que sube:
si los buses pasan cada `intervalo` minutos y el pasajero llega en un momento cualquiera, en
promedio espera `intervalo / 2`.

Para Dijkstra el transbordo es una arista más, con peso ≥ 0. El algoritmo no cambia: sumar
ese peso es lo que hace que "menor tiempo" a veces prefiera menos transbordos.

## 10. Pruebas (`tests/test_caminos_minimos.py`)

Se prueban con el `GrafoFalso` de la guía, sin el código de Pablo ni el de Santiago.

| Caso                                     | Esperado                                       |
|------------------------------------------|------------------------------------------------|
| Ejemplo con fuentes `[0]`                | dist `[0,3,2,8,10,12]`, pred `[-1,2,0,1,3,4]`  |
| Camino a F (siguiendo `pred` a mano)     | `[0,2,1,3,4,5]`, 12 min                        |
| Fuentes `[0,3]`                          | dist `[0,3,2,0,2,4]`, pred `[-1,2,0,-1,3,4]`   |
| Vértice aislado                          | dist `inf`, pred `-1`                          |
| Dos aristas 0→1 con pesos 5 y 2          | `dist[1] = 2`                                  |
| Arista de peso 0                         | funciona                                       |
| Un solo vértice sin aristas              | dist `[0]`, pred `[-1]`                        |
| Fuente inexistente (99 y -1)             | `IndexError`                                   |
| Sin fuentes                              | `ValueError`                                   |
| Varias fuentes: de qué portal viene      | se sigue `pred` hasta `-1`                     |
| Desde un vértice sin salidas             | todos los demás `inf`                          |
| Fuente repetida                          | mismo resultado                                |
| `vecinos(u)` no se modifica              | igual antes y después                          |
