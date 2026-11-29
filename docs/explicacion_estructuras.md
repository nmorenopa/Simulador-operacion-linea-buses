# Explicación de las estructuras de datos

Simulador de la ruta **FB28 de TransMilenio** (Portal Américas ↔ Portal Norte). Todas las
estructuras están implementadas a mano por el equipo en `estructuras/`, sin librerías que las
sustituyan (`heapq`, `bisect`, etc.). `estructuras/` no sabe nada de buses ni de pasajeros: el
dominio vive en `simulador/`, que las usa.

- **Sección 1:** las estructuras lineales de la Fase 1 y cómo siguen trabajando en la Fase 2.
- **Sección 2:** las premisas con las que el equipo decidió dónde usar cada estructura nueva.
- **Sección 3:** las tres estructuras nuevas (AVL, montículo y árbol de segmentos).

---

## 1. Estructuras de la Fase 1 y su uso en la Fase 2

En la Fase 1 el simulador era una línea circular de 8 paradas en Tkinter. En la Fase 2 la ruta
es real (13 estaciones, 26 andenes) y **ninguna estructura de la Fase 1 se quitó**: todas
siguen haciendo su trabajo, ahora a mayor escala.

### 1.1 Nodo

- **Idea:** una cajita con un dato y una referencia al siguiente nodo.
- **Uso:** es la pieza con la que se construyen la `Pila` y la `Cola` (listas enlazadas).
- **Por qué:** permite crecer sin reservar espacio de antemano: agregar o quitar en un extremo
  es O(1).

### 1.2 Arreglo dinámico

- **Idea:** elementos en posiciones consecutivas (0, 1, 2…) con acceso por índice en O(1), que
  crece solo cuando se llena.
- **Funcionamiento:** al llenarse crea un arreglo **1,618 veces más grande** (número áureo) y
  copia todo. Copiar cuesta O(n), pero pasa tan pocas veces que agregar sale **O(1) amortizado**.
  `bajar_en` recorre el arreglo **al revés** para que, al quitar a alguien, los demás no se
  corran y nadie quede sin revisar.
- **Analogía:** los asientos de un bus; en cada parada se levanta *cualquiera*, no solo el
  primero ni el último.
- **Uso en la Fase 1:** pasajeros a bordo, la flota, las paradas y las series de estadísticas.
- **Uso en la Fase 2 (se multiplicó):**
  - pasajeros a bordo de cada bus (ahora con capacidad real de 250);
  - la flota (46 buses en la mañana, hasta 52 con la reserva) y los 26 andenes;
  - la **tabla de tramos**: la posición *i* guarda cuántos ticks dura el tramo que sale del andén *i*;
  - las fichas de alerta de cada andén (versión, última severidad publicada, tick de detección);
  - por dentro del **montículo** y del **árbol de segmentos**, que guardan sus datos en un
    `ArregloDinamico`;
  - los resultados del AVL (`rango` y `en_orden` devuelven un `ArregloDinamico`).

  Regla del equipo: dentro de la capa 1 solo se usan estructuras propias; las listas de Python
  solo aparecen para entregar datos a la API.

### 1.3 Pila (LIFO)

- **Idea:** *Last In, First Out*: el último en entrar es el primero en salir.
- **Analogía:** una pila de platos.
- **Uso en la Fase 1:** historial del operador para **deshacer** (agregar bus, pausar).
- **Uso en la Fase 2:** el mismo historial, ahora con la acción **despachar un bus expreso**.
  Deshacer saca la última acción; si el expreso todavía va vacío se retira y el andén vuelve a
  alertar. Si ya subió gente, se rechaza y la acción se queda en la pila.

### 1.4 Cola (FIFO)

- **Idea:** *First In, First Out*: se agrega por el final y se saca por el frente.
- **Analogía:** la fila de un banco.
- **Uso (Fase 1 y 2):** cada nivel de la cola con prioridad es una `Cola`, así que dentro de un
  mismo nivel los pasajeros suben **por orden de llegada**.

### 1.5 Cola con prioridad (arreglo de colas)

