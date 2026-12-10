# Plan de la Fase 3 — Red troncal completa con grafos

> **Aprobado por Nicolás el 8-dic-2026** (decisiones D1–D4 en §2). La teoría y el pseudocódigo de
> cada TDA nuevo están en `docs/guia_grafos.md`. Sigue el mismo esquema de la Fase 2
> (etapas en orden, piezas pequeñas, aprobación de Nicolás antes de tocar `simulador/` o `api/`).
> Respeta todas las reglas de `CLAUDE.md` y `docs/contexto.md` §4 y §5.

## 0. Punto de partida (lo que ya existe)

| Capa | Hoy | Qué limita para la red |
|---|---|---|
| 1 · `estructuras/` | 9 TDA propios: Nodo, ArregloDinamico, Pila, Cola, ColaPrioridad, ColaCircular, AVL, Montículo (mín. y máx.), Árbol de segmentos | **No hay grafo**. El montículo de **mínimos** está probado pero sin uso: es justo lo que pide Dijkstra |
| 1 · `simulador/` | Un solo servicio (FB28) como **anillo de 26 andenes** en una `ColaCircular`; el id de cada `Parada` es su posición en el anillo | Todo supone "un anillo": `validar_ruta`, `_crear_tramos`, `_elegir_destino`, `_fin_de_sentido`, `_portal_mas_cercano` (ya compara portales, pero recorriendo el anillo) |
| 2 · `api/` | 13 endpoints, un `Simulador` en memoria con candado | `ruta`, `sector` y `reiniciar` hablan de **una** ruta |
| 3 · `web/` | Leaflet, una polilínea, buses animados con `requestAnimationFrame` | Pensada para ~50 buses y 13 estaciones |
| datos | `ruta_fb28.json` generado por scripts reproducibles | El GTFS **completo** (`GTFS_20261013.zip`, 120 MB) y las validaciones de **todas** las troncales ya están en `fuentes_crudas/` |

**Tamaño real de la red troncal** (medido del GTFS con un script de lectura, 8-dic):
121 registros de ruta troncal (agencia 1) que son 103 códigos de servicio; sin los 110–117
(excluidos el 8-dic) quedan **113 registros y 95 códigos** (lista en el anexo A), **144 estaciones** atendidas, **774 conexiones dirigidas**
estación → estación, 179 recorridos distintos (patrones de paradas) de ~13 paradas en promedio.
El GeoJSON oficial trae 152 estaciones con coordenadas. Es decir: **los datos para todas las
troncales ya están descargados**; no hay que salir a buscar nada nuevo.

## 1. Idea central (qué es un grafo aquí y por qué hace falta)

Un **grafo** es un conjunto de **vértices** (puntos) unidos por **aristas** (flechas). Si las
flechas tienen sentido es **dirigido**; si llevan un número (tiempo, distancia) es **ponderado**.
Con un solo anillo bastaba una cola circular; con más de 100 servicios que se cruzan, comparten
estaciones y se saltan paradas (los expresos), la pregunta "¿cómo llega este pasajero de A a B?"
ya no tiene una sola respuesta: eso es un grafo.

Se proponen **dos grafos construidos con el mismo TDA** (un solo código, dos usos, fácil de
defender):

1. **Grafo físico** — vértice = estación (144); arista dirigida = "algún servicio va de esta
   estación a la siguiente sin parar en medio", peso = segundos del GTFS. Sirve para el mapa,
   para comprobar que la red está conectada y para contar estaciones a distancia k.
2. **Grafo de servicios** (grafo "expandido") — vértice = (estación, servicio), unos 2.400, más
   un vértice de "entrada/salida" por estación. Aristas:
   - **viaje**: (E1, B28) → (E2, B28), peso = tiempo del tramo;
   - **abordar**: estación → (estación, servicio), peso = espera estimada (medio intervalo entre buses);
   - **bajar**: (estación, servicio) → estación, peso 0.
   Así un **transbordo** es bajar + abordar otro servicio, y queda castigado por su espera.
   Dijkstra sobre este grafo devuelve el **itinerario real**: qué servicio tomar y dónde cambiar.

| Algoritmo | Pregunta del operador o del pasajero | Estructura propia que usa |
|---|---|---|
| **BFS** (recorrido por anchura) | ¿Con cuántos transbordos como mínimo llego? ¿Qué estaciones quedan a ≤ k paradas? | `Cola` |
| **DFS** (recorrido en profundidad) | ¿La red está conectada? Si cierro una estación, ¿quién queda aislado? (validación de datos y de incidentes) | `Pila` |
| **Dijkstra** | Camino de **menor tiempo** (itinerario del pasajero) y portal más cercano para el despacho (Dijkstra con varias fuentes) | `Monticulo("minimos")` — **por fin en uso** |
| (opcional) **Kruskal** + conjuntos disjuntos | Red mínima que conecta todas las estaciones (solo si sobra tiempo; tiene menos relación con la operación) | nueva `ConjuntosDisjuntos` |

## 2. Decisiones (D1–D4 aprobadas el 8-dic; D5, D6 y D8 firmadas el 9-dic en la etapa 2; D7 sigue como está)

| # | Decisión | Resultado |
|---|---|---|
| D1 | ¿Todos los servicios o una selección? | **Aprobado:** todos los servicios reales del anexo A (sin los 110–117, excluidos por decisión del equipo) **existen siempre** en la red. La simulación detallada (buses circulando y fichas de estación) **solo se activa** para la troncal o los servicios que la interfaz seleccione. Ver §2.1 |
| D2 | Origen–destino del pasajero (no hay matriz OD pública) | **Aprobado:** el destino se sortea **proporcional a la demanda** de cada estación, solo entre las alcanzables, en la hora pico general de Bogotá (mañana y tarde). La interfaz mostrará **hacia qué zonas** va la gente en cada franja. Supuesto nuevo, declarado |
| D3 | Escala de demanda | **Aprobado:** factor `escala_demanda` con valor por defecto **1,0 (el sistema real)**. Se baja solo si una prueba de rendimiento lo exige, y se avisa |
| D4 | Rendimiento de Dijkstra | **Aprobado:** **un solo Dijkstra por estación de origen** y se guarda su árbol de caminos mínimos (`guia_grafos.md` §8.1). Como máximo 144 cálculos en toda la simulación |
| D5 | Representación del grafo | **Lista de adyacencia**: `ArregloDinamico` (vértices por id) de `ArregloDinamico` de aristas. Se explica por qué no matriz: 2.400² = 5,8 millones de celdas casi vacías |
| D6 | Nombres → id de estación sin `dict` de Python | **AVL con clave = nombre** (búsqueda exacta y por prefijo con `rango`). Reutiliza el AVL |
| D7 | Compatibilidad con la Fase 2 | El FB28 se vuelve **una red de un solo servicio**. Las 749 pruebas actuales deben seguir pasando (con ajustes mínimos de nombres si hace falta) |
| D8 | Estructuras de la Fase 2 en la red | AVL: clave `(espera, id)` sigue global, se agrega `id_servicio` al pasajero para filtrar. Montículo de máximos: alertas de toda la red. Árbol de segmentos: **uno por servicio** (cada servicio sigue siendo un recorrido lineal de andenes) |

### 2.1 Cómo encajan D1 y D3: dos niveles de detalle (**aprobado el 8-dic**)

Simular a escala 1,0 **toda** la red con buses y pasajeros individuales es muy pesado para Python
y para el navegador. Por eso D1 se traduce en **dos niveles**:

| Nivel | Qué cubre | Siempre activo | Qué se calcula |
|---|---|---|---|
| **Red** (macro) | Todas las estaciones y servicios | Sí | Llegadas por estación a escala real, destinos sorteados (D2), itinerarios con Dijkstra (D4) y **flujos agregados**: cuánta gente va de cada zona a cada zona y cuánta espera por estación. Son contadores, no objetos `Pasajero` |
| **Detalle** (micro) | La troncal o los servicios seleccionados | Solo al seleccionarlos | Lo de la Fase 2: buses que circulan, `Pasajero` individuales en las colas, AVL, alertas, árbol de segmentos y ficha de estación |

Detalles que se cierran en la etapa 2:
- Qué pasa con un pasajero del nivel detalle que hace transbordo a un servicio **no activo**: se
  propone que salga del detalle y siga como flujo del nivel red.
