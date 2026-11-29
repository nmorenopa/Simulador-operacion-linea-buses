# La interfaz del simulador: qué puede mostrar (guía para las demos del video)

> Lista, sin detalles técnicos, de todo lo que la interfaz web enseña y de cómo
> aprovecharlo frente a la cámara. Se abre con `fastapi dev` en `http://127.0.0.1:8000`.

---

## 1. La pantalla de un vistazo

| Zona | Qué muestra |
|---|---|
| **Barra superior** | Logo, nombre de la ruta, **reloj del día simulado** en grande y todos los controles |
| **Izquierda: Recorrido** | Las 13 estaciones en orden, con el estado de cada andén |
| **Centro: Mapa** | Bogotá real con la ruta, los andenes y los buses moviéndose |
| **Derecha: Panel del operador** | Indicadores, "Atender ahora", panorama por sector y esperas largas |

Cada panel lleva una etiqueta con la **estructura de datos** que lo alimenta
(Montículo, Árbol de segmentos, AVL). Así el video conecta lo visual con la materia.

---

## 2. El mapa

- **Ruta real** Portal Américas ↔ Portal Norte sobre el mapa de Bogotá, con zoom libre.
- **Dos carriles**: rojo para el **B28** (hacia el norte) y azul para el **F28** (hacia el sur).
- **Nombres de estación** que aparecen al acercarse. Los portales se ven siempre.
- **Andenes que cambian de color y tamaño** según la gente que espera: verde (holgado),
  ámbar (llenándose) y rojo (saturado). Un andén con alerta lleva borde oscuro.
- **Buses con forma de bus** que se deslizan entre estaciones a su ritmo real. Algunos
  arrancan a mitad de camino, como en la operación de verdad.
- **El bus cambia de color al dar la vuelta en el portal**: pasa de B28 a F28.
- **El expreso despachado** se ve en ámbar, más grande y con un halo que late.
- Al **pasar el ratón** sobre un bus o un andén aparece su información (pasajeros a bordo,
  personas esperando).
- **Leyenda** fija en la esquina.

---

## 3. El reloj y los controles

| Control | Para qué sirve en la demo |
|---|---|
| **Mañana / Tarde** | Cambia de escenario: pico de la mañana (05:30) o de la tarde (17:00) |
| **Flota 50 %** | **Simulacro de colapso**: la misma hora pico con la mitad de los buses |
| **▶ / ❚❚** | Reproducir o pausar (también con la **barra espaciadora**) |
| **Velocidad ×2 a ×16** | Ver el detalle o llegar rápido al pico |
| **+15 min** | Salta un cuarto de hora de una vez |
| **Deshacer** | Revierte la última acción del operador (por ejemplo, un despacho) |
| **Reiniciar** | Vuelve al inicio del escenario |
| **⛶ (tecla P)** | **Modo presentación**: solo el mapa a pantalla completa |
| **☰ (tecla E)** | Muestra u oculta el recorrido |

Un tick son 10 segundos simulados. A ×16, una hora de pico pasa en unos 20 segundos.

---

## 4. Recorrido (barra izquierda)

- Las 13 estaciones unidas por una línea, como el mapa de ruta de una estación real.
- Cada estación muestra **sus dos andenes** (B28 y F28) en una pastilla de color con la
  cantidad de personas esperando.
- Estados: **holgado**, **llenándose**, **saturado** y **bus en camino** (morado, cuando
  ya se despachó un expreso hacia ese andén).
- El número de la estación se pone **rojo** si alguno de sus andenes está saturado.
- Los andenes de llegada de los portales dicen **"llegada"**: ahí solo se baja la gente.
- **Clic en una estación** = abre su ficha.

---

## 5. Ficha de estación (el detalle más vistoso)

Al hacer clic en una estación, en el mapa o en el recorrido:

