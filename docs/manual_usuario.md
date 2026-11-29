# Manual de usuario — Simulador TransMilenio (ruta B28/F28)

El simulador reproduce la ruta **FB28 de TransMilenio**, Portal Américas ↔ Portal Norte, con sus
13 estaciones reales, en la hora pico de la mañana o de la tarde. El usuario hace de **operador**:
ve dónde se acumula la gente y despacha buses de refuerzo hacia los andenes saturados.

> Las capturas se tomaron con Playwright sobre la interfaz real (semilla 42).

---

## 1. Instalación y arranque

Requisitos: **Python 3.11 o superior**, Git y un navegador moderno. El mapa necesita internet.

```bash
git clone https://github.com/nmorenopa/Simulador-operacion-linea-buses.git
cd Simulador-operacion-linea-buses
python -m venv .venv
```

Activar el entorno virtual (cada vez que se abre una terminal):

| Sistema | Comando |
|---|---|
| Windows – PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows – Git Bash | `source .venv/Scripts/activate` |
| macOS / Linux | `source .venv/bin/activate` |

Instalar, probar y arrancar:

```bash
python -m pip install -r requirements.txt
python -m pytest          # 749 pruebas
fastapi dev
```

Abrir **http://127.0.0.1:8000/**. La documentación interactiva de la API queda en
**http://127.0.0.1:8000/docs**. Para detener el servidor: `Ctrl + C`.

> Si la página no carga, revise que no haya otro `fastapi dev` abierto en otra terminal.

---

## 2. La pantalla

![Pantalla inicial del simulador](img/01_pantalla_inicial.png)

| Zona | Qué muestra |
|---|---|
| **Barra superior** | Reloj del día simulado y todos los controles |
| **Izquierda: Recorrido** | Las 13 estaciones en orden, con el estado de sus dos andenes |
| **Centro: Mapa** | Bogotá con la ruta, los andenes y los buses en movimiento |
| **Derecha: Panel del operador** | Indicadores, alertas, panorama por sector y esperas largas |

Cada panel de la derecha indica qué **estructura de datos** lo alimenta (Montículo, Árbol de
segmentos, AVL).

---

## 3. Controles de la barra superior

![Barra superior con el reloj y los controles](img/02_barra_superior.png)

| Control | Qué hace |
|---|---|
| **☰** (tecla **E**) | Muestra u oculta el recorrido |
| **Mañana / Tarde** | Escenario: pico de la mañana (05:30) o de la tarde (17:00). Reinicia la simulación |
| **Flota 50 %** | Simulacro de colapso: la misma hora pico con la mitad de los buses |
| **▶ / ❚❚** (barra espaciadora) | Reproducir o pausar |
| **Velocidad** | De ×2 a ×16 |
| **+15 min** | Avanza un cuarto de hora de una vez |
| **Deshacer** | Revierte la última acción del operador (por ejemplo, un despacho) |
| **Reiniciar** | Vuelve al inicio del escenario |
| **⛶** (tecla **P**) | Modo presentación: solo el mapa |

Un tick del reloj son 10 segundos simulados. A ×16, una hora de pico pasa en unos 20 segundos.

---

## 4. El mapa

- **Rojo** = buses y carril **B28** (hacia Portal Norte). **Azul** = **F28** (hacia Portal Américas).
- Los **andenes** cambian de color y tamaño según la gente que espera: verde (holgado), ámbar
  (llenándose) y rojo (saturado).
- Al llegar al portal, el bus **cambia de color**: pasa de B28 a F28.
- El **bus expreso** despachado se ve en ámbar, más grande.
- Al pasar el ratón sobre un bus o un andén aparece su información. Rueda del ratón = zoom.

En este ejemplo se activó **Flota 50 %** y se avanzó con **+15 min** cuatro veces, hasta las 06:30.
La troncal Américas colapsa: más de 1.800 personas esperando y tres alertas.

![Simulacro de colapso a las 06:30](img/03_colapso_pantalla.png)

---

## 5. Recorrido (barra izquierda)