- Qué es una **zona** para el mapa de flujos: la troncal de la estación es lo más simple. El GeoJSON
  no trae la troncal en un campo, así que la etapa 0 tiene que deducirla de los servicios o del código de estación.
- Al activar una troncal, ¿arranca vacía o se "precalienta" con el estado del nivel red? Se propone
  precalentar: las colas arrancan con la espera que ya traía el nivel red.

## 3. Reglas que no cambian

- El equipo implementa `estructuras/` y `simulador/`; la IA da pistas, pseudocódigo, pruebas y revisa.
- Nada de `heapq`, `networkx`, `dict`/`list` guardados dentro del Simulador: solo estructuras propias.
- La API no tiene lógica de negocio; el navegador manda el reloj; `textContent`; `app.mount` al final.
- Toda cifra sale de un script reproducible (`regenerar_todo.py`) con su fuente F#.
- `legacy/` no se toca.

## 4. Etapas (por capas, en orden; los carriles marcados ‖ van en paralelo)

### Etapa 0 — Datos de la red (IA, en paralelo con la etapa 1) ‖

Lo hace la IA porque es integración de datos, no estructuras; el equipo revisa.

1. Script `datos/investigacion/scripts/paso6_red.py`: del GTFS completo saca servicios troncales,
   patrones de paradas por sentido, tiempos de tramo (mediana por franja) e intervalos entre
   buses por franja (para el peso de "abordar" y para la flota).
2. Cruce con el GeoJSON (coordenadas, nombres oficiales) y con las validaciones (demanda por
   estación y franja). Reporte de estaciones que no casan.
3. Genera `datos/red_troncal.json` (estaciones, servicios, tramos, escenarios mañana/tarde) y
   actualiza `fuentes.md` y `resumen_datos.md`.
4. Prueba: el JSON se regenera idéntico; cada servicio del FB28 coincide con `ruta_fb28.json`.

Decisiones del 8-dic para esta etapa: solo **días hábiles (lunes a viernes) en las franjas pico**
de mañana y tarde; las **variantes cortas** (B12, F23, G12, H75, J23, K54, L18, S43, S46) se incluyen
como servicios **aparte**; **zona = troncal** de la estación.

**Entregable:** `red_troncal.json` + diagnóstico (servicios, estaciones, huecos). **Parada.**

**Estado (9-dic): hecha, con los ajustes R1–R12 aplicados.** Archivos: `scripts/paso6_red.py`,
`generar_red_json.py`, `red/` (CSV, equivalencias, `parametros_red.csv`, `paleta_colores.csv` y
`diagnostico_red.md`), `datos/red_troncal.json` y `tests/test_red_troncal.py` (31 pruebas). La red
tiene **140 estaciones y 90 servicios (76 códigos)**, es fuertemente conexa en cada escenario y todo
servicio activo corre con su pareja. El FB28 de la red coincide exactamente con la Fase 2 en la mañana,
y el proceso es reproducible.

**Revisión del equipo (8-dic): decisiones.** Aplicadas a los datos el 9-dic; valen para todas las
etapas siguientes.

| # | Decisión | Detalle |
|---|---|---|
| R1 | **S19 aprobado** | Peso de una estación como destino en la mañana = sus entradas de la tarde, y al revés (viajes casa–trabajo) |
| R2 | **Franjas reales de la red** | Mañana 05:30–08:30 y **tarde 15:45–18:45** (las 3 horas con más entradas de toda la red; se mantienen con los días del 24 al 31 de agosto). Son ventanas propias de la red: `ruta_fb28.json` (Fase 2) no cambia. El FB28 de la red se sigue comparando con la Fase 2 solo en la mañana |
| R3 | **Corral Portal Dorado = parte de Portal El Dorado** | Es una zona de torniquetes del mismo portal, junto a los alimentadores. Ya estaba así: sus entradas se suman al portal y no es una estación aparte |
| R4 | **Sin servicios sin pareja** | Se quitan los 23 servicios que no tienen pareja de vuelta en ningún escenario (A52, A61, B26, B50, B55, C50, C73, D55, E48, F26, G52, G53, H76, J70, J73, J76, K53, S48, Z61 y las variantes H75, K54, L18 y S43 de 1 a 7 viajes al día). Quedan **90 servicios (76 códigos)**, todos con su anillo de ida y vuelta (`ColaCircular`). Costo conocido: se pierde el 11 % de las salidas de la mañana y el 9 % de la tarde, así que la red tendrá algo más de congestión que la real |
| R5 | **Sin zona Z** | Tibanica, Los Laureles e Islandia salen solas con R4 (solo las atendían el A61 y el Z61). Quedan **140 estaciones** y la red de cada escenario es fuertemente conexa |
| R6 | **Sin incidencias por obras** | El simulador no modela cierres ni eventos sociales: la red es la que describe el GTFS de octubre de 2026 |
| R7 | **Periodo de la demanda de la red: días hábiles del 24 al 31 de agosto (6 días)** | Las validaciones muestran que la red cambió el 22 de agosto: Calle 76 cerró (de unas 31.000 entradas diarias a 0), Calle 72 abrió (de 0 a unas 31.500), Héroes subió un 36 % y Flores bajó un 22 %. Desde ese día la red es la del GTFS. Con el promedio de todo agosto, Calle 72 quedaría con un tercio de su demanda real |
| R8 | **Calle 76: fuera** | Cerrada desde el 22 de agosto y sin servicio en el GTFS. Con R7 su demanda ya está en las estaciones vecinas (dato real, sin repartir a mano) |
| R9 | **Ricaurte (Calle 13): se suma a Ricaurte** | En el GTFS el código 12003 no tiene ningún andén (todos están en Ricaurte NQS, 7111) y sus validaciones son estables todo agosto: es un acceso del mismo complejo, como el corral |
| R10 | **Patio Bonito: se mantiene, con demanda real de octubre** | Tiene servicios en el GTFS de octubre, pero en agosto estaba cerrada por obras (reabrió en septiembre, F18). Sus entradas salen de las validaciones oficiales de octubre de 2026 (F17), días hábiles del 19 al 30, cuando ya se había estabilizado: 1.446 entradas por hora en la mañana y 186 en la tarde |
| R11 | **Flota del GTFS, sin escalar** | Es la operación oficial programada; TransMilenio no programa buses por los colados. La demanda sí se corrige (× 1,2191). Coherencia (mañana): 1.175 salidas por hora × 250 = 293.833 plazas por hora frente a 217.318 pasajeros por hora con evasión (1,35 plazas por pasajero); en la tarde, 1,48. Como cada pasajero ocupa su puesto solo en parte del recorrido, la oferta alcanza en el total, pero queda justa en los portales y en el sentido cargado: ahí debe aparecer la congestión (sección 5 de `red/diagnostico_red.md`) |
| R12 | **Colores por letra de destino** (`docs/paleta_de_colores_transmilenio.md`) | Servicios: el color de su letra; rutas fáciles (1–8) en negro `#000000` con texto blanco; **Soacha (S) con el de Portal Sur, `#009EDF`**; la F con el rojo de la paleta (`#DD0615`). Estaciones: el color de su zona. Este GTFS trae `#FF0000` en todos los servicios, así que el color sale de la paleta (F19) y no del GTFS. Sin TransMiCable |

Las tres preguntas abiertas quedaron resueltas por el equipo el 8-dic (Patio Bonito con datos reales,
Soacha con `#009EDF` y la F con el rojo de la paleta). Sobre la fuente de la paleta: el `routes.txt` del
GTFS **no** trae los colores por letra (ni el de octubre de 2026 ni el de 2025 del Banco Mundial); los
créditos citan la paleta del equipo y el manual de TransMilenio (ver `datos/investigacion/fuentes.md`, F19).

### Etapa 1 — Capa 1: el grafo como TDA (`estructuras/`, equipo) ‖

1. `estructuras/grafo.py`: `Grafo(dirigido=True)` con `agregar_vertice`, `agregar_arista(u, v, peso)`,
   `vecinos(u)`, `cantidad_vertices`, `cantidad_aristas`, `existe_arista`. Genérico: no sabe de buses.