1. **El mapa vuela hasta ella**, como en Google Maps, y un anillo que late la marca.
2. Se abre la **ficha** con los dos andenes: personas esperando, cuántas son prioritarias,
   cuántos "buses llenos" de gente hay y su estado.
3. **Animación de la estación**, con los colores de la primera entrega:
   - **puntos grises** = pasajeros normales; **puntos azules** = prioritarios;
   - la cola tiene a los **prioritarios adelante**, porque suben primero;
   - los pasajeros nuevos **llegan caminando** al final de la cola;
   - cuando **llega un bus**, entra al andén, **los primeros de la cola suben** por la
     puerta y **los que bajan salen** y se desvanecen;
   - si hay más gente de la que cabe dibujada, aparece **"+N"** en rojo.
4. Al pie: **cuántos han abordado ahí y la peor espera registrada** (dato del AVL).
5. Se cierra con **×** o con **Esc**.

---

## 6. Panel del operador (derecha)

### Indicadores
Personas esperando en toda la ruta, espera promedio, buses en servicio y
**andenes pendientes** (saturados y sin bus en camino).

### Atender ahora (montículo)
- Las **5 alertas más urgentes**, ordenadas. La primera, resaltada, es la que se atiende.
- Cada alerta: estación, sentido, **severidad** (×1,5 = gente para 1,5 buses llenos),
  personas esperando y **hace cuánto está saturada**.
- **Clic en una alerta** = el mapa vuela a esa estación.
- **"Atender la más urgente"** despacha un expreso desde el portal más cercano. Aparece un
  aviso, el bus ámbar sale en el mapa y el andén pasa a "bus en camino".
- **Deshacer** quita el expreso si todavía va vacío.

### Panorama por sector (árbol de segmentos)
- Se eligen un **sentido** y **dos estaciones**. El tramo se **resalta en ámbar** en el mapa.
- Muestra **cuántos andenes están pendientes** en ese sector y **cuál es el más crítico**.

### Esperas largas (AVL)
- **Control deslizante** de 0 a 30 minutos: "esperaron N minutos o más".
- Total de pasajeros que cumplen esa condición y **barras por estación**, separando
  normales y prioritarios.
- Responde en vivo al mover el control.

---

## 7. Historias que la interfaz cuenta bien

| Historia | Cómo mostrarla |
|---|---|
| **La congestión de la troncal Américas aparece sola** | Mañana, ×16, hasta las 06:30: Banderas se pone roja y salta la alerta |
| **Las tres estructuras ven el mismo problema** | En el pico: el montículo, el sector y las esperas señalan la misma estación |
| **Atender a tiempo sirve** | Atender apenas aparece la alerta: el pico de Banderas baja de 472 a unas 330 personas |
| **Colapso grande** | Flota 50 % → +15 min ×4 → 06:30: 1.800+ esperando, tres estaciones en rojo y varias alertas |
| **El detalle humano** | En el colapso, clic en Biblioteca Tintal y reproducir a ×2: la cola enorme, el "+N" y la gente subiendo al bus |
| **Contraste mañana y tarde** | Tarde a ×16: ningún andén se satura; la oferta alcanza |
| **El giro en el portal** | Acercar el zoom a un portal: el bus cambia de rojo a azul al dar la vuelta |
| **El operador se equivoca** | Atender y luego Deshacer: el expreso desaparece y la alerta vuelve al siguiente tick |

---

## 8. Consejos para grabar

- **La ventana del navegador debe estar al frente.** Si otra ventana la tapa, Chrome casi
  deja de dibujar y la animación se ve congelada.
- Grabar a pantalla completa (F11) y usar el **modo presentación (P)** en las tomas de mapa.
- Para llegar rápido al momento interesante: **+15 min** y luego **×2** o **×4** para que
  el movimiento se aprecie.
- La **barra espaciadora** pausa y reanuda sin mover el ratón.
- Si algo no carga, revisar que no haya otro `fastapi dev` abierto en otra terminal.
