# Registro de uso de IA

Herramienta usada: **Claude (Claude Code)**, como asistente de programación. Este documento
resume qué hizo la IA y qué hizo el equipo en cada fase.

**Regla del proyecto:** las estructuras de datos las implementa el equipo, sin librerías que las
sustituyan. La IA da analogías, pistas y pruebas, revisa y corrige solo con el visto bueno del
equipo. Las excepciones están anotadas abajo.

---

## Fase 1 (simulador de 8 paradas en Tkinter)

Cada estructura y cada clase la implementó un integrante, sin IA:

- **Pablo:** `Nodo`, `ArregloDinamico` y `Bus`.
- **Santiago:** `Cola`, `Pila` y `Pasajero`.
- **Nicolás:** `ColaCircular`, `ColaPrioridad`, `Parada` y `Simulador`.

Uso de IA declarado por el equipo:

- **Pruebas con pytest: 100 % IA.** El equipo las ejecutó y revisó que verificaran lo correcto.
- **Animaciones de la interfaz Tkinter: 70 % IA.** El equipo diseñó los elementos gráficos y
  conectó la interfaz con `Bus`, `Parada` y `Simulador`.
- **Docstrings, comentarios y tipado: 30 % IA.**

---

## Fase 2 (ruta real B28/F28 con interfaz web)

El trabajo se hizo en 5 etapas.

### Etapa 1 — Estructuras nuevas como TDA

- **Equipo:** montículo (Nicolás), AVL (Santiago) y árbol de segmentos (Pablo), de cero.
- **IA:** revisión y correcciones menores aprobadas por el equipo: nombres en español, un error
  en `en_orden()` del AVL con el árbol vacío, el conteo del tamaño, tipado del árbol de segmentos
  y estandarización de `esta_vacio()` y `tamano()` en todas las estructuras. Escribió las pruebas.
- **Excepción:** a pedido de Nicolás, la IA escribió en el AVL `maximo()`, `minimo()` y `techo()`
  (sin cambiar lo existente).

### Etapa 2 — Uso y justificación de cada estructura

- **Equipo:** decidió el uso de cada estructura y las **premisas** de la decisión (dinamismo y
  relevancia), y respondió las preguntas de diseño.
- **IA:** propuso alternativas, señaló casos borde y redactó la justificación en
  `explicacion_estructuras.md` a partir de las decisiones del equipo.

### Etapa 3 — Implementación en el simulador

- **Investigación de datos:** la guió el equipo; la IA ayudó a buscar fuentes oficiales, procesar
  los archivos (GTFS, validaciones, GeoJSON) y verificar las cifras de forma independiente.
- **Implementado por Nicolás con guía de la IA:** el índice de esperas con el AVL, el servicio
  B28/F28 y el destino de cada pasajero, la cola de alertas con el montículo (publicar, atender,
  despachar el expreso, deshacer, ver las más urgentes) y el panorama por sector con el árbol de
  segmentos.
- **Escrito por la IA con el visto bueno de Nicolás:** la carga de la ruta (`simulador/ruta.py`),
  el motor por ticks de 10 s y la creación de la flota inicial.
- **IA:** todas las pruebas nuevas (en total el proyecto tiene 749).

### Etapa 4 — API (FastAPI)

- **Nicolás:** los primeros endpoints (estado, reporte, avanzar, pausar, reanudar, deshacer), con
  guía de la IA, incluido el candado para un único `Simulador` en memoria.
- **IA, con el aval de Nicolás (por tiempo):** completó los 13 endpoints sobre la ruta real y sus
  pruebas. La API no tiene lógica de negocio: cada endpoint llama a un método del `Simulador`.

### Etapa 5 — Interfaz web

- **IA:** escribió la mayor parte (HTML, CSS y JavaScript): mapa, animación de los buses,
  recorrido, ficha de estación y paneles del operador. Lo hizo por pasos aprobados por el equipo y
  revisados en el navegador.
- **Equipo:** definió qué debía mostrar la interfaz y revisó el resultado.
- **IA:** pruebas de humo con Playwright y las capturas del manual de usuario.

### Documentación

La IA redactó los documentos de `docs/` a partir de las decisiones y correcciones del equipo, que
los revisó.

---

## Fase 3 (red troncal completa con grafos)

### Planeación
La IA revisó el estado del proyecto, midió el tamaño de la red troncal en el GTFS completo y
redactó `docs/plan_fase3.md` (etapas por capas, decisiones y riesgos), que Nicolás aprobó el 8-dic
con las decisiones D1–D4. También redactó `docs/guia_grafos.md`: teoría básica de grafos con
analogías de TransMilenio y pseudocódigo del TDA `Grafo`, BFS, DFS y Dijkstra, para que el equipo
los implemente.