2. `estructuras/recorridos.py` (o métodos del grafo): `bfs(origen)` → distancias en aristas y
   predecesores; `dfs(origen)` → alcanzables; `componentes_conexas()`; `dijkstra(origen | varias fuentes)`
   → distancias y predecesores; `reconstruir_camino(predecesores, destino)` → `Pila`/`ArregloDinamico`.
3. Pruebas pytest (las escribe cada integrante o se hacen después; decisión del 8-dic): grafos de libro (5–6 vértices) con resultado calculado a
   mano, pesos iguales (Dijkstra = BFS), vértices inalcanzables, ciclos, grafo vacío, error con
   peso negativo (Dijkstra no lo admite y debe decirlo).
4. `explicacion_estructuras.md` §5: definición, complejidades (BFS/DFS O(V + E), Dijkstra con
   montículo O((V + E) log V)) y por qué lista de adyacencia.

**Entregable:** grafo + 3 algoritmos con pruebas en verde. **Parada.**

**Estado (9-dic): cerrada.** Archivos según `docs/guias_TDA_Fase final/`: `grafo.py` y
`conectividad.py` (parte de Pablo), `recorridos.py` (Santiago) y `caminos_minimos.py` (Nicolás), cada uno
con sus pruebas, más `tests/test_integracion_grafos.py` con el `Grafo` real. En la revisión del acople:

- La parte de Pablo (`grafo.py`, `conectividad.py`, `test_grafo.py`, `test_conectividad.py`) había
  llegado **vacía** a `main`. Por decisión de Nicolás la escribió la IA, siguiendo su guía, junto con
  `docs/grafos_pablo.md` (anotado en `registro_uso_ia.md`).
- `test_integracion_grafos.py` creaba el grafo con `Grafo(6, dirigido=True)`; el contrato es
  `Grafo(dirigido=True)` + `agregar_vertice()`. Se corrigió y se agregó la revisión de `pred` con varias
  fuentes (tabla A.5).
- `recorridos.py` y `caminos_minimos.py` cumplen el contrato A.4/A.5 sin cambios.
- `componentes_conexas()` del punto 2 quedó reemplazado por `es_fuertemente_conexo` (guías A.4): en un
  grafo dirigido es la pregunta que necesita `validar_red`.
- Pruebas: 51 de grafos (16 del `Grafo`, 15 de DFS y conectividad, 6 de BFS, 13 de Dijkstra y 1 de
  integración); **831 en total, todas en verde**.
- Con los datos reales, el `Grafo` reproduce las cifras de E2.1 (`G_F` 140 / 687 y `G_S` 1.448 / 3.660
  en la mañana; 140 / 686 y 1.400 / 3.528 en la tarde) y los dos son fuertemente conexos en los dos
  escenarios. Dijkstra en `G_S` desde una estación: ≈ 12 ms.
- Punto 4 hecho: los tres `docs/grafos_*.md` quedaron unidos en `explicacion_estructuras.md` §5 (por
  pedido de Nicolás, en lugar de Santiago).

**Siguiente:** etapa 3, bloque A (`simulador/red.py`), cuando Nicolás dé la orden.

### Etapa 2 — Uso y aplicación (diseño, equipo + IA redacta)

Cerrar por escrito, en `explicacion_estructuras.md` §6 y `contexto.md` §5, las decisiones D1–D8:
qué vértices y aristas tiene cada grafo, qué pregunta responde cada algoritmo, cómo cambian el
AVL, el montículo y el árbol de segmentos, y los supuestos nuevos (D2, D3, peso del transbordo).
Se hace en **una sola sesión corta** con base en este plan.

**Entregable:** decisiones firmadas. **Parada.**

**Estado (9-dic): firmada por Nicolás**, antes de cerrar la etapa 1 (las decisiones están abajo, E2.1–E2.5).

#### Etapa 2: uso de cada estructura nueva (**firmada el 9-dic**)

> Lo redactó la IA a pedido de Nicolás, antes de cerrar la etapa 1. No cambia código ni las guías de
> `docs/guias_TDA_Fase final/`. **Pasada el 9-dic** a `contexto.md` §5.1 y a `explicacion_estructuras.md` §6.
> Cifras medidas el 9-dic con `datos/red_troncal.json` y un prototipo de verificación con los TDA reales
> (fuera del repositorio). Los tiempos son orientativos: dependen de la máquina y del código final del equipo.

**E2.1 Tres grafos con el mismo TDA.** Se arman en `cargar_red` (bloque A de la etapa 3), una vez por
escenario y solo con los servicios activos de esa franja (88 en la mañana y 84 en la tarde).

| Grafo | Vértice | Arista u → v (peso) | Tamaño mañana / tarde | Lo usan |
|---|---|---|---|---|
| **Físico** `G_F` | Estación; su id es el `id` del JSON | Algún servicio va de u a v sin parar (segundos del tramo; el menor si hay varios) | V = 140; E = 687 / 686 | DFS (validar), BFS con límite (alcance), Dijkstra con varias fuentes (despacho), dibujo del mapa |
| **De servicios** `G_S` | Primero las 140 estaciones (mismo id) y luego un vértice por (estación, servicio) | **Viaje** (s, k) → (s, k+1): segundos del tramo en la franja. **Abordar** estación → (estación, s): medio intervalo del servicio (`intervalo_s / 2`), en todas las paradas menos la última. **Bajar** (estación, s) → estación: 0, en todas menos la primera | V = 1.448 / 1.400; E = 3.660 / 3.528 (un tercio de cada tipo) | DFS (validar) y Dijkstra (itinerario de menor tiempo) |
| **De transbordos** `G_T` | Estación | Algún servicio pasa por u y **después** por v, aunque pare en medio (una arista por pareja; peso 1, BFS no lo mira) | V = 140; E = 6.449 / 6.442 (eran 9.824 / 9.552 parejas con repetidas) | BFS (itinerario con menos buses) |

Los datos de cada vértice viven en el Simulador, no en el TDA (`guia_grafos.md` §4.1): `info_vertice`
(un `ArregloDinamico`: posición = id del vértice → `(estación, servicio)`, con servicio `-1` en los de
estación) y, por servicio, un `ArregloDinamico` con el vértice de cada una de sus paradas.

**D5 confirmada con las cifras nuevas:** con matriz, `G_S` tendría 1.448² ≈ 2,1 millones de celdas para
3.660 aristas (0,17 % llenas). `G_T` es el más denso (6.449 de 19.600 celdas, 33 %): con 140 vértices una
matriz no sería un desastre, pero se usa la misma lista de adyacencia para tener un solo TDA, y BFS sigue
en O(V + E). Conviene decirlo así en la sustentación.

**E2.2 Qué hace cada algoritmo en el simulador.**

1. **DFS y `es_fuertemente_conexo` (Pila): validar la red al cargar.**
   - *Pregunta:* ¿con estos datos se puede ir de cualquier estación a cualquier otra? Si no, un pasajero
     podría nacer con un destino sin camino y esperar para siempre.
   - *Dónde:* `validar_red`, una vez por reinicio, sobre `G_F` **y** `G_S`. Hoy los dos dan `True` en los
     dos escenarios (comprobado).
   - *Con el resultado:* si da `False`, `ValueError` con las estaciones que faltan: las que no aparecen en
     el `orden` de `dfs` del grafo o del invertido (O(V)). Es la misma prueba de datos de la etapa 0, ahora
     hecha por el Simulador con su propio TDA.
   - *Por qué DFS con Pila:* O(V + E) y sin recursión (`G_S` tiene 1.448 vértices y Python corta cerca de
     1.000 niveles). BFS también diría quién es alcanzable; se usa DFS para que cada algoritmo tenga su
     trabajo (premisa 4).
   - *Opcional:* "cerrar estación" reconstruye `G_F` sin ella y DFS dice quién queda aislado.
2. **BFS (Cola): contar buses y paradas.**
   - *a) Menos buses:* BFS en `G_T` desde la estación de origen. `distancia[destino]` = buses que hay que
     tomar; transbordos = buses − 1. En la red actual **el máximo es 3 buses (2 transbordos)** entre
     cualquier par de estaciones, en los dos escenarios. `reconstruir_camino` da las estaciones donde se
     cambia de bus, y el Simulador busca después el servicio de cada tramo (uno que pase por u antes que
     por v), como máximo en 3 tramos. Solo bajo pedido: `GET /api/camino?criterio=transbordos` y el
     planificador web (≈ 2–4 ms; no se guarda).
   - *b) Alcance:* BFS en `G_F` con `limite = k`: estaciones a k tramos o menos
     (`GET /api/alcance?origen&paradas=k`, para pintar en el mapa "hasta dónde llego con k paradas").
     Cuenta tramos, no minutos.
   - *Por qué BFS con Cola:* la Cola explora por ondas y da el mínimo de aristas en O(V + E). Dijkstra con
     todos los pesos en 1 daría lo mismo, pero en O(E log V).
   - *Limitación:* entre varias opciones con los mismos buses, BFS se queda con la primera que encuentra,
     no con la más rápida.