- **Idea:** una `Cola` por nivel de prioridad; sale primero el del nivel más alto y, entre
  iguales, el que llegó antes.
- **Analogía:** la fila preferencial.
- **Uso (Fase 1 y 2):** la fila de cada andén, con **2 niveles fijos**: prioritario y normal. Si
  no caben todos en el bus, los que sobran se quedan en la fila. En la Fase 2 la probabilidad de
  pasajero prioritario pasó a 8 %, con fuente.
- **Por qué no un montículo aquí:** con pocos niveles fijos, un arreglo de colas es más simple y
  atiende en tiempo constante. El montículo se reservó para las alertas, donde la prioridad es
  continua (ver 3.2).

### 1.6 Cola circular

- **Idea:** una cola cuyo final se conecta con el inicio: avanzar es **rotar**.
- **Uso en la Fase 1:** la ruta de cada bus, A → B → C → A…
- **Uso en la Fase 2:** la ruta del FB28 se sigue modelando como un ciclo de **26 andenes**: los
  13 de ida (B28, hacia Portal Norte) y los 13 de vuelta (F28, hacia Portal Américas). Cada bus
  tiene su propia `ColaCircular` y rota cada vez que **llega** a un andén. La letra B o F no se
  guarda en el bus: se deduce del sentido del andén donde está, así que el bus "cambia de letra"
  solo al pasar por el portal.

```
 posición:  0 ............ 12 | 13 ............ 25
 andén:    P.Américas → P.Norte | P.Norte → P.Américas
 sentido:  B28 (al norte)       | F28 (al sur)        → y vuelve a empezar
```

---

## 2. Premisas para elegir cada estructura nueva

El equipo no metió las estructuras nuevas "porque sí". Cada uso tuvo que pasar estas premisas:

1. **Dinamismo.** Una estructura avanzada **no** conviene si la colección es pequeña o
   estática: ahí un arreglo ordenado, un contador o un hash rinden igual o mejor. Conviene
   cuando los datos **cambian durante la simulación** y hay que consultarlos muchas veces.
2. **Relevancia.** De nada sirve acelerar una consulta que no aporta al objetivo del simulador:
   **apoyar decisiones logísticas del operador ante colapsos en hora pico**.
3. **Premisa propia de cada estructura:**
   - **AVL:** el conjunto crece durante la ejecución y hay que mantener el orden para búsquedas
     o rangos que el operador elige en el momento.
   - **Montículo:** las prioridades son amplias, continuas o calculadas en ejecución (si fueran
     pocas y fijas bastaría un arreglo de colas).
   - **Árbol de segmentos:** hay una secuencia indexada, una operación **asociativa** de resumen
     y los datos cambian poco por tick, con consultas de rangos arbitrarios.
4. **No quitar nada de la Fase 1** y que **cada estructura tenga un trabajo propio**.

**Honestidad sobre la escala:** con unas decenas de andenes, recorrer una lista también sería
rápido. El argumento es de **diseño y escala**: el costo de estas estructuras no crece
linealmente si la red se amplía (más rutas y troncales en la siguiente fase).

---

## 3. Estructuras nuevas de la Fase 2

Las tres responden a preguntas distintas del operador y se conectan en un solo punto (3.3 e):

| Estructura | Pregunta que responde | En la interfaz |
|---|---|---|
| AVL | ¿Quiénes esperaron N minutos o más, y en qué andén? | Panel "Esperas largas" |
| Montículo de máximos | ¿Qué andén atiendo primero? | Panel "Atender ahora" |
| Árbol de segmentos | ¿Cómo está este sector: cuántos pendientes y cuál es el peor? | Panel "Panorama por sector" |

### 3.1 Árbol AVL: índice de esperas de los pasajeros que ya abordaron

**Idea.** Un árbol binario de búsqueda (menores a la izquierda, mayores a la derecha) que **se
reequilibra solo**: en cada nodo, la altura de sus dos lados difiere a lo más en 1, y si una
inserción lo desbalancea, una **rotación** lo arregla. Su altura es siempre O(log n).
*Analogía:* un archivador que se reacomoda solo; cada carpeta entra directo en su lugar y siempre
se puede pedir "desde la etiqueta X hasta la Y".

