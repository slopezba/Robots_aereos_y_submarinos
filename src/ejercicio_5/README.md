# Ejercicio 5. Cooperación con comunicación degradada

**Robot:** BlueBoat y BlueROV2. **Código:** `src/ejercicio_5/ejercicio_5/solucion.py`.

## Objetivo

El BlueBoat navega siguiendo una ruta que no conoces. El BlueROV2 debe mantenerse **2 m por detrás del barco y a 3 m de profundidad**, como si inspeccionara a su estela.

El único enlace entre los dos es acústico. Llega un mensaje cada 1 a 3 s, con un retardo de 0,5 a 2 s, se pierde entre el 10 % y el 40 % de los mensajes y la posición tiene ruido. Hay corriente de hasta 0,12 m/s.

## Qué recibes y qué mandas

| Topic | Tipo | Contenido |
|---|---|---|
| `/ej5/enlace/blueboat` | `nav_msgs/Odometry` | Pose del barco en NED y velocidad en ejes del barco. `header.stamp` es el instante de la **medida** |
| `/bluerov/navigator/navigation` | `sura_msgs/Navigator` | Navegación del propio BlueROV2 |
| `/bluerov/controller/arbitrator/velocity` | `sura_msgs/SuraVelocityCommand` | **Salida.** Velocidad en ejes del robot y giro |

«Detrás» se mide en ejes del barco: el punto objetivo gira con él. Ten en cuenta que `body_velocity` no alcanza la velocidad pedida: el rozamiento del agua deja un error permanente que tendrás que medir y compensar.

## Normas

- No puedes suscribirte a ningún topic `/blueboat/*`: solo existe el enlace acústico.
- No puedes leer la ruta del barco ni los parámetros del escenario.

El barco sale cuando llamas al servicio:

```bash
ros2 service call /ej5/empezar std_srvs/srv/Trigger
```

## Cómo se mide

Desde 30 s después de que el barco arranque hasta que termina su ruta:

- `error_horizontal_rms_m` y `error_horizontal_max_m`: distancia al punto objetivo.
- `error_profundidad_rms_m`.
- `tiempo_en_formacion`: fracción del tiempo a menos de 1,5 m del objetivo.

**Referencia.** La solución del profesorado, con las semillas 0 y 1, obtiene un error horizontal RMS entre 0,65 y 0,74 m, un máximo entre 1,83 y 2,98 m y un tiempo en formación entre 0,92 y 0,96.

![Trayectorias y error de la semilla 0 con la solución del profesorado.](../../doc/img/ej5.png)

## Cómo ejecutarlo

```bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=5 semilla:=0
ros2 run uji_evaluador grabar --ejercicio 5 --bag entregas/ej5_semilla0
ros2 run ejercicio_5 solucion
ros2 run uji_evaluador evaluar --ejercicio 5 --semilla 0 --bag entregas/ej5_semilla0
```

Las tres primeras órdenes van en terminales distintas. Con tu nodo ya en marcha, llama a `/ej5/empezar`.

## Para el artículo

Compara seguir el último mensaje recibido con predecir la posición actual del barco. Dibuja el error frente al retardo y frente a la pérdida de mensajes, cambiando esos valores en una copia de `ejercicios.yaml`.

## Preguntas para la defensa

- ¿Qué hace tu robot si el enlace se corta 30 s?
- ¿En qué momento de la ruta aparece el error máximo? ¿Por qué?