3. **Dijkstra (Montículo de mínimos): menor tiempo.**
   - *a) Itinerario de cada pasajero (una fuente):* Dijkstra en `G_S` desde la estación de origen. Su árbol
     (`pred`) se guarda por origen (D4) en un `ArregloDinamico` con posición = estación, `None` hasta
     calcularlo, que se vacía al reiniciar (cada franja tiene sus pesos). Con el árbol, `reconstruir_camino`
     hasta la estación destino; los vértices seguidos del mismo servicio se agrupan en una `Cola` de tramos
     `(servicio, estación donde bajar)`. En el nivel detalle va dentro del `Pasajero`; en el nivel red sirve
     para sumar el flujo de cada tramo. `GET /api/camino?criterio=tiempo` usa el mismo árbol.
   - *Costo medido:* ≈ 17–19 ms por origen; los 140 orígenes, ≈ 2,4–2,7 s **en toda la simulación**. Sin D4,
     en la mañana nacen unos **604 pasajeros por tick** (217.318 por hora / 360 ticks): 604 × 19 ms ≈ 11 s
     por tick. Es el argumento de D4 con cifras.
   - *b) Despacho (varias fuentes):* Dijkstra en `G_F` con los **9 portales** como fuentes: `dist[v]` =
     tiempo del expreso desde el portal más cercano; seguir `pred` hasta `-1` dice desde qué portal sale y
     por dónde va. Como la red no cambia (R6), se calcula una sola vez al cargar (≈ 1,5 ms). Reemplaza a
     `_portal_mas_cercano`, que recorría el anillo. El sentido es el correcto: portal → estación.
   - *Por qué el montículo:* Dijkstra saca una y otra vez el vértice de menor tiempo provisional. Con un
     arreglo sin orden cada búsqueda es O(V): en `G_S` serían unos 2,1 millones de pasos (1.448²), frente a
     unos 54 mil con el montículo ((V + E) log V). El borrado perezoso es la misma idea que las alertas.
   - *Limitación:* la espera al abordar es un promedio (medio intervalo, supuesto nuevo que se declara).
4. **`reconstruir_camino` (Pila):** después de cada BFS o Dijkstra: itinerario del pasajero, planificador
   (los dos criterios) y recorrido del expreso (para animarlo en el mapa). O(largo del camino).
5. **El TDA `Grafo`:** además de lo anterior, `GET /api/red` dibuja los tramos de `G_F` con `vecinos`, y
   `existe_arista` evita parejas repetidas al armar `G_T`.

**E2.3 Las premisas de `explicacion_estructuras.md` §2, aplicadas al grafo.**

- **Dinamismo, con honestidad:** la red **no cambia** durante la simulación (R6). Lo que cambia son las
  preguntas: cientos de pasajeros por tick piden itinerario y el operador elige origen y destino en el
  momento. Por eso se guarda lo que no cambia (árboles por origen y despacho) y se calcula lo que sí.
- **Relevancia:** los itinerarios deciden cuánta gente sube a cada servicio, y de ahí sale la congestión
  que ve el operador; el despacho con varias fuentes responde "¿de dónde mando el bus?".
- **Premisa propia del grafo:** una estación tiene **varios** siguientes y la pregunta es por caminos; una
  cola circular solo tiene uno.
- **Un trabajo por algoritmo:** DFS valida, BFS cuenta buses y paradas, Dijkstra minimiza tiempo.

**E2.4 Cómo cambian las estructuras de la Fase 2 (D6–D8, propuesta).**

| Estructura | Uso en la red |
|---|---|
| `ColaCircular` | Un anillo por pareja de servicios (44 en la mañana, 42 en la tarde): el bus alterna servicio y pareja (S18), como el FB28 |
| `ColaPrioridad` | Una fila por (estación, servicio): son justo los vértices de servicio de `G_S` donde se aborda (1.220 en la mañana). Solo en el nivel detalle. Se descarta una fila por andén que deje pasar a quien no va en ese bus: rompería el orden FIFO |
| `Cola` | Tramos del itinerario del pasajero y BFS |
| `Pila` | Deshacer (como antes), DFS y reconstruir camino |
| `Monticulo("minimos")` | Dijkstra |
| `Monticulo("maximos")` | Alertas de toda la red; la tupla identifica la fila `(estación, servicio)` |
| `ArbolAVL` (esperas) | Clave `(espera, id)` global; el pasajero guarda su servicio (D8) |
| `ArbolAVL` (nombres, D6) | ⚠ Choca con la premisa 1: son 140 nombres que no cambian. Propuesta: se mantiene, pero **declarado**: se reutiliza el AVL por la búsqueda por prefijo con `rango`, y un arreglo ordenado con búsqueda binaria rendiría igual |
| `ArbolSegmentos` | Uno por servicio activo en el nivel detalle (D8) |

**E2.5 Decisiones firmadas (9-dic).**

1. Los tres grafos y sus pesos, con "abordar = medio intervalo" como supuesto nuevo.
2. Validar `G_F` y `G_S` (no solo el físico).
3. D4 perezoso (el árbol de un origen se calcula con su primer pasajero) en vez de precalcular los 140 al
   reiniciar (unos 2,7 s de espera en `POST /api/reiniciar`). **Firmado: perezoso.**
4. BFS sin desempate por tiempo; el tiempo de esa opción se muestra aparte. **Firmado.**
5. D6 con la nota de honestidad de E2.4.
6. Una fila por (estación, servicio).
7. §2.1: el transbordo a un servicio no activo pasa al nivel red, y al activar una troncal sus filas se
   precalientan con la espera del nivel red.
8. El Simulador cambia `INFINITO` por `None` antes de entregarle algo a la API (la `JSONResponse` de
   Starlette no acepta `inf`: daría error 500).

### Etapa 3 — Capa 1: implementar el uso en `simulador/` (equipo con Nicolás)

Por bloques pequeños, como en la Fase 2:

- **A. Carga de la red** — `simulador/red.py` (`cargar_red`, `validar_red`), análogo a `ruta.py`.
  Construye los dos grafos y el AVL de nombres. Valida con DFS que la red esté conectada.
- **B. Servicio como recorrido** — cada servicio = su `ColaCircular` de andenes (lo que hoy es la
  ruta del bus); `Bus.numero_ruta` ya existe. `Parada` pasa a ser (estación, sentido) con una cola
  por servicio, o una cola por andén que solo sube a quien va en ese servicio (decidir en etapa 2).
- **C. Hito de 3 servicios** — FB28 + dos que lo crucen (por ejemplo uno de la Calle 26 y uno de la
  Caracas). Aquí se prueban los transbordos a mano antes de escalar.
- **D. Pasajero con itinerario** — al nacer: origen, destino (D2) y el itinerario de Dijkstra como
  `Cola` de tramos (servicio, estación donde bajar). Al bajar en un transbordo, entra a la cola del
  siguiente servicio. Memoización por origen (D4).
- **E. Despacho y alertas en red** — `_portal_mas_cercano` → Dijkstra con varias fuentes (todos los
  portales). Montículo de alertas sin cambios de regla; árbol de segmentos por servicio.
- **F. Red completa** — todos los servicios en el nivel red y activación por troncal en el nivel detalle (§2.1); medir tiempo por tick.

Pruebas en cada bloque (IA): regresión del FB28, transbordo forzado en una red de juguete,
conservación de pasajeros (nadie se pierde ni se duplica), semilla 42 reproducible.

**Entregable:** simulador de la red, pruebas en verde. **Parada.**

#### Plan exprés de la etapa 3 (9-dic, para cerrarla antes de las 4:30 p. m.)