**Qué guarda.** Cada pasajero que **aborda** se inserta con la clave
`(tiempo_espera, id_pasajero)` y como valor la **referencia** al `Pasajero` (origen, destino,
prioridad, horas). El `id` hace la clave única: sin él, dos pasajeros con la misma espera
chocarían y el segundo reemplazaría al primero. Python compara tuplas posición por posición, así
que `(5, 12) < (5, 40) < (6, 3)`.

**Por qué un AVL.**
- Un **arreglo ordenado** obligaría a correr elementos en cada inserción, O(n), porque las
  esperas llegan desordenadas.
- Un **hash** encuentra una clave exacta, pero no responde rangos ("entre 15 y 30 minutos").
- Un **contador** responde preguntas fijas, pero no dice *quiénes* ni *dónde*, ni sirve para un
  umbral que el operador elige en el momento.
- El AVL inserta en O(log n) sin reordenar todo y devuelve los registros de cualquier rango.

**Operaciones** (n = pasajeros que abordaron, k = registros devueltos):

- registrar a quien aborda: `insertar`, O(log n);
- ¿quiénes esperaron N minutos o más?: `rango`, O(log n + k);
- peor espera: `maximo()`, O(log n).

**En el simulador.** `consultar_esperas(minimo)` recibe minutos, los convierte a ticks
(1 tick = 10 s) con un techo hecho solo con enteros y devuelve un resumen por andén y prioridad.
En la web, el control deslizante de "Esperas largas" llama a `GET /api/esperas?minimo=N`.

**Frase para la defensa:** *"Un contador responde preguntas fijas. El AVL mantiene ordenados los
registros de los pasajeros que ya abordaron y permite responder, con cualquier umbral, quiénes
esperaron más y dónde, insertando en O(log n)."*

**Limitaciones.** Solo están los que ya abordaron (una fila sin bus no aparece hasta que suben);
contar un rango cuesta O(log n + k) porque arma la lista; el AVL del equipo no tiene `eliminar`.

### 3.2 Montículo de máximos: cola de atención del operador

**Idea.** Un árbol binario casi completo guardado en un arreglo (padre en `(i-1)//2`, hijos en
`2i+1` y `2i+2`). En uno de **máximos** cada padre es mayor o igual que sus hijos, así que la
**raíz es siempre el mayor**. No ordena todo: solo garantiza quién va arriba.
*Analogía:* el *triage* de urgencias atiende primero al más grave, no al que llegó primero.

**Qué guarda.** Alertas de **saturación de andén**, con la tupla
`(severidad, -tick_deteccion, -secuencia, (id_andén, versión))`:

- `severidad = esperando / capacidad_bus` (×1,5 = gente para 1,5 buses llenos); un andén se
  satura cuando llega a 1,0;
- entre iguales gana la alerta más antigua (`-tick_deteccion`);
- `-secuencia` es un desempate único y reproducible con la semilla.

**Por qué un montículo.** La severidad es **continua y se calcula en ejecución**: no hay niveles
fijos, así que la `ColaPrioridad` de la Fase 1 no sirve aquí (por eso conviven: `ColaPrioridad`
para pasajeros con 2 niveles, montículo para alertas). Un arreglo ordenado costaría O(n) por
inserción. El montículo da la más urgente en O(1) e inserta o extrae en O(log n).

**Invalidación perezosa.** El montículo no puede modificar un elemento del medio. Cuando la
severidad de un andén cambia un 20 % o más, se publica una alerta nueva (versión + 1) y la vieja
se **descarta cuando llega a la raíz**: si su versión no es la actual, si el andén ya no está
saturado o si ya tiene un bus en camino.

**Atender.** `POST /api/atender` saca la primera alerta válida y **despacha un bus expreso y
vacío** desde el portal más cercano en tiempo. `GET /api/alertas?limite=5` muestra las 5 más
urgentes: las extrae y vuelve a insertar las mismas tuplas.

