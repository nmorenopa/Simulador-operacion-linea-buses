# Contexto técnico para el video de la Fase 2

> Base para escribir el guion del video (máximo 5 minutos) y preparar la sustentación. Explica,
> con el código real, qué se construyó y cómo trabajan las estructuras de datos dentro del
> simulador. Las demos de la interfaz se graban aparte; este documento dice **qué decir** mientras
> se ven.
>
> Estado al 28-nov-2026: etapas 1, 2 y 3 cerradas (capa 1 completa, 700 pruebas aprobadas).
> Faltan la etapa 4 (API) y la 5 (interfaz web). Todas las cifras salen de corridas reales con la
> semilla 42 y se pueden repetir.

---

## 1. El simulador en cinco frases

1. Simula **una ruta real de TransMilenio**, el servicio **B28/F28** entre Portal Américas y Portal
   Norte, con sus 13 estaciones, coordenadas, tiempos de recorrido y demanda oficiales.
2. El reloj avanza en **ticks de 10 segundos**. Cada bus está **en estación** (baja y sube gente) o
   **en tránsito** entre dos andenes, y tarda exactamente lo que dura su tramo.
3. Hay dos **escenarios**: hora pico de la **mañana** (05:30–08:30) y de la **tarde** (17:00–20:00),
   cada uno con sus tiempos, su demanda por andén y su flota.
4. Tres estructuras nuevas responden tres preguntas del operador:
   - el **AVL**: ¿quiénes esperaron mucho y dónde?
   - el **montículo**: ¿qué andén atiendo primero?
   - el **árbol de segmentos**: ¿cómo está este tramo del corredor?
5. Todo el estado interno vive en **estructuras implementadas por el equipo**. Las listas y los
   diccionarios de Python solo se usan para **entregar** datos a la interfaz.

---

## 2. Arquitectura en 3 capas

```
CAPA 3 — Interfaz web (web/)        HTML + CSS + JS: mapa, buses animados, paneles   ← etapa 5 (por construir)
        │  solo pide datos y manda órdenes (GET / POST)
CAPA 2 — API (api/)                 FastAPI: "puertas" sin lógica de negocio          ← etapa 4 (por construir)
        │  cada endpoint llama a UN método del Simulador
CAPA 1 — Núcleo (estructuras/ + simulador/)                                            ← COMPLETA
        estructuras/  Nodo, ArregloDinamico, Pila, Cola, ColaPrioridad, ColaCircular,
                      Monticulo, ArbolAVL, ArbolSegmentos   (genéricas: no saben de buses)
        simulador/    Pasajero, Parada, Bus, ruta.py (carga los datos) y Simulador
datos/  ruta_fb28.json + la investigación con sus fuentes y scripts
```

**Regla clave:** cada capa solo conoce la de abajo. El JavaScript no decide nada: no calcula la
hora, ni el avance de un bus, ni qué alerta va primero. Todo eso lo decide la capa 1, que es la
que se prueba con pytest.

| Etapa | Qué | Estado |
|---|---|---|
| 1 | Estructuras como TDA (montículo, AVL, árbol de segmentos) | Cerrada |
| 2 | Uso justificado de cada estructura | Cerrada |
| 3 | Implementar ese uso en el simulador | **Cerrada** (bloques A–E) |
| 4 | API completa | Por construir |
| 5 | Interfaz web | Por construir |

---

## 3. Los datos: una ruta real, no una inventada

| Dato | Valor | Fuente |
|---|---|---|
| Servicio | B28 (hacia Portal Norte) y F28 (hacia Portal Américas), lunes a sábado | Buscador oficial de TransMilenio y GTFS oficial |
| Estaciones | 13, las mismas en los dos sentidos | Ídem |
| Coordenadas | GeoJSON oficial de estaciones troncales | Datos abiertos de TransMilenio (CC BY 4.0) |
| Tiempos de tramo | 24 tramos, medianas de lunes a viernes por franja; ida 29,3 km | GTFS oficial |
| Demanda | Entradas por estación cada 15 min, agosto de 2026, corregidas por colados (+21,9 %) | Validaciones oficiales (CC BY-SA) + índice de evasión |
| Bus | Biarticulado, 250 pasajeros | Alcaldía de Bogotá |
| Prioritarios | 8 % de los pasajeros | Alcaldía y Encuesta de Movilidad 2023 |

