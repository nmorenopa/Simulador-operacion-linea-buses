# Manual de usuario: Simulador de operación de TransMilenio

El simulador muestra la **red troncal de TransMilenio** en un mapa real de Bogotá (140 estaciones) y
simula en vivo, con buses y pasajeros, la ruta que usted elija entre 38 en la hora pico. Usted hace
de **operador**:
- ve dónde se acumula la gente;
- recibe las alertas en orden de urgencia;
- despacha buses de refuerzo.

También puede planear un viaje entre dos estaciones cualesquiera de la red.

> Las capturas se tomaron con Playwright sobre la interfaz real, en el pico de la mañana, con la
> semilla 42. Con esa semilla la simulación siempre se repite igual, así que usted verá los mismos
> números si sigue los mismos pasos.

---

## 1. Instalación y arranque

**Requisitos:** Python 3.11 o superior, Git y un navegador moderno (Chrome, Edge o Firefox). El mapa
de fondo necesita conexión a internet.

### 1.1 Primera vez (Windows, consola CMD)

```
git clone https://github.com/nmorenopa/Simulador-operacion-linea-buses.git
cd Simulador-operacion-linea-buses
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Esto crea un **entorno virtual** (`.venv`), es decir, una carpeta con un Python propio del proyecto
para que sus librerías no se mezclen con las del computador. Luego instala lo necesario (FastAPI,
pytest y Playwright).

En macOS o Linux cambian dos líneas: el entorno se crea con `python3 -m venv .venv` y se activa con
`source .venv/bin/activate`.

### 1.2 Cada vez que se quiera usar

Desde la carpeta del proyecto:

```
.venv\Scripts\activate
fastapi dev
```

Abra en el navegador **http://127.0.0.1:8000/**. La documentación interactiva de la API queda en
**http://127.0.0.1:8000/docs**. Para apagar el servidor, presione `Ctrl + C` en la consola.

### 1.3 Pruebas automáticas (opcional)

```
python -m playwright install chromium
python -m pytest
```

La primera línea descarga, una sola vez, el navegador que usan las pruebas de la interfaz. La segunda
corre las **984 pruebas** del proyecto: estructuras, simulador, API y la web en un navegador real.
Tardan cerca de minuto y medio.

---

## 2. La pantalla

![Pantalla general del simulador](img/01_pantalla_general.png)

La pantalla se lee de izquierda a derecha: **qué consultar**, **qué está pasando** y **qué hay que
hacer**.

| Zona | Qué muestra |
|---|---|
| **Barra superior** | El reloj del día simulado y los controles de la simulación |
| **Columna izquierda** | Tres pestañas: **Recorrido** (la ruta simulada), **Viaje** (planificador) y **Alcance** |
| **Centro: el mapa** | La red troncal completa, la ruta simulada con sus buses, el buscador y el selector de troncales |
| **Derecha: panel del operador** | Alertas, indicadores, panorama por sector y esperas largas |

Cada panel de la derecha dice qué **estructura de datos** lo calcula: montículo de máximos, árbol de
segmentos o árbol AVL. El rojo se reserva para lo que exige actuar ya.

---

## 3. Barra superior

![Barra superior con el reloj y los controles](img/02_barra_superior.png)

| Control | Qué hace |
|---|---|
| **☰** (tecla **E**) | Muestra u oculta la columna izquierda |
| **Reloj** | La hora simulada y la franja: pico de la mañana (desde las 05:30) o de la tarde (desde las 17:00) |
| **Mañana / Tarde** | Cambia de franja y reinicia la simulación, con la misma ruta |
| **Flota 50 %** | **Simulacro de colapso:** reinicia con la mitad de los buses. Se pone ámbar mientras está activo |
| **▶ / ❚❚** (barra espaciadora) | Reproducir o pausar |
| **Velocidad** | ×2, ×4, ×8 o ×16. A ×4 pasan 40 segundos simulados por cada segundo real |
| **+15 min** | Avanza un cuarto de hora de una vez, para llegar rápido a la congestión |
| **Deshacer** | Deshace el último despacho de un bus expreso |
| **Reiniciar** | Vuelve al inicio de la franja, con la misma ruta |
| **⛶** (tecla **P**) | Modo presentación: solo el mapa |

Cada tick del reloj equivale a 10 segundos simulados.

---

## 4. El mapa

### 4.1 Qué se ve

- **La red troncal:** las 140 estaciones, con cada troncal en el color de su zona, como en el plano de
  TransMilenio. Donde se unen dos zonas, cada mitad del tramo lleva su color.
- **La ruta simulada:** sus andenes son círculos sobre la troncal, uno por sentido. Su color indica
  el estado:

  | Color | Estado |
  |---|---|
  | Blanco | Holgado |
  | Ámbar | Llenándose |
  | Negro | Saturado: la gente que espera ya llena un bus o más |
  | Violeta | Ya va un bus en camino |

- **Los buses:** rectángulos del color de su servicio que avanzan por la vía. El bus **expreso**
  despachado por el operador es violeta. Al pasar el ratón sobre un bus se ve su servicio y cuánta
  gente lleva.
- **Círculo rojo con pulso:** marca el andén que hay que atender primero.
- **Leyenda:** abajo a la izquierda. Se pliega con un clic en su título.
- La rueda del ratón acerca o aleja el mapa; con zoom se ven los nombres de las estaciones.

### 4.2 Selector de troncales

Arriba a la izquierda hay una ficha por troncal: A Caracas, B AutoNorte, C Suba, D Calle 80, etc. Al
elegir una:
- las demás se aclaran y el mapa vuela hasta ella;
- una nota dice cuántas estaciones tiene y si por ahí corre la simulación en vivo;
- el enlace **"Simular una ruta de aquí"** abre la lista de rutas de esa troncal;
- **"Ver todas las troncales"** vuelve a la vista completa.

![Troncal AutoNorte elegida](img/05_troncal_elegida.png)

### 4.3 Buscador y ficha de una estación de la red

1. Escriba en **"Buscar una estación de la red"**. Aparecen sugerencias mientras escribe; se eligen
   con el ratón o con las flechas y Enter.
2. El mapa vuela a la estación y se abre su **ficha**:
   - su zona y si es portal;
   - **todos los servicios que paran ahí**, como fichas de colores.
3. Toque un servicio y su recorrido completo se resalta en el mapa. Si ese servicio pertenece a una
   ruta que se puede simular, aparece el botón **"Simular la ruta …"**.
4. Dos atajos más:
   - **Viajar desde aquí** abre el planificador con esa estación como salida;
   - **Hasta dónde llego** abre el alcance desde esa estación.
5. La ficha se cierra con **×** o con **Esc**.

![Ficha de Portal Norte con un servicio resaltado](img/06_ficha_red.png)

---

## 5. Columna izquierda

### 5.1 Pestaña Recorrido: la ruta simulada

<img src="img/03_recorrido.png" alt="Pestaña Recorrido" width="300">

- **Arriba:**
  - los códigos de los dos servicios de la ruta (por ejemplo, B28 y F28) y de dónde a dónde va;
  - el botón **Cambiar ruta** (sección 6).
- **Lista de estaciones:**
  - cada estación muestra sus dos andenes, uno por sentido, con cuántas personas esperan, en el color
    de su estado;
  - "llegada" marca el andén donde termina un sentido: ahí solo se baja la gente;
  - la línea vertical va en el color de la troncal de cada estación.
- **Toque una estación** para abrir su ficha con los pasajeros.

**Ficha de una estación de la ruta.**

![Ficha de la estación Banderas](img/04_ficha_estacion.png)

- Los dos andenes con sus cifras: personas esperando, cuántas son prioritarias, cuántos "buses
  llenos" representan y su estado.
- **La animación de la estación:**
  - cada punto es una persona: gris = normal, azul = prioritaria;
  - con la simulación andando se ve llegar a la gente y entrar los buses;
  - **los azules suben primero**.
- Al pie: cuántos pasajeros abordaron ahí en cada sentido y la peor espera registrada.
- Se cierra con **×** o con **Esc**.

### 5.2 Pestaña Viaje: planificador

1. En **Desde** y **Hasta**, escriba dos estaciones de cualquier troncal y elíjalas de las
   sugerencias. El botón **⇅** las invierte. También hay un ejemplo listo: **"Probar de Portal Usme a
   Portal Suba"**.
2. Aparecen dos opciones lado a lado:
   - **Más rápido:** el viaje de menos minutos, calculado con el algoritmo de Dijkstra.
   - **Menos buses:** el viaje con menos transbordos, calculado con BFS.
3. Toque una opción para verla:
   - la columna muestra el **rutero**: dónde sale, qué bus toma, cuántas paradas recorre, dónde cambia
     de bus y dónde llega;
   - en el mapa, el viaje se dibuja por la vía con el color de cada servicio.

Los minutos suman la espera de cada bus (medio intervalo entre buses) y el tiempo de viaje.

![Viaje más rápido de Portal Usme a Portal Suba](img/07_viaje_mas_rapido.png)

En el ejemplo, el viaje más rápido toma **84 minutos con 2 buses** (B72 y luego C30). El de menos buses
toma **93 minutos en un solo bus** (C17): nueve minutos más a cambio de no hacer transbordo.

![Viaje con menos buses](img/08_viaje_menos_buses.png)

Si la salida y la llegada son la misma estación, o si no hay camino, la página lo avisa.

### 5.3 Pestaña Alcance: hasta dónde llego

1. Elija una estación de salida.
2. Mueva el control **"Hasta N paradas"** (de 1 a 10).
3. Aparecen todas las estaciones que quedan a esa cantidad de paradas o menos, agrupadas por
   distancia. En el mapa, cada una lleva su número de paradas.

Desde Portal Norte hay **18 estaciones a 3 paradas o menos**.

![Alcance desde Portal Norte](img/09_alcance.png)

---

## 6. Elegir la ruta que se simula

Al abrir el simulador corre la ruta **B28/F28** (Portal Américas ↔ Portal Norte). Hay tres maneras de
cambiarla:

1. **Cambiar ruta** en la pestaña Recorrido, o la tecla **R**.
2. **"Simular una ruta de aquí"** en el selector de troncales (sección 4.2).
3. **"Simular la ruta …"** en la ficha de una estación de la red (sección 4.3).

El selector muestra las 38 rutas, agrupadas en troncales y rutas fáciles. De cada una muestra sus dos
servicios, de dónde a dónde va y cuántas estaciones tiene. El buscador filtra por código o por
estación, sin importar tildes ni mayúsculas: "usme" encuentra Portal Usme.

![Selector de rutas filtrado por "usme"](img/10_selector_rutas.png)

Al elegir una ruta, la simulación vuelve a empezar en la misma franja, con la flota de esa ruta, y todo
se adapta solo: el mapa, los colores de los buses, la lista de estaciones, la leyenda y los paneles.

![La ruta C17/H17 en vivo](img/11_ruta_c17_h17.png)

---

## 7. Panel del operador

### 7.1 Atender ahora (montículo de máximos)

Cuando un andén se satura, aparece aquí:
- la lista va **de la alerta más urgente a la menos urgente**;
- cada alerta muestra la estación, el servicio, cuánta gente espera, hace cuánto está saturada y su
  **severidad**: ×2,9 quiere decir que hay gente para llenar casi tres buses;
- la primera alerta va en rojo y tiene el pulso en el mapa;
- un clic en una alerta lleva el mapa a esa estación y abre su ficha.

Ejemplo: **Flota 50 %** y luego **+15 min** cuatro veces. A las 06:30 hay 1.857 personas esperando y
tres andenes saturados. El peor es Portal Américas, con ×2,9.

![Simulacro de colapso a las 06:30](img/12_colapso_alertas.png)

**Atender la más urgente:**
1. Despacha un **bus expreso y vacío** desde el portal más cercano en tiempo hacia ese andén.
2. Aparece un aviso, el andén se pone violeta ("bus en camino") y la alerta sale de la lista.
3. Después de recoger a la gente, el expreso sigue el recorrido normal.

![Expreso despachado hacia Portal Américas](img/13_expreso_despachado.png)

**Deshacer** retira el expreso mientras siga vacío, y la alerta vuelve en el siguiente tick. Si ya
subió gente, no se puede deshacer.

### 7.2 Indicadores

<img src="img/14_panel_operador.png" alt="Panel del operador completo" width="380">

Cuatro cifras de toda la ruta:
- personas esperando;
- espera promedio;
- buses en servicio;
- **andenes sin atender**: saturados y sin bus en camino.

### 7.3 Panorama por sector (árbol de segmentos)

1. Elija el sentido (por ejemplo, **B28 hacia Portal Norte**).
2. Elija la estación **Desde** y la estación **Hasta**.
3. El panel dice al instante cuántos andenes de ese tramo están sin atender y cuál es el más crítico.

<img src="img/15_sector.png" alt="Panorama por sector" width="380">

### 7.4 Esperas largas (árbol AVL)

Mueva el control para elegir un umbral de 0 a 30 minutos. El panel muestra:
- cuántos pasajeros **ya abordaron después de esperar ese tiempo o más**;
- los andenes con más casos, separando normales y prioritarios.

Responde en vivo mientras se mueve el control.

<img src="img/16_esperas.png" alt="Esperas largas" width="380">

---

## 8. Modo presentación y atajos

La tecla **P** (o el botón **⛶**) oculta las columnas y deja solo el mapa, ideal para proyectar. Se
vuelve con la misma tecla.

![Modo presentación](img/17_modo_presentacion.png)

| Tecla | Acción |
|---|---|
| Barra espaciadora | Reproducir o pausar |
| **P** | Modo presentación |
| **E** | Mostrar u ocultar la columna izquierda |
| **R** | Elegir la ruta que se simula |
| **Esc** | Cerrar una ficha o el selector de rutas |
| Flechas y Enter | Moverse por las sugerencias de los buscadores y por las pestañas |

Todo se puede usar con el teclado. En pantallas pequeñas, el mapa va arriba y las columnas debajo.

---

## 9. Recorridos sugeridos

Empiece cada uno con **Reiniciar**, en la mañana.

| Para ver… | Pasos |
|---|---|
| Un colapso y cómo se atiende | Flota 50 % → +15 min cuatro veces → Atender la más urgente → Deshacer |
| La congestión normal de la hora pico | ▶ a ×16 hasta las 06:30: Banderas (hacia el norte) se satura y aparece en Atender ahora |
| El contraste entre mañana y tarde | Tarde a ×16 durante una hora: ningún andén se satura, la flota alcanza |
| Que la prioridad funciona | Abrir la ficha de Banderas y ▶ a ×2: los azules suben primero |
| Dos algoritmos, dos respuestas | Viaje → "Probar de Portal Usme a Portal Suba" → comparar Más rápido y Menos buses |
| Cualquier ruta en vivo | Cambiar ruta → escribir "usme" → C17/H17 → ▶ a ×8 |
| Hasta dónde se llega | Buscar Portal Norte → Hasta dónde llego |

---

## 10. Problemas comunes

| Problema | Solución |
|---|---|
| La página no abre | Revise que `fastapi dev` siga corriendo en la consola y que no haya otro abierto en otra consola |
| El mapa sale gris, sin calles | El fondo del mapa viene de internet: revise la conexión |
| `fastapi` no se reconoce como comando | Active el entorno virtual (`.venv\Scripts\activate`) antes de arrancar |
| La simulación se reinició sola | `fastapi dev` reinicia el servidor cada vez que se guarda un archivo del proyecto |

---

## 11. Versión anterior (Fase 1, escritorio)

```
python -m pip install pillow
python -m legacy.app
```
