# 🚌 Simulador de operación de TransMilenio

Tablero de operación de la **red troncal de TransMilenio**: la red completa en un mapa (140
estaciones), cualquiera de sus 38 rutas simulada en vivo con buses y pasajeros, un operador que
atiende las alertas en orden de urgencia y un planificador de viajes. Cada parte del funcionamiento
se resuelve con **estructuras de datos implementadas a mano** por el equipo (colas, pilas, árboles,
montículos y grafos). Proyecto del curso **Estructuras de Datos**.

El motor está en Python; la interfaz es una página web servida por una API en FastAPI.

## Inicio rápido

```bash
py -3.14 -m venv .venv                      # macOS / Linux: python3 -m venv .venv
source .venv/Scripts/activate               # activar (en CMD: .venv\Scripts\activate)
python -m pip install -r requirements.txt
python -m pytest
fastapi dev
```

Luego abrir **http://127.0.0.1:8000/** (y **http://127.0.0.1:8000/docs** para la API).

Paso a paso y uso de la interfaz: **[docs/manual_usuario.md](docs/manual_usuario.md)**.

## Estructura del proyecto

```
estructuras/   Capa 1: estructuras de datos genéricas (pilas, colas, árboles, montículo, grafo…)
simulador/     Capa 1: Pasajero, Parada, Bus, la red troncal y el Simulador (sin web, sin dibujo)
api/           Capa 2: FastAPI. Solo traduce peticiones a llamadas del Simulador
web/           Capa 3: index.html, css/, js/ (lo que ve el navegador)
datos/         Rutas y red troncal en JSON, con la investigación reproducible de los datos
tests/         Pruebas con pytest y Playwright (984)
docs/          Documentación
legacy/        Versión anterior con Tkinter (Fase 1)
```

Cada capa solo conoce la de abajo.

## Documentación

- [Explicación de las estructuras de datos](docs/explicacion_estructuras.md)
- [Manual de usuario](docs/manual_usuario.md)
- [Registro de uso de IA](docs/registro_uso_ia.md)
- [Contexto del proyecto](docs/contexto.md)

## Versión anterior (Tkinter)

```bash
python -m pip install pillow
python -m legacy.app
```

## Equipo

- Pablo José Cárdenas
- Nicolás Moreno Parra
- Santiago Rodríguez Ortega