**El anillo de 26 andenes.** Cada estación aparece una vez por sentido. Los portales aparecen dos
veces: un andén de llegada, donde solo se baja gente, y uno de salida, donde solo sube.

```
posición:  0              1 … 11              12  |  13              14 … 24              25
andén:   P. Américas  →  …  →  Calle 161  →  P. Norte | P. Norte  →  …  →  Biblioteca Tintal  →  P. Américas
sentido:   B (salida)                    B (llegada) | F (salida)                          F (llegada)
```

- La letra del bus (B28/F28) **no se guarda**: se deduce del sentido del andén donde está
  (`Bus.servicio()`). Así nunca queda desincronizada.
- El destino de cada pasajero se elige **solo hacia adelante en su mismo sentido**: nadie "da la
  vuelta" dentro del bus.

Todo es reproducible: `python datos/investigacion/scripts/regenerar_todo.py` recalcula cada cifra
desde los archivos oficiales.

---

## 4. El motor: qué pasa en un tick

`Simulador.avanzar_tick()` hace, en orden:

1. **Llegan pasajeros.** Cada andén tiene 20 sorteos por tick, con la probabilidad que le
   corresponde a su demanda. Portal Américas recibe en la mañana 4,7 personas por tick.
2. **Cada bus en estación atiende su andén.** Bajan los que llegaron a su destino, suben los que
   caben (primero los prioritarios) y sale hacia el andén siguiente con la duración de ese tramo.
   Un bus expreso, en cambio, pasa de largo hasta llegar a su destino.
3. **Cada bus en tránsito avanza un tick.** Al completar el tramo, su `ColaCircular` rota y queda
   en estación en el andén siguiente.
4. **Se evalúan las alertas de saturación** (montículo y árbol de segmentos).
5. Se guardan las estadísticas y corre el reloj.

**Invariante comprobado por las pruebas:** cada bus tarda exactamente la duración de su tramo, en
ticks.

**La flota arranca como en la realidad.**
- Mañana: 46 buses, 34 hacia el norte y 12 hacia el sur.
- Tarde: 52 buses, 11 hacia el norte y 41 hacia el sur.

Van espaciados en el tiempo: en la mañana pasa un B28 cada 2,3 minutos, lo mismo que programa
TransMilenio en el pico. Algunos buses arrancan a mitad de un tramo.

---

## 5. Las estructuras de la Fase 1 siguen trabajando

| Estructura | Dónde está hoy |
|---|---|
| `ArregloDinamico` (crece ×1,618) | Andenes, flota, tabla de tramos, pasajeros a bordo, estadísticas, fichas de alerta de cada andén, resultados del AVL |
| `ColaPrioridad` (un arreglo de `Cola`) | La fila de cada andén: suben primero los prioritarios y, entre iguales, el que llegó antes |
| `ColaCircular` | La ruta de **cada** bus. Avanzar es rotar; ahora rota al **llegar** a un andén, no en cada tick |
| `Pila` | El historial del operador para deshacer: pausar, reanudar, agregar un bus y **despachar** |
| `Nodo` | La pieza base de las estructuras enlazadas |

Ninguna estructura de la Fase 1 se quitó: las nuevas se sumaron encima.

---

## 6. Árbol AVL: el índice de esperas

**Pregunta que responde:** ¿quiénes esperaron N minutos o más, y dónde? El operador elige N en el
momento.

| | |
|---|---|
| Qué guarda | Los pasajeros que **ya abordaron** (`self.esperas`) |
| Clave | `(tiempo_espera, id_pasajero)`. El id desempata: sin él, dos personas con la misma espera tendrían la misma clave y la segunda borraría a la primera |
| Valor | La **referencia** al objeto `Pasajero`, no una copia |
| Cuándo se inserta | En `_atender_en_estacion`, justo después de `Parada.abordar()`, que devuelve un `ArregloDinamico` con los que subieron. La Parada no conoce el árbol |
| Consulta | `consultar_esperas(minimo, limite)`: pasa los minutos a ticks (techo, solo con enteros) y llama a `rango((t, -inf), (inf, inf))` |
| Respuesta | Resumen por andén y prioridad, más los peores casos primero (se recorre el rango de atrás hacia adelante) |

**Complejidad.** Insertar cuesta O(log n). La consulta cuesta O(log n + k + P), con k los
encontrados y P los andenes.