<img src="img/04_recorrido.png" alt="Barra de recorrido" width="300">

- Cada estación muestra sus dos andenes (B28 y F28) con la cantidad de personas esperando.
- Colores: **verde** holgado, **ámbar** llenándose, **rojo** saturado y **morado** bus en camino.
- El número de la estación se pone rojo si alguno de sus andenes está saturado.
- "llegada" marca los andenes de fin de recorrido de cada portal: ahí solo se baja la gente.
- **Clic en una estación** abre su ficha (sección 7).

---

## 6. Panel del operador

<img src="img/05_panel_operador.png" alt="Panel del operador" width="380">

### 6.1 Indicadores

Personas esperando en toda la ruta, espera promedio, buses en servicio y **andenes pendientes**
(saturados y sin bus en camino).

### 6.2 Atender ahora (montículo)

- Las **5 alertas más urgentes**, en orden. La primera es la que se atiende.
- Cada una indica estación, sentido, **severidad** (×2,9 = gente para casi 3 buses llenos),
  personas esperando y hace cuánto está saturada.
- Clic en una alerta: el mapa vuela a esa estación.
- **Atender la más urgente** despacha un bus expreso y vacío desde el portal más cercano. Aparece
  un aviso, el andén pasa a "bus en camino" (morado) y la alerta sale de la lista.

![Expreso despachado hacia Portal Américas](img/06_expreso_despachado.png)

Si se presiona **Deshacer** mientras el expreso va vacío, el bus desaparece y la alerta vuelve en
el siguiente tick.

### 6.3 Panorama por sector (árbol de segmentos)

1. Elija el sentido: **B28 · al norte** o **F28 · al sur**.
2. Elija la estación **Desde** y la estación **Hasta**. El sector se resalta en el mapa.
3. El panel muestra cuántos andenes del sector están **pendientes** y cuál es el **más crítico**.

![Panorama por sector](img/07_sector.png)

### 6.4 Esperas largas (AVL)

Mueva el control deslizante (0 a 30 minutos) para ver cuántos pasajeros **ya abordaron tras
esperar N minutos o más**, con barras por estación que separan normales y prioritarios. Responde
en vivo.

<img src="img/08_esperas.png" alt="Panel de esperas largas" width="380">

---

## 7. Ficha de estación

Al hacer clic en una estación (en el mapa o en el recorrido), el mapa vuela hasta ella y se abre
su ficha:

![Ficha de la estación Biblioteca Tintal](img/09_ficha_estacion.png)

- Los dos andenes: personas esperando, cuántas son prioritarias, cuántos "buses llenos" de gente
  hay y su estado.
- La **animación del andén**: puntos grises = pasajeros normales, puntos azules = prioritarios
  (van adelante porque suben primero). Los nuevos llegan caminando al final; cuando entra un bus,
  suben los primeros y bajan los que llegaron a su destino. Si hay más gente de la que cabe
  dibujada, aparece **+N** en rojo.
- Al pie, el dato del AVL: cuántos abordaron ahí y la peor espera registrada.
- Se cierra con **×** o con **Esc**.

---

## 8. Modo presentación

La tecla **P** (o **⛶**) oculta los paneles y deja solo el mapa. Se vuelve con la misma tecla.

![Modo presentación](img/11_modo_presentacion.png)

---

## 9. Recorridos sugeridos

| Para ver… | Pasos |
|---|---|
| La congestión de la troncal Américas | Mañana, velocidad ×16, hasta las 06:30: Banderas se pone roja y aparece la alerta |
| Que atender a tiempo sirve | Atender apenas aparezca la alerta y comparar con una corrida sin atender |
| Un colapso grande | Flota 50 % → +15 min cuatro veces |
| El contraste mañana / tarde | Tarde a ×16: ningún andén se satura, la oferta alcanza |
| El giro en el portal | Zoom a un portal: el bus pasa de rojo a azul |
| Un error del operador | Atender y luego Deshacer |

---

## 10. Versión anterior (Fase 1, Tkinter)

```bash
python -m pip install pillow
python -m legacy.app
```
