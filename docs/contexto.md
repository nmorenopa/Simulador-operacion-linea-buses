# Contexto del proyecto

**Simulador de operación de TransMilenio**: proyecto del curso **Estructuras de Datos**.

Equipo: Pablo José Cárdenas, Nicolás Moreno Parra y Santiago Rodríguez Ortega.

---

## 1. Qué es

Un tablero de operación para la **red troncal de TransMilenio** (Bogotá):

- La red completa se ve en un mapa real: 140 estaciones y 90 servicios, cada troncal en el color de
  su zona.
- Cualquiera de **38 rutas** se simula en vivo, con buses y pasajeros, en la hora pico de la mañana o
  de la tarde.
- El usuario hace de **operador**: ve dónde se acumula la gente, recibe alertas en orden de urgencia y
  despacha buses expresos de refuerzo.
- Un **planificador de viajes** calcula, entre dos estaciones cualesquiera, el viaje más rápido y el de
  menos buses.

Cada cosa que se ve en pantalla la calcula una **estructura de datos hecha por el equipo**. La
explicación de cada una está en `explicacion_estructuras.md` y el uso de la interfaz en
`manual_usuario.md`.

## 2. Objetivo del curso

Aprender cómo funcionan las estructuras de datos, cuándo conviene cada una y **poder defenderlo
oralmente**. El simulador es el medio, no el fin. Las prioridades fueron:

1. Estructuras implementadas a mano, sin librerías que las reemplacen (`heapq`, `bisect`,
   `networkx`…).
2. Que todo funcione junto.
3. Que se vea profesional.

## 3. Cómo evolucionó (tres fases)

| Fase | Qué se simulaba | Estructuras nuevas | Interfaz |
|---|---|---|---|
| **1** | Una línea circular inventada de 8 paradas | Nodo, Arreglo dinámico, Pila, Cola, Cola con prioridad, Cola circular | Escritorio (Tkinter) |
| **2** | La ruta real **B28/F28** (Portal Américas ↔ Portal Norte), 13 estaciones, con datos oficiales | Árbol AVL, Montículo (de máximos y de mínimos), Árbol de segmentos | Web con mapa (FastAPI + HTML/CSS/JS) |
| **3** | La **red troncal completa** y 38 rutas a elegir | Grafo (lista de adyacencia) con BFS, DFS y Dijkstra | La misma web, con la red, el planificador y el alcance |

En cada fase se agregaron estructuras **sin quitar ninguna** de las anteriores: todas siguen en uso.

## 4. Arquitectura: tres capas

Cada capa solo conoce la de abajo.

```
CAPA 1  estructuras/  Las estructuras de datos, genéricas: no saben nada de buses ni pasajeros
        simulador/    El dominio: Pasajero, Parada, Bus, la carga de rutas (ruta.py),
                      la red troncal con sus grafos (red.py) y el motor (simulador.py)
CAPA 2  api/          FastAPI. Cada endpoint llama a UN método del Simulador; no tiene lógica propia
CAPA 3  web/          HTML + CSS + JavaScript plano, con el mapa de Leaflet; solo dibuja y manda órdenes
datos/                Las rutas en JSON, la red troncal y la investigación reproducible de los datos
tests/                Pruebas automáticas (pytest y Playwright)
legacy/               La versión de escritorio de la Fase 1, que se conserva
```

**Cómo trabajan juntas:**

- Hay un único `Simulador` en memoria.
- El navegador marca el ritmo: en cada paso pide a la API que avance el reloj (`POST /api/avanzar`) y
  dibuja lo que recibe. La animación de los buses corre en el navegador sin bloquear la página.
- El reloj avanza en **ticks de 10 segundos** simulados.
- La API tiene 18 puertas (*endpoints*), todas con el prefijo `/api/`:
  - de consulta (GET): `salud`, `estado`, `reporte`, `ruta`, `rutas`, `alertas`, `esperas` y `sector`;
  - de órdenes (POST): `avanzar`, `pausar`, `reanudar`, `atender`, `deshacer` y `reiniciar`;
  - de la red (GET): `red`, `estaciones`, `camino` y `alcance`.

  La lista con sus parámetros está en el comentario inicial de `api/main.py`, y la documentación
  interactiva en `http://127.0.0.1:8000/docs` cuando el servidor está encendido.