Pedido de Nicolás: hacerla entre él y la IA, automatizando lo que no hace falta para entender cómo
funciona y dejando para él lo esencial, con bocetos de código para llenar. **Alcance de hoy:** la red
como **grafos y consultas** (el nivel red de §2.1): validar, itinerario de menor tiempo, menos buses,
alcance, despacho y búsqueda por nombre. El nivel detalle sigue siendo el FB28 de la Fase 2, sin cambios (D7).

| Sub | Qué | Quién | Archivo | Listo cuando | Hora |
|---|---|---|---|---|---|
| 3.1 | Carga del JSON y los 3 grafos (`G_F`, `G_S`, `G_T`), `info_vertice`, AVL de nombres, `buscar`, `alcance` y `menos_buses` (BFS) | IA | `simulador/red.py`, `tests/test_red.py` | 13 pruebas en verde con las cifras de E2.1 | **hecha** |
| 3.2 | `validar()`: DFS y fuertemente conexo sobre `G_F` y `G_S`; `ValueError` con los nombres que fallan | **Nicolás** (boceto) | `simulador/red.py` | `pytest tests/test_red.py -k 32` en verde | **hecha** (revisada) |
| 3.3 | `itinerario(origen, destino)`: Dijkstra perezoso por origen (D4) + `reconstruir_camino` + agrupar en una `Cola` de tramos `(servicio, estación donde bajar)` | **Nicolás** (boceto) | `simulador/red.py` | `-k 33` en verde | **hecha** (revisada) |
| 3.4 | `despacho(estacion)`: Dijkstra con los 9 portales como fuentes, calculado una vez; seguir `pred` hasta `-1` | **Nicolás** (boceto) | `simulador/red.py` | `-k 34` en verde | **hecha** (revisada) |
| 3.5 | Conectar con el `Simulador`: la red del escenario se arma la primera vez que se pide; métodos públicos `camino(origen, destino, criterio)`, `alcance` y `buscar_estaciones` con nombres, minutos e `INFINITO` → `None` (E2.5, punto 8), listos para la etapa 4 | IA, en paralelo con 3.2–3.4 (con el visto bueno de Nicolás, porque toca `simulador.py`) | `simulador/simulador.py`, `tests/test_simulador_red.py` | pruebas nuevas en verde y las de la Fase 2 sin cambios | **hecha** (10 pruebas) |
| 3.6 | Cierre: `pytest` completo, este plan, `registro_uso_ia.md`, `contexto.md` y `explicacion_estructuras.md` §6; commit (lo hace Nicolás) | IA + Nicolás | `docs/` | todo en verde | **hecha** (falta el commit de Nicolás) |

**Cómo se trabaja cada paso de Nicolás:** el método ya existe en `red.py` con el docstring, los pasos en
comentarios y un `raise NotImplementedError` al final. Se escriben los pasos, se borra el `raise` y se
corre su grupo de pruebas (`-k 32`, `-k 33`, `-k 34`). La IA revisa cada paso antes del siguiente.

**Queda fuera de hoy** (bloques B, C, D y F, para después): buses y pasajeros individuales en toda la red,
filas por (estación, servicio), árbol de segmentos por servicio, flujos agregados del nivel red (D2) y
reemplazar `_portal_mas_cercano` dentro del FB28. El `despacho` de la red ya está listo para eso.

**Estado (9-dic): etapa 3 cerrada con el alcance exprés.** `simulador/red.py` (clase `Red` y `crear_red`)
y, en `simulador/simulador.py`, la sección "Red troncal (Fase 3)" con `camino`, `alcance` y
`buscar_estaciones`. Pruebas: 25 en `tests/test_red.py` y 10 en `tests/test_simulador_red.py`;
**866 en total, todas en verde**, con las de la Fase 2 sin cambios. Comprobado con los datos reales: los
tres grafos tienen el tamaño de E2.1, la red es válida en los dos escenarios, entre cualquier par de
estaciones bastan 3 buses y el itinerario de menor tiempo nunca es más lento que el de menos buses.
**Siguiente:** etapa 4 (endpoints `/api/camino`, `/api/alcance`, `/api/estaciones`, que solo llaman a
esos métodos), con la orden de Nicolás.

### Etapa 4 — Capa 2: API (Nicolás + IA)

Endpoints nuevos, cada uno una llamada a un método del Simulador:

| Método | Endpoint | Llama a |
|---|---|---|
| GET | `/api/red` | estaciones, servicios y tramos (una vez, para dibujar) |
| GET | `/api/servicios` | lista de servicios con su color y estado |
| GET | `/api/estaciones?buscar=texto` | búsqueda por prefijo en el AVL de nombres |
| GET | `/api/camino?origen&destino&criterio=tiempo\|transbordos` | Dijkstra o BFS |
| GET | `/api/alcance?origen&paradas=k` | BFS limitado |
| GET | `/api/sector?servicio&desde&hasta` | árbol de segmentos del servicio |
| POST | `/api/reiniciar` | ahora acepta `servicios` activos y `escala_demanda` |
| POST | `/api/cerrar_estacion` (opcional) | quita la estación del grafo y recalcula (DFS muestra quién queda aislado) |

Los 13 actuales se conservan. Pruebas con `TestClient` (IA).

**Entregable:** API documentada en el docstring y en `/docs`. **Parada.**

#### Plan exprés de la etapa 4 (9-dic, 16:00)

Con el alcance de la etapa 3, la API solo expone lo que el `Simulador` ya responde. Mismo molde de los 13
endpoints: candado, una llamada a un método del `Simulador` y `ValueError` → 400. La hace la IA
(es traducción, sin lógica de negocio) y Nicolás revisa.

| Fase | Qué | Archivos | Estado |
|---|---|---|---|
| 4.1 | `GET /api/estaciones?buscar&limite`, `GET /api/camino?origen&destino&criterio`, `GET /api/alcance?origen&paradas`, con pruebas `TestClient` (igual al `Simulador`, 400 y 422, sin `inf`, no cambian la simulación) | `api/main.py`, `tests/test_api_red.py` | **hecha** |
| 4.2 | `GET /api/red` → `Simulador.red()`: estaciones (coordenadas, zona y su color), servicios activos (código, color, paradas) y tramos de `G_F` con `vecinos`; incluye lo que iba a ser `/api/servicios` | `simulador/red.py` (parte IA), `simulador/simulador.py`, `api/main.py` | **hecha** |
| 4.3 | Docstring de la API y `/docs`, `contexto.md`, `registro_uso_ia.md`, este plan y `pytest` completo; commit de Nicolás | `docs/` | **hecha** (falta el commit) |

**Estado (9-dic): etapa 4 cerrada con el alcance exprés.** 17 endpoints (los 13 de la Fase 2 y 4 de la red),
documentados en el docstring de `api/main.py` y en `/docs`. 19 pruebas nuevas en `tests/test_api_red.py`;
**885 en total, todas en verde**.
**Siguiente:** etapa 5 (web: mapa de la red con `/api/red` y el planificador con `/api/camino`), con la
orden de Nicolás.

**Fuera de la etapa 4 exprés** (dependen de los bloques B–F de la etapa 3): `/api/sector?servicio`,
`POST /api/reiniciar` con `servicios` y `escala_demanda`, y `POST /api/cerrar_estacion` (opcional).

### Etapa 5 — Capa 3: interfaz web (mayormente IA)

1. Mapa con las 144 estaciones y los servicios coloreados por troncal; filtro de servicios.
2. Buses en una capa **canvas** de Leaflet (`preferCanvas`) para que cientos de buses no traben la página.
3. **Planificador de viaje**: el usuario elige origen y destino, la web pide `/api/camino` y
   pinta el itinerario (tramos por servicio, transbordos, tiempo total); comparar "menor tiempo"
   (Dijkstra) vs "menos transbordos" (BFS) lado a lado.
4. **Modo didáctico**: animación paso a paso de Dijkstra (vértices visitados en orden) para la
   sustentación; la API devuelve el orden de visita, el JS solo lo anima.
5. Paneles de la Fase 2 adaptados a la red (alertas, esperas, sector por servicio).
6. Pruebas de humo con Playwright.

**Entregable:** interfaz completa. **Parada.**

#### Plan de la etapa 5 (aprobado por Nicolás el 9-dic)