**En una mañana completa:**
- el árbol guarda **15.166 pasajeros** con una **altura de solo 15**, siempre balanceado;
- 642 de esos pasajeros esperaron 10 minutos o más.

**Por qué un AVL y no otra cosa:**
- *Un arreglo ordenado:* las esperas llegan desordenadas, así que mantener el orden obliga a
  correr elementos en cada inserción, O(n).
- *Un hash:* encuentra una clave exacta, pero no responde "todos los que esperaron más de 15
  minutos".
- *Un contador:* da cuántos, pero no **quiénes** ni **dónde**.

**Detalle técnico defendible.** `rango` y `en_orden` del AVL devuelven un `ArregloDinamico` y no
una lista de Python. El equipo los cambió para cumplir su regla de usar siempre estructuras propias.

> **Frase para el video:** "Un contador responde preguntas fijas. El AVL mantiene ordenados los
> registros completos y responde la pregunta que el operador haga en el momento: con cualquier
> umbral, quiénes y dónde, en tiempo logarítmico."

---

## 7. Montículo de máximos: la cola de atención del operador

**Pregunta que responde:** ¿qué andén atiendo primero?

### 7.1 Cómo se publica una alerta

- **Severidad de un andén:** `esperando / capacidad del bus`. Si vale 1,0, hay tanta gente como la
  que cabe en un bus vacío (250 personas).
- **Umbral de saturación: 1,0.** No se ajustó para forzar alertas.
- **Elemento del montículo:**
  `(severidad, -tick_deteccion, -secuencia, (id_andén, versión))`. Python compara tuplas posición
  por posición:
  1. gana la severidad mayor;
  2. si empatan, la saturación más antigua (al negar el tick, la más antigua queda mayor);
  3. la secuencia nunca se repite, así que Python nunca llega a comparar el último componente.
- **Cuándo se publica** (`_evaluar_alertas`, al final de cada tick):
  - la primera alerta, al cruzar el umbral;
  - después, una nueva solo si la severidad cambió **20 % o más, subiendo o bajando**. Si no, el
    montículo se llenaría de alertas repetidas.

### 7.2 La invalidación perezosa (la idea central)

Cuando un andén publica una alerta nueva, la vieja **no se borra**: borrar del medio de un
montículo no es una operación eficiente. Cada andén tiene una "ficha" (arreglos indexados por su
id) con su **versión** vigente, su **última severidad publicada** y su **tick de detección**.

Al extraer una alerta, `_alerta_valida` la acepta solo si cumple tres condiciones:
1. su versión es la actual;
2. el andén no tiene un bus en camino;
3. el andén sigue saturado **ahora**.

Si no las cumple, se descarta y se sigue con la siguiente.

**Costo amortizado:** cada alerta entra una vez y sale como máximo una vez. Nunca se descartan más
alertas de las que se publicaron.

### 7.3 El botón "Atender" y el despacho

- **`atender()`** extrae hasta encontrar la primera alerta válida y llama a `despachar_bus(andén)`.
  Revisa el **tope de la flota antes** de extraer, para no perder la alerta si el despacho falla.
- **`_portal_mas_cercano`** suma los ticks recorriendo el anillo desde cada portal y elige el de
  menor tiempo. A un andén del sentido B se llega desde Portal Américas sin un `if` por sentido,
  y la regla sirve igual con más portales en el futuro.
- **El bus despachado** sale **expreso y vacío**:
  - pasa de largo por los andenes intermedios;
  - al llegar a su destino se comporta como un bus normal y sigue circulando;
  - mientras va en camino, su andén no genera alertas. La única fuente de verdad de eso es
    `bus.anden_destino`.
- **Deshacer** (con la `Pila`):
  - un despacho se deshace solo si el bus va vacío;
  - si ya llegó y subió gente, se rechaza y la acción se conserva;
  - al deshacer, el andén vuelve a alertar en el tick siguiente si sigue saturado.
- **`alertas_urgentes(k)`**, para el panel: saca las k alertas válidas más urgentes y **reinserta
  las mismas tuplas**. Es una lectura que deja el montículo con las mismas alertas válidas.

### 7.4 Lo que muestra el escenario de la mañana

| Mañana (05:30–08:30) | Sin atender | Atendiendo apenas hay alerta |
|---|---|---|
| Máximo de personas esperando en un andén | **472 en Banderas B (06:58)** | **328 en Banderas B (06:33)** |
| Espera promedio | 3,53 min | **3,01 min** |
| Despachos | 0 | 1 |

