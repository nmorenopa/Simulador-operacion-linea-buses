# Contexto del proyecto (para iniciar la siguiente fase)

> Documento único de contexto para el equipo y el asistente de IA. Reemplaza a los anteriores
> `contexto_fase2.md`, `supuestos_y_datos_pendientes.md`, `contexto_interfaz.md`,
> `contexto_video_fase_2.md`, `descripcion.md`, `plan_preparacion.md`, `preparar_maquina.md` e
> `instalacion.md` (siguen en el historial de Git, commit `70711f1`).
> Equipo: Pablo José Cárdenas, Nicolás Moreno Parra y Santiago Rodríguez Ortega.
> Última actualización: 29-nov-2026, al cerrar la Fase 2.

## 1. Objetivo del curso

Aprender y **poder defender oralmente** cómo funcionan las estructuras de datos y cuándo
aplicarlas. El simulador es el vehículo. Prioridades: (1) estructuras implementadas a mano por el
equipo, (2) que todo funcione junto, (3) que se vea profesional. Nunca se reemplaza una estructura
propia por una librería (`heapq`, `bisect`, `sortedcontainers`, `networkx`…).

## 2. Dónde quedó la Fase 2

- Ruta real **FB28**: B28 (Portal Américas → Portal Norte) y F28 (de vuelta). 13 estaciones,
  modeladas como un anillo de **26 andenes** en una `ColaCircular`: cada portal aparece dos veces
  (andén de llegada y de salida). La letra B/F se deduce del sentido del andén, no se guarda en el bus.
- Motor por **ticks de 10 s**; cada bus está en estación o en tránsito y tarda exactamente la
  duración de su tramo.
- Dos escenarios: **mañana** (05:30, 46 buses) y **tarde** (17:00, 52 buses), más el simulacro
  "Flota 50 %". Semilla 42 por defecto.
- Estructuras nuevas en uso: AVL (esperas), montículo de máximos (alertas y despacho) y árbol de
  segmentos (panorama por sector). Justificación en `explicacion_estructuras.md`.
- 13 endpoints en la API, interfaz web completa y **749 pruebas** (pytest + 5 de humo con Playwright).

## 3. Arquitectura (3 capas; cada capa solo conoce la de abajo)

```
CAPA 1  estructuras/  genéricas, no saben de buses ni pasajeros
        simulador/    Pasajero, Parada, Bus, ruta.py y Simulador (archivo clave: simulador.py)
CAPA 2  api/          FastAPI: solo GET y POST que llaman a un método del Simulador (sin lógica de negocio)
CAPA 3  web/          HTML + CSS + JS plano (módulos ES), Leaflet por CDN, sin React ni compilación
datos/  ruta_fb28.json y la investigación reproducible (datos/investigacion/)
tests/  pytest (capas 1 y 2) y Playwright (capa 3)
legacy/ app.py de Tkinter (Fase 1): se conserva y no se edita
```

Reglas: un único `Simulador` en memoria protegido con un candado; el navegador manda el reloj
con `POST /api/avanzar` (sin WebSockets); la animación es del JS con `requestAnimationFrame`;
texto de la API se escribe con `textContent`; `app.mount("/", ...)` va al final de `api/main.py`.
Se arranca con `fastapi dev`.

**Endpoints** (prefijo `/api/`): `salud`, `estado`, `reporte`, `ruta`, `alertas?limite=N`,
`esperas?minimo=N`, `sector?desde=ID&hasta=ID` (GET); `avanzar`, `pausar`, `reanudar`,
`atender`, `deshacer`, `reiniciar` (POST). La lista exacta está en el docstring de `api/main.py`.

## 4. Quién escribe qué (reglas con la IA)

- `estructuras/` y `simulador/` los implementa el **equipo**; la IA da pistas, analogías,
  pseudocódigo y pruebas, y revisa. Las correcciones solo con visto bueno.
- `simulador/simulador.py` y los endpoints los toca **Nicolás** (con ayuda de la IA).
- La IA puede: configurar el proyecto, la web, pruebas, documentación e integración.
- Trabajar por piezas pequeñas, en español, explicando cada término nuevo.
- Cada cambio hecho con IA se resume en `registro_uso_ia.md`.

## 5. Decisiones de diseño que hay que respetar

1. **Premisas para usar una estructura** (ver `explicacion_estructuras.md` §2): dinamismo,
   relevancia para el operador, un trabajo propio por estructura y no quitar nada de la Fase 1.