Tres subetapas. En cada una Nicolás corre `fastapi dev`, revisa y pide ajustes dentro de la misma
subetapa. Reglas: HTML + CSS + JS plano (módulos ES), el JS solo dibuja y manda órdenes, **no se tocan
`api/` ni `simulador/`**, sin logos oficiales. La IA diseña con la skill `frontend-design` y revisa con
capturas de Playwright antes de entregar.

**Dirección visual "Rutero"** (de los ruteros de TransMilenio: tablero blanco y cada servicio como su
código en una ficha del color de su zona):

| Token | Hex | Uso |
|---|---|---|
| Tinta | `#1F2933` | Texto e insignias de andén saturado |
| Gris señal | `#5E6A75` | Texto secundario |
| Concreto | `#E6E9EC` | Fondo y mapa base en grises |
| Blanco rutero | `#FFFFFF` | Paneles y barra superior |
| Rojo TransMilenio | `#DD0615` | Solo "actúa ya": botón Atender, alerta más urgente, franja de 4 px bajo la barra |
| Ámbar | `#E89F0C` | Andén llenándose (relleno con texto en tinta) |

- Letras (descargadas de Google Fonts, licencia OFL, en `web/fuentes/`): **Barlow Semi Condensed** para el
  reloj, las cifras, los nombres de estación y los códigos de servicio; **Atkinson Hyperlegible Next**
  para el texto (15 px).
- **Colores de servicio de la red (R12) también en el detalle:** B28 verde `#80BA27` con texto negro y F28
  rojo `#DD0615` con texto blanco (antes rojo y azul).
- Un solo mapa con los dos niveles (§2.1): la red siempre visible y tenue, y encima el FB28 en detalle y
  el viaje planeado. Alertas arriba en el panel derecho; a la izquierda, pestañas Recorrido, Viaje y Alcance.
- Tableros planos con líneas finas (no tarjetas con sombra), sin rótulos en mayúsculas, un solo
  movimiento que llama la atención (pulso en el andén más crítico) y foco de teclado visible.

| Sub | Qué | Archivos |
|---|---|---|
| 5.1 | Nueva piel y estructura en lo que ya existe (paleta, letras, barra con franja, alertas arriba, pestañas, ficha); la operación del FB28 funciona igual | `web/`, `tests/test_web.py` |
| 5.2 | La red en el mapa (`/api/red`): 140 estaciones con su zona, troncales en el color de su zona, buscador (`/api/estaciones`), servicios de cada estación y pestaña Alcance (`/api/alcance`); se recarga al cambiar de escenario | `web/js/red.js`, `web/js/alcance.js`, `api.js` |
| 5.3 | Planificador (`/api/camino`): "Más rápido" (Dijkstra) frente a "Menos buses" (BFS), tira de rutero y el viaje en el mapa; modo presentación, pantallas pequeñas, accesibilidad y pruebas de humo | `web/js/planificador.js`, `tests/test_web.py` |

Fuera de la etapa 5 (no hay endpoints para eso): modo didáctico de Dijkstra paso a paso, buses de toda la
red en canvas y paneles por servicio.

**Estado (9-dic):**
- **5.1 hecha.** Nueva piel en toda la operación del FB28, alertas arriba con pulso en el mapa,
  pestañas y letras locales.
- **5.2 entregada para revisión de Nicolás.**
  - La red completa queda debajo del FB28, en un canvas, cada troncal en el color de su zona.
  - Buscador sobre el mapa (`buscador.js`, `/api/estaciones`).
  - Ficha de estación de la red (`ficha_red.js`): servicios como fichas de rutero; al tocar una se
    resalta el recorrido del servicio.
  - Pestaña Alcance (`alcance.js`, `/api/alcance`): lista por número de paradas y números sobre el mapa.
  - La red se recarga al cambiar de escenario.
- **Ajustes de la 5.2 tras la revisión de Nicolás (9-dic):**
  - Solo se dibuja la vía física, sin los saltos de los expresos, que formaban abanicos. Un tramo A–C
    sobra si algún servicio para en A, luego en otras y después en C, o si ya hay un camino dibujado a
    lo sumo 20 % más largo (detalle en `interno_como_se_hizo_la_web.md` §7.1).
  - Los tramos van segmentados por troncal, como `docs/Mapa_TM_Fase_3.png`. Un tramo entre dos zonas
    lleva media línea de cada color.
  - El FB28 ya no se pinta en verde y rojo de punta a punta. Va sobre la vía de la red, y sus buses
    siguen la troncal: entre dos paradas se busca el camino más corto en metros por los tramos
    dibujados (Dijkstra simple en `red.js`, solo para el dibujo). La franja del Recorrido también va
    por colores de troncal.
  - Selector de troncales (`troncales.js`). Al elegir una, las demás se vuelven casi transparentes,
    y la nota dice si por ella corre la simulación en vivo. Ver una simulación en cualquier troncal
    necesita buses en toda la red, que sigue en el alcance exprés pendiente.
  - `api/main.py` sirve `web/` con `Cache-Control: no-cache` (clase `ArchivosWeb`), con permiso de
    Nicolás: el navegador ya no mezcla archivos .js viejos con nuevos.
- `test_web.py` pasa a 12 pruebas y `test_api.py` suma la de la caché.
- **5.3 entregada para revisión de Nicolás.**
  - Pestaña Viaje (`planificador.js`, `/api/camino`): "Más rápido" (Dijkstra) y "Menos buses" (BFS)
    lado a lado, la tira de rutero del elegido y el viaje dibujado por la vía en el color de cada
    servicio. Trae un viaje de ejemplo (Portal Usme a Portal Suba) y un botón para invertir.
  - Desde la ficha de una estación: "Viajar desde aquí" y "Hasta dónde llego".
  - Los nombres fijos del FB28 se esconden mientras se resalta un viaje, un servicio o un alcance.
  - Modo presentación: el mapa conserva su centro al crecer. En celular, el selector de troncales
    ocupa una fila y la columna crece con su contenido.
  - Accesibilidad: un resumen corto se anuncia al lector de pantalla, y el teclado no pierde el foco
    al cambiar de opción. Las etiquetas de Leaflet reciben texto con `textContent` (`texto.js`).
  - `test_web.py` pasa a 14 pruebas. El documento interno de la web suma la §7 (Fase 3).
  - Sigue la etapa 6 (cierre) cuando Nicolás apruebe o pida ajustes.

#### Análisis 5.4 (propuesta, sin implementar): elegir qué ruta se simula (pedido de Nicolás, 9-dic)

Hoy solo se simula el FB28 porque la API carga `datos/ruta_fb28.json` al arrancar. El `Simulador` no
depende del FB28: recibe la ruta como un diccionario (2N andenes, la primera mitad "B" y la segunda
"F", tramos, tasas y flota por franja). Las dos letras son solo los nombres internos de los dos
sentidos (ida y regreso). Lo que falta es armar ese diccionario para otras rutas.

Lo que se comprobó (prototipo fuera del repositorio, sin cambiar código):
- `red_troncal.json` trae todo lo necesario por pareja de servicios (ida y regreso): paradas,
  segundos de cada tramo, flota por servicio y demanda por estación. Armado así, el FB28 da los
  **mismos tramos y la misma flota** que el archivo real (46 buses, 34 B y 12 F, en la mañana).
- La demanda de cada andén se saca con la fórmula del FB28: pasajeros/h de la estación × las
  salidas del servicio / las salidas de todos los servicios que paran ahí. La red da 25 % más en la
  mañana y 51 % más en la tarde que el archivo real (modela menos servicios, así que cada uno se
  lleva más). Se corrige con un factor medido en el FB28: 0,80 (mañana) y 0,66 (tarde).
  Tras una hora simulada quedan 564 personas esperando (478 con el archivo real) en la mañana, y
  115 (142) en la tarde.
- De 44 parejas, **38 corren en el `Simulador` actual en las dos franjas sin cambiarle nada**
  (0,1–0,4 s por hora simulada). Otras 4 solo operan en la mañana: B12/G12 corta, B46/S46,
  F23/J23 corta y K43/S43. En 2 no se puede: el servicio 1 y la B12/G12 larga paran en estaciones
  distintas a la ida y al regreso, y el simulador supone dos sentidos con las mismas estaciones.
- Un solo detalle se ve mal: el bus arma su código con la letra del sentido y el número
  (`Bus.servicio()`), así que en la C17/H17 dice "B17" y "F17".