**Frase para la defensa:** *"La `ColaPrioridad` sirve cuando las prioridades son pocas y fijas.
La severidad de un andén es un número continuo que cambia en cada tick; el montículo nos da en
O(1) el andén más crítico y registra cada alerta nueva en O(log n)."*

**Limitaciones.** Las alertas obsoletas ocupan espacio hasta que se extraen; el orden refleja la
severidad publicada (error acotado al 20 %); el montículo de mínimos está implementado y probado
pero sin uso en esta fase (se reserva para una agenda de eventos).

### 3.3 Árbol de segmentos: panorama de alertas por sector

> Un **tramo** es el trayecto entre dos andenes consecutivos; un **sector** es un rango de
> andenes que el operador elige en el momento.

**(a) Idea.** Un árbol binario donde cada hoja es una posición y cada nodo guarda el **resumen**
de las hojas que tiene debajo. Para consultar un rango se combinan unos pocos nodos que lo cubren
exactamente. *Analogía:* un torneo por llaves; para saber el mejor entre los jugadores 5 y 12
basta juntar las dos o tres llaves que los cubren, sin repetir todos los partidos.

**(b) Qué guarda.** Las 26 posiciones de la ruta (B28 en la primera mitad, F28 en la segunda).
La hoja del andén *i* es `(severidad, i, pendiente)`: la severidad de su alerta vigente y 1 si
está **pendiente** (saturado y sin bus en camino), o `(0.0, i, 0)` si no.
`combinar(a, b)`: gana la severidad mayor (en empate, el índice menor) y los pendientes se
**suman**. Es **asociativa** (elegir el mejor y sumar no dependen de cómo se agrupe), y el neutro
`(-inf, inf, 0)` no altera nada.

**(c) Por qué un árbol de segmentos.**
- Recorrer el sector cuesta O(k); el árbol, O(log n).
- Un contador por zona solo sirve para zonas **fijas**; el operador elige el sector en el momento.
- Las sumas acumuladas no dan el máximo y cada cambio obliga a recalcular O(n).
- Se descartó guardar "pasajeros esperando por andén": casi todas las hojas cambiarían en cada
  tick y el árbol no ahorraría nada. Con las alertas, **solo cambian unas pocas hojas por tick**.

**(d) Operaciones:** panorama de un sector `consultar(desde, hasta)` en O(log n); total de la
ruta `consultar_todo()` en O(1); cambiar una hoja `actualizar` en O(log n). En la web:
`GET /api/sector?desde=ID&hasta=ID`.

**(e) Un solo punto de publicación.** El árbol es una copia derivada del montículo. Para que nunca
se contradigan, un único método del `Simulador` actualiza los dos juntos, y solo en 5 momentos:
se publica una alerta, el andén sale de saturación, se despacha un bus, se deshace un despacho y
se reinicia la simulación.

**Frase para la defensa:** *"El montículo dice qué atender primero en toda la ruta; el árbol de
segmentos da el panorama de cualquier sector que el operador elija, cuántos andenes están
pendientes y cuál es el peor, en O(log n)."*

**Limitaciones.** Usa la severidad publicada, no el conteo exacto; para sectores fijos bastaría un
contador; agregar andenes exige reconstruirlo (no tiene "agregar posición").

---

## 4. Resumen de complejidades

| Estructura | Operación principal | Complejidad |
|---|---|---|
| Arreglo dinámico | agregar al final / acceso por índice | O(1) amortizado / O(1) |
| Pila, Cola | apilar-desapilar / encolar-desencolar | O(1) |
| Cola con prioridad | encolar / desencolar (2 niveles) | O(1) |
| Cola circular | rotar al siguiente andén | O(1) |
| AVL | insertar / rango / máximo | O(log n) / O(log n + k) / O(log n) |
| Montículo | ver raíz / insertar / extraer | O(1) / O(log n) / O(log n) |
| Árbol de segmentos | consultar rango / actualizar / total | O(log n) / O(log n) / O(1) |