- **Banderas se satura sola:** los buses ya llegan llenos desde Portal Américas y Biblioteca Tintal.
  Es la congestión real de la troncal Américas, y aparece sin forzar ningún dato.
- **Un solo despacho a tiempo** baja el pico en un 30 % y la espera promedio en medio minuto.
- **La tarde no genera ninguna alerta**: su máximo es 60 personas. Ahí la oferta alcanza para la
  demanda, y eso también es un resultado.

> **Frase para el video:** "El montículo siempre tiene a mano el andén más urgente en O(1), y
> atenderlo cuesta O(log n). Las alertas viejas no se borran: se descartan cuando salen, y eso
> evita búsquedas lineales."

---

## 8. Árbol de segmentos: el panorama por sector

**Pregunta que responde:** en el sector del corredor que el operador elige, por ejemplo de Banderas
a Calle 106, ¿cuántos andenes están pendientes y cuál es el peor?

| | |
|---|---|
| Hoja del andén i | `(severidad_publicada, i, 1)` si tiene alerta vigente; `(0.0, i, 0)` si no |
| `combinar_sector(a, b)` | Gana la severidad mayor; si empatan, el índice menor; los pendientes se **suman** |
| Neutro | `(-inf, inf, 0)`: nunca gana y no suma |
| Consulta | `consultar_sector(desde, hasta)` en O(log P); `consultar_todo()` en O(1) para `andenes_pendientes` en `estado()` |

- **"Pendiente"** significa saturado **y** sin bus en camino. No es lo mismo que "saturado".
- **Es una copia derivada del montículo.** Se actualiza **solo** en el punto único de publicación,
  nunca en cada tick:
  - se publica una alerta (`_publicar_alerta`);
  - se restablece la referencia de un andén (`_restablecer_referencia`): al salir de saturación, al
    llegar el despachado y al deshacer;
  - se despacha un bus (`despachar_bus`).
- **¿Por qué funciona?** `combinar_sector` es **asociativa**: da igual agrupar (A, B) y luego C, o A
  y luego (B, C). Por eso el árbol responde cualquier rango juntando pedazos ya calculados. Las
  pruebas lo comprobaron en 2.000 casos al azar.
- **El árbol sigue siendo genérico:** no sabe de andenes. La hoja, `combinar` y el neutro viven en
  el Simulador.
- **Verificación:** durante una mañana completa, con despachos, el árbol coincide con un recorrido
  lineal en sectores al azar y con las alertas válidas del montículo, en cantidad y severidad máxima.

> **Frase para el video:** "Un recorrido lineal costaría O(P) por consulta. El árbol responde
> cualquier sector en O(log P), porque la operación es asociativa, y se mantiene sincronizado con
> el montículo en un solo punto del código."

---

## 9. Cómo se conectan las tres

```
Un tick:
  llegan pasajeros ──► ColaPrioridad del andén
  bus en estación ───► Parada.abordar() ──► ArregloDinamico de los que subieron ──► AVL.insertar
  fin del tick ──────► _evaluar_alertas ──► _publicar_alerta ──► Montículo.insertar
                                                               └─► ÁrbolSegmentos.actualizar

El operador pulsa "Atender":
  atender() ──► Montículo.extraer_raiz (descarta las viejas) ──► despachar_bus
             ──► Pila.apilar(despacho)  y  ÁrbolSegmentos.actualizar(andén, sin pendiente)
  el expreso viaja (ColaCircular) ──► llega ──► atiende el andén ──► nuevos registros en el AVL
```

- **Separación de responsabilidades:** la `Parada` no conoce el AVL, y las estructuras no saben
  nada del dominio.
- **Cada estructura tiene un solo dueño:** el `Simulador`.

---

## 10. Calidad del código (para mencionar en una frase)

- **700 pruebas automáticas (pytest), todas aprobadas.** Cada pieza se probó también con
  **mutantes**: se metían errores a propósito para confirmar que las pruebas los detectaban.
- **Reproducible:** la misma semilla da exactamente la misma simulación.
- **El modo de la Fase 1 sigue idéntico:** una prueba compara sus resultados exactos, y la versión
  Tkinter de `legacy/` sigue funcionando.
- **Detalles numéricos cuidados:**
  - con números de punto flotante, `(1,2 − 1,0) / 1,0` da `0,19999…`, así que la regla del 20 % usa
    una tolerancia;
  - la espera promedio se convierte a minutos antes de dividir, para no perder precisión.

