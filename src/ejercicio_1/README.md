# Ejercicio 1. Seguimiento de trayectoria con corriente

**Robot:** BlueBoat. **Código:** `src/ejercicio_1/ejercicio_1/solucion.py`.

## Objetivo

El BlueBoat debe recorrer una ruta de seis puntos en mar abierto, siguiendo las rectas que los unen y con el menor error lateral posible. Hay una corriente constante de entre 0,05 y 0,25 m/s cuya intensidad y dirección no conoces.

El barco tiene dos hélices fijas en popa: puede empujar hacia delante y girar, pero no moverse de lado. Además apenas frena lateralmente, así que al girar la proa sigue derrapando varios segundos. Un control de rumbo sin más se sale de la ruta en cada giro.

## Qué recibes y qué mandas

| Topic | Tipo | Contenido |
|---|---|---|
| `/ej1/ruta` | `nav_msgs/Path` | Puntos de la ruta en NED. El primero es el origen |
| `/blueboat/navigator/navigation` | `sura_msgs/Navigator` | Pose en NED y velocidades en ejes del barco, respecto al fondo |
| `/blueboat/controller/body_force/command` | `geometry_msgs/Wrench` | **Salida.** Solo actúan `force.x` (N) y `torque.z` (N·m) |

## Normas

- No puedes usar los controladores de velocidad ni de posición de SURA: el control es tuyo.
- No puedes leer la corriente ni los parámetros del escenario.
- La misma configuración debe servir para cualquier semilla.

## Cómo se mide

El tramo activo cambia al entrar a menos de 1,5 m de su punto final. El evaluador da:

- `puntos_alcanzados`: deben ser los seis.
- `error_lateral_rms_m` y `error_lateral_max_m`: distancia al tramo activo o al anterior, el más cercano.
- `tiempo_s`: desde que el barco arranca hasta el último punto.
- `esfuerzo_medio`: media del valor absoluto de las consignas de las hélices, entre 0 y 1.

**Referencia.** La solución del profesorado, con las semillas 0, 1 y 2, obtiene los seis puntos, un error lateral RMS entre 0,23 y 0,24 m, un máximo entre 0,71 y 0,83 m y un tiempo entre 131 y 165 s.

![Gráfica que genera el evaluador para la semilla 1 con la solución del profesorado.](../../doc/img/ej1.png)

## Cómo ejecutarlo

```bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=1 semilla:=0
ros2 run uji_evaluador grabar --ejercicio 1 --bag entregas/ej1_semilla0
ros2 run ejercicio_1 solucion
ros2 run uji_evaluador evaluar --ejercicio 1 --semilla 0 --bag entregas/ej1_semilla0
```

Las tres primeras órdenes van en terminales distintas.

## Para el artículo

Compara al menos dos leyes de guiado o de control con las mismas semillas. Muestra cómo cambia el error con la intensidad de la corriente (edita una copia de `ejercicios.yaml` y pásala con `config:=`) y discute el compromiso entre error, tiempo y esfuerzo.

## Preguntas para la defensa

- ¿Qué parte de tu controlador compensa la corriente? ¿Qué pasa si la quitas?
- ¿Qué cambiarías si la corriente variase con el tiempo?