### Etapa 0 — Datos de la red
La IA escribió `datos/investigacion/scripts/paso6_red.py` y `generar_red_json.py`, que sacan de los
datos ya descargados (GTFS, GeoJSON y validaciones) la red troncal completa: 143 estaciones y 113
servicios, con tiempos, frecuencias, flota, demanda y zona. También escribió la tabla de casos
especiales (`red/equivalencias_estaciones.csv`, para que el equipo la revise), el diagnóstico, la
documentación de los datos y 22 pruebas de `datos/red_troncal.json`. Se usaron los mismos métodos de
la Fase 2: el B28 y el F28 de la red coinciden exactamente con `ruta_fb28.json`.
Tras la revisión del equipo, la IA analizó con los datos los casos de Calle 76, Ricaurte, Patio Bonito,
los servicios sin pareja, la flota y los colores, y anotó las decisiones R1–R12 en `docs/plan_fase3.md`.
Con la orden de Nicolás, la IA aplicó esas decisiones:
- bajó las validaciones oficiales de octubre (F17), que dan la demanda real de Patio Bonito;
- comprobó que el archivo de agosto que se usaba es idéntico al oficial;
- verificó que el GTFS no trae los colores por letra;
- cambió `paso6_red.py`, `generar_red_json.py` y las pruebas (31; 780 en total, todas bien), y creó
  `red/parametros_red.csv` y `red/paleta_colores.csv`.

La red quedó con 140 estaciones y 90 servicios, todos con pareja de vuelta.

### Etapa 2 — Uso de cada estructura nueva
A pedido de Nicolás, la IA redactó las decisiones E2.1–E2.5 de `docs/plan_fase3.md` (los tres grafos,
qué hace cada algoritmo y cómo cambian las estructuras de la Fase 2), con cifras medidas en
`datos/red_troncal.json` y un prototipo fuera del repositorio. Nicolás las firmó el 9-dic. Al cerrar la
etapa 1, la IA las pasó a `contexto.md` §5.1 y a `explicacion_estructuras.md` §6.

### Etapa 1 — Grafo como TDA
- **Equipo:** Santiago escribió `recorridos.py` (BFS y reconstruir camino) con sus pruebas, la prueba de
  integración y `grafos_santiago.md`; Nicolás, `caminos_minimos.py` (Dijkstra) con sus pruebas y
  `grafos_nicolas.md`.
- **IA (revisión del acople, 9-dic):** revisó todo contra el contrato de las guías y corrigió la prueba de
  integración (creaba el grafo con `Grafo(6, ...)` en vez de `Grafo()` + `agregar_vertice()`). Comprobó
  con los datos reales que el grafo reproduce las cifras de la etapa 2. Por pedido de Nicolás, unió los
  `grafos_*.md` en `explicacion_estructuras.md` §5 (tarea que las guías le daban a Santiago).
- **Excepción:** los archivos de Pablo llegaron vacíos a `main`. Por decisión de Nicolás, la IA escribió
  `estructuras/grafo.py`, `estructuras/conectividad.py`, `tests/test_grafo.py`,
  `tests/test_conectividad.py` y `docs/grafos_pablo.md`, siguiendo su guía. Pablo los estudia para la
  sustentación.
- Resultado: 51 pruebas de grafos y 831 en total, todas en verde.

### Etapa 3 — La red en el simulador (plan exprés del 9-dic)
Nicolás pidió hacerla entre él y la IA, automatizando lo que no hace falta para entender cómo funciona.
- **IA:** redactó el plan por subetapas (`plan_fase3.md`) y escribió en `simulador/red.py` la carga del
  JSON, los tres grafos, la búsqueda por nombre con el AVL y las consultas con BFS (`alcance` y
  `menos_buses`). También conectó la red con el `Simulador` (`camino`, `alcance` y `buscar_estaciones`)
  y escribió las pruebas (`test_red.py` y `test_simulador_red.py`).
- **Nicolás:** escribió, a partir de bocetos con los pasos en comentarios, las tres piezas que usan los
  grafos: `validar` (DFS), `itinerario` (Dijkstra con un árbol guardado por origen, `reconstruir_camino` y
  la agrupación en tramos) y `despacho` (Dijkstra con los portales como fuentes). La IA las revisó.
- Resultado: 866 pruebas, todas en verde.

