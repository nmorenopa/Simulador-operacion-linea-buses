# Registro de uso de IA

**Herramienta:** Claude, en su versión de asistente de programación (Claude Code).

**Para qué la usamos, en general:**
- como tutor, para entender cada estructura antes de escribirla;
- como revisor del código del equipo;
- como apoyo en las partes que no son el objetivo del curso: interfaz web, integración de datos,
  pruebas automáticas y documentación.

**Regla del proyecto:** las estructuras de datos y su uso en el simulador las decide y las implementa
el equipo. La IA explica, propone y revisa, y solo cambia lo del equipo con su visto bueno.

## Fase 1: simulador de escritorio

El equipo escribió **sin IA** las estructuras lineales y las clases del simulador:
- Pablo: Nodo, Arreglo dinámico y Bus;
- Santiago: Cola, Pila y Pasajero;
- Nicolás: Cola circular, Cola con prioridad, Parada y Simulador.

La IA escribió las pruebas automáticas, que el equipo corrió y revisó. También hizo buena parte de las
animaciones de la interfaz Tkinter: el equipo diseñó los elementos gráficos y los conectó con el
simulador. Además ayudó con algunos comentarios, documentación y tipado.

## Fase 2: ruta real B28/F28 con interfaz web

El equipo implementó de cero las tres estructuras nuevas:
- el montículo (Nicolás);
- el árbol AVL (Santiago);
- el árbol de segmentos (Pablo).

También decidió dónde y por qué usar cada una. La IA:
- revisó las estructuras y propuso correcciones menores, que el equipo aprobó;
- por pedido de Nicolás, agregó tres consultas al AVL (mínimo, máximo y techo);
- redactó la justificación a partir de las decisiones del equipo.

En el simulador, Nicolás conectó las estructuras nuevas con la guía de la IA: el índice de esperas, la
cola de alertas, el despacho de expresos y el panorama por sector. La IA, con su visto bueno, escribió
la carga de la ruta desde los datos y el motor por ticks.

La investigación de datos la guió el equipo. La IA ayudó a buscar las fuentes oficiales, procesar los
archivos (programación GTFS, mapa de estaciones y validaciones de TuLlave) y verificar las cifras con
scripts reproducibles.

La API la empezó Nicolás y la completó la IA, por tiempo. La IA hizo la mayor parte de la interfaz web,
por pasos que el equipo aprobaba y revisaba en el navegador.

## Fase 3: red troncal completa con grafos

**Planeación y datos.**
- La IA midió el tamaño de la red en los datos oficiales y propuso un plan por etapas, que el equipo
  aprobó con sus decisiones.
- Escribió una guía de grafos con analogías y pseudocódigo para que cada integrante implementara su
  parte.
- Armó los datos de la red troncal completa con scripts reproducibles. Los casos dudosos (estaciones
  que no casaban, servicios sin pareja, colores) los decidió el equipo.

**El grafo y sus algoritmos.**
- Santiago escribió BFS y la reconstrucción del camino.
- Nicolás escribió Dijkstra.
- La parte de Pablo (el TDA Grafo y DFS) no llegó a tiempo. Por decisión del equipo la escribió la IA,
  siguiendo la guía, y Pablo la estudia para la sustentación.
- La IA revisó que todo encajara y unió las explicaciones en un solo documento.

**La red en el simulador.**
- Nicolás escribió las tres piezas centrales a partir de bocetos con los pasos en comentarios: validar
  la red con DFS, el itinerario con Dijkstra y el despacho con Dijkstra desde varios portales.
- La IA escribió lo mecánico: la carga de los datos, la construcción de los grafos, la búsqueda por
  nombre y las consultas con BFS.
- La IA escribió también los nuevos endpoints de la API, siguiendo el mismo molde de la Fase 2.

**Interfaz y rutas.**
- La IA diseñó y programó la nueva interfaz: la red en el mapa, el buscador, el planificador de viajes
  y el alcance. El equipo puso las reglas de diseño, aprobó la dirección visual y pidió los ajustes.
- Con autorización expresa de Nicolás, la IA hizo los cambios en el simulador y en la API para poder
  elegir entre 38 rutas.

**Cierre.**
- La IA reorganizó la documentación final: contexto, explicación de estructuras, manual de usuario y
  este registro.
- Tomó las capturas del manual con Playwright.
- Escribió las pruebas automáticas de cada etapa. El proyecto termina con 984 pruebas que pasan.

## En resumen

Las estructuras de datos son del equipo, salvo el grafo y DFS de la Fase 3, que escribió la IA por
decisión del equipo. También son del equipo las decisiones de diseño y las piezas centrales del
simulador.

La IA fue tutor y revisor en esas partes. Hizo la mayor parte de lo que rodea al núcleo: la interfaz
web, la integración de los datos, las pruebas automáticas y la documentación. Siempre trabajó con
instrucciones y revisión del equipo.