---

## 11. Lo que falta por construir (lo que el video mostrará en las demos)

**Etapa 4, la API (FastAPI).** Cada endpoint llama a un método que ya existe:

| Endpoint | Método |
|---|---|
| `POST /api/reiniciar` (escenario mañana o tarde) | `Simulador.desde_ruta(...)` |
| `POST /api/avanzar` | `avanzar_tick()` (el navegador manda el reloj) |
| `POST /api/atender` | `atender()`; los errores salen como 4xx |
| `POST /api/deshacer`, `/api/pausar`, `/api/reanudar` | ya existen |
| `GET /api/estado` | `estado()`: hora, buses en tránsito, expresos, `andenes_pendientes` |
| `GET /api/ruta` | andenes con coordenadas y tramos (se pide una vez) |
| `GET /api/alertas?limite=N` | `alertas_urgentes(N)` |
| `GET /api/esperas?minimo=N` | `consultar_esperas(N, …)` |
| `GET /api/sector?desde&hasta` | `consultar_sector(…)` |

**Etapa 5, la interfaz web:**
- mapa de Bogotá con la ruta;
- buses animados entre estaciones, con el avance `1 − ticks_restantes / duracion_tramo`;
- el expreso dibujado distinto;
- panel "Atender ahora", que usa el montículo;
- tabla y control de umbral de esperas, que usan el AVL;
- panel de sector, que usa el árbol de segmentos;
- selector de escenario (mañana o tarde).

---

## 12. Limitaciones dichas con honestidad (por si las preguntan)

1. **Tiempos aproximados:** el horario oficial (GTFS) reparte el tiempo de viaje según la
   distancia, así que no mide demoras propias de cada tramo.
2. **Demanda supuesta en parte:** las validaciones no dicen qué ruta ni qué sentido toma cada
   persona. Se repartió según la proporción de buses que salen de cada estación (supuesto S14).
3. **El despacho expreso es un supuesto del modelo.** No se afirma que TransMilenio lo haga así.
4. **El AVL solo indexa a quienes ya abordaron.** Una fila larga sin bus no aparece hasta que suben.
5. **La ventaja de las estructuras es de escala.** Con 26 andenes, un recorrido lineal también sería
   rápido; el costo logarítmico importa cuando la red crece (Fase 3: más rutas y portales).

---

## 13. Sugerencia de guion (5 minutos)

| Tiempo | Bloque | Qué se ve | Qué se dice |
|---|---|---|---|
| 0:00–0:30 | Problema | Mapa con la ruta B28/F28 | Ruta real, datos oficiales, congestión de la troncal Américas |
| 0:30–1:10 | Arquitectura y motor | Diagrama de 3 capas; buses moviéndose | Ticks de 10 s, en estación o en tránsito, flota espaciada como la real |
| 1:10–1:40 | Fase 1 que sigue viva | Fila de un andén; un bus girando en el portal | ColaPrioridad, ColaCircular y Pila (deshacer) |
| 1:40–2:40 | Montículo | Banderas se pone roja; panel "Atender ahora"; clic en Atender; expreso | Severidad, tupla, invalidación perezosa, portal más cercano; el pico baja de 472 a 328 |
| 2:40–3:30 | Árbol de segmentos | Selector de sector sobre el corredor | Pendientes y peor andén en O(log n), asociatividad, punto único |
| 3:30–4:20 | AVL | Control de umbral y tabla de esperas | Clave (espera, id), rango, 15.166 pasajeros con altura 15 |
| 4:20–5:00 | Cierre | Mañana frente a tarde; pruebas en verde | La tarde no se satura; 700 pruebas; limitaciones y Fase 3 |

**Preguntas probables de la sustentación:**
- ¿Por qué la clave del AVL lleva el id?
- ¿Por qué el montículo no borra las alertas viejas?
- ¿Por qué se niega el tick de detección en la tupla?
- ¿Qué hace asociativa a `combinar_sector`, y por qué importa?
- ¿Por qué la letra B28/F28 no se guarda en el bus?
- ¿Qué pasa si se deshace un despacho cuyo bus ya subió gente?
- ¿Por qué el árbol de segmentos no se actualiza en cada tick?
- ¿Por qué hay una lista de Python en la construcción del árbol? (La copia que entrega `mostrar()`
  es temporal y solo sirve para construirlo.)