Decisiones que Nicolás debe tomar:
1. **Dónde se arman las rutas.** Propuesta: un script de datos, `datos/investigacion/
   generar_rutas_json.py`, que escribe `datos/rutas/<id>.json` con el mismo formato y la misma
   validación (`cargar_ruta`). El FB28 sigue con su archivo real, de datos más finos. La otra opción
   es armarlas en memoria en `simulador/ruta.py`, pero eso mete lógica de datos en la capa 1.
2. **Demanda calibrada** con el factor del FB28 (propuesta), o sin calibrar.
3. **Qué rutas se ofrecen:** las 38 de las dos franjas (propuesta), o también las 4 solo de mañana,
   con "Tarde" desactivado para ellas.
4. **`simulador/` (le toca a Nicolás, con boceto y pruebas):** cada andén guarda el código de su
   servicio (`Parada.servicio`, que el JSON ya trae). `Bus.servicio()` lo usa, y `ruta()` y
   `estado()` lo devuelven. Son unas 6 líneas, y con el FB28 todo sigue igual.
5. **`api/` (con su permiso):** `GET /api/rutas` (la lista para el selector) y un campo `ruta` en
   `POST /api/reiniciar` (por defecto `B28-F28`). Ruta desconocida: 400.
6. **`web/`:**
   - Un selector de ruta en la barra de arriba, con un atajo "Simular esta ruta" en la nota de la
     troncal y en la ficha de un servicio.
   - Los ~20 textos fijos del FB28 se vuelven datos: título, leyenda, panorama por sector, ficha y
     recorrido.
   - Los buses toman el color de su servicio.
   - Pruebas de humo: elegir la C17/H17 y ver buses "C17" y "H17".

Límite que se mantiene: se simula **una ruta a la vez**. Ver buses de varias rutas al mismo tiempo es
el alcance pendiente de "buses en toda la red" (filas por estación y servicio), mucho más grande.

### Etapa 6 — Cierre

`contexto.md`, `manual_usuario.md`, `explicacion_estructuras.md`, `registro_uso_ia.md`, fuentes IEEE
y capturas. (El video se produce en `../video-remotion/` con su propio guion.)

## 5. Cómo se agiliza

- **Dos carriles en paralelo:** la IA hace la etapa 0 (datos) mientras el equipo escribe el grafo
  (etapa 1). Cuando ambos terminan, la etapa 2 es una sola sesión de decisiones.
- **Pruebas primero:** la IA entrega las pruebas de cada pieza antes de que el equipo la escriba;
  "terminado" = pruebas en verde.
- **Hito de 3 servicios** antes de la red completa: los errores de transbordo se ven en pequeño.
- **Reutilizar lo ya hecho:** montículo de mínimos (Dijkstra), Cola (BFS), Pila (DFS y camino),
  AVL (nombres), ColaCircular (recorrido de cada servicio). Solo una estructura nueva: el grafo.
- **Web por versiones:** primero mapa + planificador (lo más vistoso para sustentar), después paneles.

## 6. Riesgos

| Riesgo | Plan B |
|---|---|
| Python lento con toda la red | `escala_demanda`, servicios activos, memoización de Dijkstra |
| Estaciones del GTFS que no casan con el GeoJSON | Tabla de equivalencias en el script, revisada por el equipo |
| Supuesto OD discutible en la sustentación | Declararlo y mostrar que el modelo funciona igual con cualquier matriz |
| Tiempo | Kruskal, cierre de estaciones y modo didáctico son opcionales; el núcleo es grafo + BFS + DFS + Dijkstra + transbordos |

## Anexo A. Servicios troncales del GTFS (agencia 1, feed del 13-oct-2026)

Leído de `GTFS_20261013.zip` el 8-dic-2026 (solo lectura). Son **121 registros de ruta** del GTFS
que corresponden a **103 códigos de servicio**: los servicios 1–8 tienen un registro por sentido y
algunos (B12, F23, G12, H75, J23, K54, L18, S43, S46) traen una variante corta aparte. "Recorrido
principal" es el patrón de paradas con más viajes; "Viajes" cuenta todos los calendarios del feed.
Por convención de TransMilenio la letra indica la zona de destino. **Los 110–117 (8 registros, 25 viajes
cada uno) se excluyen por decisión del equipo (8-dic)**: no aparecen en la tabla. Quedan 113 registros y 95 códigos.
Después, con R4, se quitaron los 23 registros sin pareja de vuelta en ningún escenario: el simulador usa
**90 registros (76 códigos)**. La tabla queda completa como referencia; la lista de los quitados está en
`datos/investigacion/red/diagnostico_red.md`.