2. **Unidades:** dentro del Simulador todo va en ticks; lo que ve el usuario, en minutos. La
   conversión vive en el Simulador, nunca en la API.
3. **Alertas:** `severidad = esperando / capacidad_bus`; saturado si ≥ 1,0; nueva versión si
   cambia ≥ 20 % (subiendo o bajando); invalidación perezosa al extraer.
4. **Punto único de publicación:** un solo método privado actualiza montículo y árbol de
   segmentos juntos, en 5 transiciones (publicar, salir de saturación, despachar, deshacer,
   reiniciar). Nunca en cada tick.
5. **Despacho:** bus expreso y vacío desde el portal con menor tiempo de viaje; luego circula
   normal. "Bus en camino" se deriva de `bus.anden_destino` (una sola fuente de verdad). Tope de
   flota = base + 6 de reserva. Deshacer solo si el expreso va vacío.
6. **Destino del pasajero:** aguas abajo en su mismo sentido; nadie da la vuelta en el bus.

## 6. Datos reales y supuestos

Fuentes F1…F16 en `datos/investigacion/fuentes.md` (con formato para IEEE). Toda cifra se
regenera con `python datos/investigacion/scripts/regenerar_todo.py`.

**Datos (confirmados):** servicio B28/F28 de lunes a sábado; 13 estaciones; coordenadas del
GeoJSON oficial; 24 tramos con tiempos del GTFS (horario programado); demanda por estación y
hora (validaciones TuLlave, agosto 2026); franjas pico 05:30–08:30 y 17:00–20:00; capacidad del
bus biarticulado 250. Hipótesis verificada: en la mañana la demanda fuerte va hacia el norte y en
la tarde se invierte.

**Supuestos del modelo:** 10 s por tick y 20 sorteos de llegada por andén y tick; tasa constante
dentro de la ventana; reparto de la demanda entre rutas según las salidas de buses (S14);
corrección por colados ×1,2191 (S15); 8 % de pasajeros prioritarios; permanencia en estación 0;
retorno de 60 s en el portal; tasa 0 en los andenes de llegada de cada portal (por eso nunca
alertan); umbral de saturación 1,0 y cambio mínimo 20 %; el despacho expreso no es una práctica
oficial de TransMilenio.

**Limitaciones:** tiempos de tramo aproximados (el GTFS reparte por distancia); la demanda no
separa ruta ni sentido y es de un solo mes; la flota base cuenta viajes, no buses físicos;
`demanda.csv`, `tasas_escenarios.csv` y `ruta_fb28.json` son CC BY-SA 4.0; el GTFS completo no se
sube al repositorio.

## 7. Ideas para la siguiente fase (no implementadas)

1. **Más portales, rutas y troncales**, y transbordos (ahí entrarían los **grafos** y el camino
   mínimo). El despacho ya elige el portal con menor tiempo comparando todos.
   - AVL: ampliar la clave a `(id_ruta, espera, id)` o guardar `id_ruta` en el `Pasajero`.
   - Árbol de segmentos: uno por ruta (no tiene "agregar posición").
2. **Incidentes o bloqueos con duración aleatoria:** agenda de eventos con el **montículo de
   mínimos** (ya implementado y probado, sin uso hoy).
3. **Alerta de bus retrasado** frente a su horario (la tupla de alerta puede pasar a
   `(tipo, id_objeto, versión)` sin tocar la cola).
4. Permanencia en estación según la carga; tasas hora a hora (el perfil está en `demanda.csv`).
5. AVL con tamaño de subárbol para contar rangos y percentiles en O(log n).
6. Árbol de segmentos de buses en tránsito por tramo (mide la oferta).
7. Trazado real del corredor en el mapa (hoy son líneas rectas entre estaciones).
8. Árbol B+ para el histórico de viajes (se había dejado como extra).

## 8. Pendientes conocidos

- Algunos comentarios del código citan secciones de documentos que ya no existen
  (`contexto_fase2.md` §3.3.1, §3.5.4, §3.6 y `explicacion_estructuras.md` §2.2). Equivalencias:
  §3.3.1 → sección 2 y punto 6 de §5 de este documento; §3.5.4 y §2.2 → `explicacion_estructuras.md`
  §3.2; §3.6 → `explicacion_estructuras.md` §3.3. Actualizarlos cuando el equipo toque esos archivos.
- Pendiente de la sustentación: documento de entrega con fuentes en formato IEEE y el video
  (se produce en `../video-remotion/`).