## 5. Decisiones de diseño principales

1. **Dos niveles de detalle.**
   - La **red** (todas las estaciones y servicios) siempre se ve y se consulta: mapa, viajes y alcance.
   - El **detalle** (buses y pasajeros individuales) corre para **una ruta a la vez**, la que elija el
     usuario.
2. **Unidades.** Dentro del simulador todo se mide en ticks; lo que ve el usuario va en minutos. La
   conversión la hace el simulador, nunca la API.
3. **Alertas.**
   - Un andén se satura cuando la gente que espera llena al menos un bus (severidad ≥ 1,0).
   - Se publica una alerta nueva solo si la severidad cambia un 20 % o más.
   - El montículo y el árbol de segmentos se actualizan juntos, desde un único punto del código.
4. **Despacho.** "Atender" envía un bus expreso y vacío desde el portal más cercano en tiempo; después
   circula normal. Se puede deshacer mientras vaya vacío. La flota tiene un tope de 6 buses de
   reserva.
5. **Destino del pasajero.** Cada pasajero viaja en su sentido y se baja aguas abajo; nadie da la
   vuelta completa en el bus.
6. **Viajes en la red.**
   - "Más rápido" = Dijkstra sobre el grafo de servicios. Cada cambio de bus paga una espera de medio
     intervalo entre buses.
   - "Menos buses" = BFS sobre el grafo de transbordos.
7. **Reproducible.** Con la misma semilla (42 por defecto), la simulación se repite igual.

## 6. Datos reales y supuestos

**Fuentes.** Todas las cifras salen de datos abiertos oficiales:

- la programación de TransMilenio en formato GTFS (rutas, paradas, tiempos y frecuencias);
- el mapa oficial de estaciones (GeoJSON con coordenadas);
- las validaciones de tarjeta TuLlave por estación y hora (la demanda).

La lista completa, con formato para citar en IEEE, está en `datos/investigacion/fuentes.md`. Todo se
puede regenerar con `python datos/investigacion/scripts/regenerar_todo.py`, y el detalle de cada
archivo está en `datos/README.md`.

**La red.** 140 estaciones y 90 servicios troncales (cada sentido cuenta como un servicio), con sus
tiempos de tramo, intervalos, flota y demanda por estación.

**Las rutas simulables.**
- El **B28/F28** usa sus datos detallados por sentido.
- Las otras **37 rutas** se arman con los datos de la red y la misma fórmula de demanda del B28/F28,
  calibrada con él.
- Quedan fuera 6 parejas de servicios: dos paran en estaciones distintas a la ida y al regreso, y
  cuatro no operan en los dos sentidos en la tarde.

**Supuestos del modelo.**
- Tick de 10 s; la demanda es constante dentro de cada franja pico (05:30–08:30 y 17:00–20:00).
- 8 % de pasajeros prioritarios; capacidad del bus biarticulado: 250.
- El bus no se demora en la estación; en el portal da la vuelta en 60 s.
- La espera al cambiar de bus es medio intervalo entre buses.
- El despacho de expresos es una herramienta del simulador, no una práctica oficial de TransMilenio.

**Limitaciones.**
- Los tiempos de tramo son los programados, no los reales, y no hay congestión.
- La demanda no separa ruta ni sentido, así que se reparte con una fórmula.
- Se simula una ruta a la vez: ver buses de toda la red al mismo tiempo queda como trabajo futuro.

## 7. Trabajo futuro

1. Buses y pasajeros de **toda la red a la vez**, con transbordos reales entre rutas.
2. Usar en la simulación en vivo el despacho por Dijkstra con varias fuentes (ya implementado en la
   red).
3. Incidentes o cierres de estaciones con duración aleatoria.
4. Modo didáctico que anime Dijkstra paso a paso.
5. Tiempos de permanencia en estación según la carga y demanda hora a hora.

## 8. Reglas de trabajo con la IA

- Las estructuras de datos y el simulador los implementó el equipo. La IA dio pistas, analogías,
  pseudocódigo y pruebas, y revisó. Las excepciones están en `registro_uso_ia.md`.
- La interfaz web, los scripts de datos, las pruebas y la documentación los hizo mayormente la IA, con
  las decisiones y la revisión del equipo.