| Código | Nombre en el GTFS | Recorrido principal | Paradas | Viajes |
|---|---|---|---|---|
| 1 | Universidades | Portal El Dorado – C.C Nuestro Bogotá → Universidades CityU | 14 | 724 |
| 1 | Portal Eldorado | Universidades CityU → Portal El Dorado – C.C Nuestro Bogotá | 14 | 711 |
| 2 | Museo Nacional | Portal 20  de Julio → Museo Nacional | 11 | 555 |
| 2 | Portal 20 de Julio | Museo Nacional → Portal 20  de Julio | 11 | 548 |
| 3 | Corferias | Portal Tunal → Corferias | 17 | 581 |
| 3 | Portal Tunal | Corferias → Portal Tunal | 17 | 604 |
| 4 | Héroes | Portal Sur - JFK Coop. Financiera → Héroes - Colmena Seguros | 24 | 613 |
| 4 | Portal Sur | Héroes - Colmena Seguros → Portal Sur - JFK Coop. Financiera | 24 | 604 |
| 5 | Av. Jiménez | Portal Américas → Avenida Jiménez | 18 | 663 |
| 5 | Portal Américas | Avenida Jiménez → Portal Américas | 19 | 673 |
| 6 | Calle 72 | Portal 80 → Calle 72 - Areandina | 14 | 601 |
| 6 | Portal 80 | Calle 72 - Areandina → Portal 80 | 14 | 614 |
| 7 | Polo FINCOMERCIO | Portal Suba → Polo - FINCOMERCIO | 16 | 579 |
| 7 | Portal suba | Polo - FINCOMERCIO → Portal Suba | 16 | 606 |
| 8 | Guatoque | Terminal → Guatoque - Veraguas | 27 | 567 |
| 8 | Terminal | Guatoque - Veraguas → Terminal | 27 | 599 |
| A52 | Flores Temporal | Portal Sur - JFK Coop. Financiera → Flores | 10 | 53 |
| A60 | Calle 72 | Portal Américas → Calle 72 - Areandina | 11 | 608 |
| A61 | Polo | Tibanica - Primavera → Polo - FINCOMERCIO | 14 | 167 |
| B10 | Portal Norte | Portal 80 → Portal Norte - Unicervantes | 15 | 433 |
| B11 | Terminal | Portal Sur - JFK Coop. Financiera → Terminal | 17 | 317 |
| B12 | P. Norte | General Santander → Portal Norte - Unicervantes | 14 | 24 |
| B12 | P. Norte | Portal Sur - JFK Coop. Financiera → Portal Norte - Unicervantes | 16 | 717 |
| B13 | Portal Norte | Portal Tunal → Portal Norte - Unicervantes | 16 | 370 |
| B16 | Terminal | Portal El Dorado – C.C Nuestro Bogotá → Terminal | 16 | 331 |
| B18 | Terminal | Portal 20  de Julio → Terminal | 16 | 494 |
| B23 | Alcalá | Portal El Dorado – C.C Nuestro Bogotá → Alcalá - Colegio S. Tomás Dominicos | 17 | 323 |
| B26 | Alcalá | Portal Américas → Alcalá - Colegio S. Tomás Dominicos | 12 | 128 |
| B27 | Portal Norte | Portal Tunal → Portal Norte - Unicervantes | 10 | 102 |
| B28 | Portal Norte | Portal Américas → Portal Norte - Unicervantes | 13 | 432 |
| B46 | P Norte | San Mateo → Portal Norte - Unicervantes | 9 | 252 |
| B50 | Calle 161 | Portal Suba → Calle 161 | 13 | 35 |
| B55 | Terminal | Portal 80 → Terminal | 16 | 52 |
| B72 | Toberín | Portal Usme T3A → Toberín | 15 | 651 |
| B74 | Portal Norte | Universidades CityU → Portal Norte - Unicervantes | 12 | 284 |
| B75 | Portal Norte | Portal Usme → Portal Norte - Unicervantes | 21 | 612 |
| C15 | Portal Suba | Portal Tunal → Portal Suba | 19 | 654 |
| C17 | Portal Suba | Portal Usme → Portal Suba | 22 | 401 |
| C19 | P.SUBA | Portal Américas → Portal Suba | 20 | 365 |
| C25 | Portal Suba | Portal 20  de Julio → Portal Suba | 20 | 551 |
| C30 | PORTAL SUBA | Portal Sur - JFK Coop. Financiera → Portal Suba | 15 | 194 |
| C50 | P. Suba | Calle 161 → Portal Suba | 13 | 35 |
| C73 | P.SUBA | Universidades CityU → Portal Suba | 10 | 53 |
| D10 | Portal 80 | Portal Norte - Unicervantes → Portal 80 | 15 | 406 |
| D20 | Portal 80 | Portal Usme → Portal 80 | 16 | 360 |
| D21 | PORTAL 80 | Portal Tunal → Portal 80 | 15 | 416 |
| D22 | Portal 80 | Portal Sur - JFK Coop. Financiera → Portal 80 | 16 | 504 |
| D24 | P. 80 | Universidades CityU → Portal 80 | 12 | 511 |
| D55 | Portal 80 | Terminal → Portal 80 | 16 | 58 |
| E32 | NQS Calle 75 | Portal Américas → NQS Calle 75 | 13 | 500 |
| E42 | 7 de Agosto | San Mateo → 7 de Agosto | 10 | 658 |
| E48 | CAD | San Mateo → CAD | 11 | 154 |
| F19 | P. Américas | Portal Suba → Portal Américas | 20 | 360 |
| F23 | Banderas | Las Aguas - Centro Colombo Americano → Banderas | 10 | 9 |
| F23 | P. Américas | Las Aguas - Centro Colombo Americano → Portal Américas | 12 | 660 |
| F26 | Portal Américas | Alcalá - Colegio S. Tomás Dominicos → Portal Américas | 12 | 106 |
| F28 | Portal Américas | Portal Norte - Unicervantes → Portal Américas | 13 | 381 |
| F32 | Portal Américas | NQS Calle 75 → Portal Américas | 13 | 555 |
| F51 | PORTAL AMÉRICAS | Museo Nacional → Portal Américas | 13 | 329 |
| F60 | Portal Américas | Calle 72 - Areandina → Portal Américas | 11 | 569 |
| G11 | Portal Sur | Terminal → Portal Sur - JFK Coop. Financiera | 17 | 310 |
| G12 | G. Santander | Portal Norte - Unicervantes → General Santander | 14 | 9 |
| G12 | P. Sur | Portal Norte - Unicervantes → Portal Sur - JFK Coop. Financiera | 16 | 742 |
| G22 | Portal Sur | Portal 80 → Portal Sur - JFK Coop. Financiera | 16 | 495 |
| G30 | PORTAL SUR | Portal Suba → Portal Sur - JFK Coop. Financiera | 15 | 219 |
| G45 | Portal Sur | San Mateo → Portal Sur - JFK Coop. Financiera | 6 | 56 |
| G47 | Portal Sur | Museo Nacional → Portal Sur - JFK Coop. Financiera | 12 | 514 |
| G52 | Portal Sur | Flores → Portal Sur - JFK Coop. Financiera | 10 | 49 |
| G53 | Portal Sur | Portal El Dorado – C.C Nuestro Bogotá → Portal Sur - JFK Coop. Financiera | 12 | 119 |
| H13 | P. TUNAL | Portal Norte - Unicervantes → Portal Tunal | 16 | 421 |
| H15 | Portal Tunal | Portal Suba → Portal Tunal | 19 | 668 |
| H17 | Portal Usme | Portal Suba → Portal Usme | 22 | 374 |
| H20 | Portal Usme | Portal 80 → Portal Usme | 16 | 424 |
| H21 | PORTAL TUNAL | Portal 80 → Portal Tunal | 15 | 407 |
| H27 | Portal Tunal | Portal Norte - Unicervantes → Portal Tunal | 10 | 105 |
| H54 | Portal Usme | Portal El Dorado – C.C Nuestro Bogotá → Portal Usme | 17 | 456 |
| H72 | P. Usme | Toberín → Portal Usme | 15 | 618 |
| H75 | P.USME | Portal Norte - Unicervantes → Portal Usme | 21 | 596 |
| H75 | P.USME | Avenida Jiménez → Portal Usme | 10 | 7 |
| H76 | Portal Usme | Universidades CityU → Portal Usme | 10 | 60 |
| H83 | Portal Usme | Museo Nacional → Portal Usme | 10 | 503 |
| J23 | Aguas | Portal Américas → Las Aguas - Centro Colombo Americano | 12 | 667 |
| J23 | Aguas | Banderas → Las Aguas - Centro Colombo Americano | 10 | 12 |
| J24 | Universidades | Portal 80 → Universidades CityU | 12 | 527 |
| J70 | Aguas | Portal Norte - Unicervantes → Las Aguas - Centro Colombo Americano | 12 | 56 |
| J73 | UNIVERSIDADES | Portal Suba → Universidades CityU | 10 | 35 |
| J74 | Universidades | Portal Norte - Unicervantes → Universidades CityU | 12 | 280 |
| J76 | Universidades | Portal Usme → Universidades CityU | 10 | 33 |
| K10 | P. ELDORADO | Portal 20  de Julio → Portal El Dorado – C.C Nuestro Bogotá | 15 | 387 |
| K16 | PElDorado | Terminal → Portal El Dorado – C.C Nuestro Bogotá | 16 | 326 |
| K23 | Portal Eldorado | Alcalá - Colegio S. Tomás Dominicos → Portal El Dorado – C.C Nuestro Bogotá | 17 | 287 |
| K43 | P. ElDorado | San Mateo → Portal El Dorado – C.C Nuestro Bogotá | 15 | 670 |
| K53 | P. ElDorado | Portal Sur - JFK Coop. Financiera → Portal El Dorado – C.C Nuestro Bogotá | 12 | 102 |
| K54 | Portal Eldorado | Avenida Jiménez → Portal El Dorado – C.C Nuestro Bogotá | 11 | 1 |
| K54 | Portal Eldorado | Portal Usme → Portal El Dorado – C.C Nuestro Bogotá | 17 | 468 |
| L10 | P. 20 DE JULIO | Portal El Dorado – C.C Nuestro Bogotá → Portal 20  de Julio | 15 | 362 |
| L18 | PORTAL 20 DE JULIO | Terminal → Portal 20  de Julio | 16 | 462 |
| L18 | PORTAL 20 DE JULIO | Avenida Jiménez → Portal 20  de Julio | 7 | 3 |
| L25 | Portal 20 de Julio | Portal Suba → Portal 20  de Julio | 20 | 523 |
| L41 | Bicentenario | San Mateo → Bicentenario | 8 | 333 |
| M47 | Museo Nacional | Portal Sur - JFK Coop. Financiera → Museo Nacional | 12 | 517 |
| M51 | Museo Nacional | Portal Américas → Museo Nacional | 13 | 332 |
| M83 | Museo Nacional | Portal Usme → Museo Nacional | 10 | 497 |
| S41 | San Mateo | Bicentenario → San Mateo | 8 | 321 |
| S42 | San Mateo | 7 de Agosto → San Mateo | 10 | 681 |
| S43 | San Mateo | Portal El Dorado – C.C Nuestro Bogotá → San Mateo | 15 | 498 |
| S43 | San Mateo | Portal El Dorado – C.C Nuestro Bogotá → San Mateo | 15 | 205 |
| S43 | San Mateo | Ricaurte → San Mateo | 7 | 2 |
| S45 | San Mateo | Portal Sur - JFK Coop. Financiera → San Mateo | 6 | 65 |
| S46 | San Mateo | Portal Norte - Unicervantes → San Mateo | 9 | 151 |
| S46 | San Mateo | Portal Norte - Unicervantes → San Mateo | 9 | 72 |
| S48 | San Mateo | CAD → San Mateo | 11 | 185 |
| Z61 | Tibanica | Polo - FINCOMERCIO → Tibanica - Primavera | 14 | 155 |
