# Paleta de Colores de TransMilenio (Señalética y GTFS)

En TransMilenio, los colores de las rutas en los ruteros, mapas y en el campo `route_color` del GTFS no se asignan por cada bus individual, sino **por la letra de la troncal o zona de destino** (más las rutas fáciles).

Aquí tienes la paleta oficial utilizada en la señalética y en los archivos de datos GTFS del sistema:

## Colores por troncal / letra de destino

| Letra | Troncal / Zona de destino | Color visual | Código Hex |
| :--- | :--- | :--- | :--- |
| **A** | Caracas (Centro / Chapinero) | Azul oscuro | `#1F3990` |
| **B** | Autonorte | Verde | `#80BA27` |
| **C** | Suba | Amarillo | `#FCBB1F` |
| **D** | Calle 80 | Morado | `#8264AA` |
| **E** | NQS Central | Café | `#AE6901` |
| **F** | Américas | Rojo | `#DD0615` |
| **G** | NQS Sur | Azul celeste | `#009EDF` |
| **H** | Caracas Sur / Tunal / Usme | Naranja | `#F18401` |
| **J** | Eje Ambiental | Rosa | `#E1A2AD` |
| **K** | Calle 26 | Dorado / Beige | `#D5B07B` |
| **L** | Carrera 10 | Turquesa | `#019A9F` |
| **M** | Carrera 7 | Turquesa | `#019A9F` |

## Servicios especiales y rutas fáciles

* **Rutas Fáciles (1 a 8):** Utilizan fondo **negro** (`#000000`) con texto blanco (`#FFFFFF`) en el rutero tradicional, aunque en algunos mapas esquemáticos aparecen en rojo institucional (`#DD0615`).
* **Servicios circulares o de apoyo (110 a 117):** Suelen usar el color de la troncal de cabecera o el **negro** (`#000000`) de ruta fácil según el sentido de operación.
* **Rutas con doble sentido (ej. B12 - G12):** El color que ves en el rutero del bus corresponde siempre a la **letra de destino** hacia donde viaja en ese momento (si va hacia Portal Norte será `#80BA27`; cuando regresa hacia Portal Sur cambia a `#009EDF`).