### Etapa 4 — API de la red (plan exprés del 9-dic)
A pedido de Nicolás, la IA planificó y escribió los endpoints `GET /api/red`, `/api/estaciones`,
`/api/camino` y `/api/alcance` con el mismo molde de la Fase 2 (candado, un método del `Simulador` y
`ValueError` → 400). Para `/api/red` agregó `Simulador.red()` y los datos de dibujo de la `Red`
(coordenadas, zona y colores). También escribió las 19 pruebas de `tests/test_api_red.py`. Nicolás revisa.

### Etapa 5 — Interfaz web de la red (en curso)
Nicolás puso las reglas: la skill `frontend-design`, solo `web/` (sin tocar `api/` ni `simulador/`), un
panel de operación legible, rojo TransMilenio como acento y sin logos. También pidió aprobar la dirección
visual antes de tocar archivos. La IA propuso la dirección "Rutero" y Nicolás la aprobó con dos
decisiones: el B28 y el F28 usan los colores de la red, y las letras se guardan en `web/fuentes/`.
- **5.1 (IA):** rehízo `estilos.css` e `index.html`:
  - paleta "Rutero" y letras Barlow Semi Condensed y Atkinson Hyperlegible Next;
  - barra blanca con franja roja y fichas de servicio;
  - "Atender ahora" encabeza el panel y es lo único en rojo, junto con un pulso en el mapa sobre el
    andén más urgente;
  - pestañas en la columna izquierda (`pestanas.js`).

  También ajustó los colores y textos de `mapa.js`, `ficha.js`, `paneles.js`, `estaciones.js` y
  `buses.js` sin cambiar la lógica, y agregó 2 pruebas de humo. Nicolás revisa con el servidor.
- **5.2 (IA):** escribió cuatro módulos nuevos:
  - `red.js`: la red completa en el mapa, en un canvas debajo del FB28;
  - `buscador.js`: campo con sugerencias sobre el AVL de nombres;
  - `ficha_red.js`: los servicios de cada estación y el recorrido del servicio elegido;
  - `alcance.js`: la pestaña Alcance con el BFS con límite.

  Agregó en `api.js` las tres consultas que faltaban y 3 pruebas de humo, que comparan lo que muestra
  la página con lo que responde la API.
- **Ajustes de la 5.2 (IA, tras la revisión de Nicolás):**
  - Dibuja solo la vía física, sin los saltos de los expresos, y segmenta las troncales por color
    como el plano de referencia.
  - Hace que el FB28 y sus buses sigan la troncal, con un Dijkstra simple en `red.js` que solo sirve
    para el dibujo.
  - Agrega el selector de troncales (`troncales.js`).
  - Con permiso de Nicolás, agrega a `api/main.py` la cabecera `Cache-Control: no-cache` para los
    archivos de la web.
  - Suma 3 pruebas (2 de la web y 1 de la API).
- **5.3 (IA):**
  - Escribió `planificador.js`, la pestaña Viaje: pide el viaje más rápido (Dijkstra) y el de menos
    buses (BFS) a `/api/camino` y los muestra lado a lado. Del elegido muestra la tira de rutero y
    lo dibuja en el mapa.
  - Afinó la regla de los tramos dibujados: un tramo sobra si un servicio para entre sus puntas o si
    ya hay un camino dibujado casi igual de corto.
  - Ajustó el modo presentación, la vista en celular y la accesibilidad; agregó `texto.js` para que
    Leaflet no use `innerHTML`.
  - Sumó 2 pruebas de humo y la §7 del documento interno de la web.

---

## Resumen

| Parte | Hecho por |
|---|---|
| Estructuras de datos (Fase 1 y 2) | Equipo (la IA revisó y agregó 3 métodos al AVL) |
| Grafos (Fase 3) | Santiago (BFS) y Nicolás (Dijkstra); la IA escribió el `Grafo` y DFS (la parte de Pablo llegó vacía) y revisó el acople |
| Red en el simulador (Fase 3) | Nicolás escribió validar, itinerario y despacho; la IA, la carga, los grafos, BFS y la conexión con el `Simulador` |
| API de la red (Fase 3) | IA (4 endpoints con el molde de la Fase 2); Nicolás revisa |
| Uso y justificación de las estructuras | Equipo (la IA redactó) |
| Simulador (`simulador/`) | Equipo con guía de la IA; la IA escribió la carga de la ruta y el motor por ticks |
| API | Nicolás empezó; la IA la completó |
| Interfaz web | Mayormente IA |
| Pruebas | IA |
