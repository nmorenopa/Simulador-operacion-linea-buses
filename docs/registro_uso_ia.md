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

## Resumen

| Parte | Hecho por |
|---|---|
| Estructuras de datos (Fase 1 y 2) | Equipo (la IA revisó y agregó 3 métodos al AVL) |
| Uso y justificación de las estructuras | Equipo (la IA redactó) |
| Simulador (`simulador/`) | Equipo con guía de la IA; la IA escribió la carga de la ruta y el motor por ticks |
| API | Nicolás empezó; la IA la completó |
| Interfaz web | Mayormente IA |
| Pruebas | IA |
