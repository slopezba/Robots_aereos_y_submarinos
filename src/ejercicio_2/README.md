# Ejercicio 2. Aproximación visual robusta

**Robot:** BlueROV2. **Código:** `src/ejercicio_2/ejercicio_2/solucion.py`.

## Objetivo

El BlueROV2 aparece en un tanque, a varios metros de una pared con un marcador ArUco y con un rumbo cualquiera. Debe encontrar el marcador, acercarse y mantener la **cámara frontal a 1,0 m del marcador, centrada y perpendicular a él**, durante al menos 30 s.

Hay corriente de hasta 0,12 m/s, la imagen tiene ruido y poco contraste (el detector con sus valores por defecto no siempre basta), y la cámara se apaga entre 1 y 3 s cada cierto tiempo. El robot no puede perderse durante los apagones.

El marcador es del diccionario `DICT_4X4_50`, con ID 20 y 0,5 m de lado (cuadrado negro). En el fondo hay otros marcadores que no debes confundir con él.

## Qué recibes y qué mandas

| Topic | Tipo | Contenido |
|---|---|---|
| `/ej2/camara/image_raw` | `sensor_msgs/Image` | Cámara frontal degradada |
| `/ej2/camara/camera_info` | `sensor_msgs/CameraInfo` | Calibración, sin distorsión |
| `/bluerov/navigator/navigation` | `sura_msgs/Navigator` | **Solo** `rpy` y `position.position.z` |
| `/bluerov/controller/arbitrator/wrench` | `sura_msgs/SuraWrenchCommand` | **Salida.** Fuerza horizontal en ejes del robot (N) |
| `/bluerov/controller/depth_hold/set_point` | `sura_msgs/AuvControllerSetPoint` | **Salida.** Profundidad (m) y rumbo (rad) deseados |

`depth_hold` mantiene profundidad, rumbo y estabilidad. La cámara está 0,18 m por delante del centro del robot y 0,03 m por encima.

## Normas

- Del navegador solo puedes usar alabeo, cabeceo, rumbo y profundidad, que es lo que darían una IMU y un sensor de presión. No puedes usar `x`, `y` ni las velocidades.
- No puedes suscribirte a las cámaras ni a la odometría del simulador (`/bluerov/stonefish/*`).

## Cómo se mide

El robot está en el objetivo cuando la cámara está a menos de 0,3 m del punto deseado y el rumbo a menos de 10°. El evaluador da:

- `tiempo_hasta_objetivo_s`: primera vez que llega.
- `error_posicion_final_rms_m` y `error_rumbo_final_rms_deg`: en los últimos 30 s de la grabación.
- `permanencia_final`: fracción de esos 30 s dentro del objetivo.

Deja que el robot se estabilice y grábalo al menos 30 s más antes de parar la grabación.

**Referencia.** La solución del profesorado, con las semillas 0, 1 y 2, obtiene un tiempo hasta el objetivo entre 44 y 52 s, un error final de posición entre 0,05 y 0,13 m y de rumbo entre 0,3 y 1,1°, con una permanencia de 1,0. Medido con la cámara calculada con OpenCV (`grafico:=false`).

![El BlueROV2 en el tanque. Al fondo, en la pared, el marcador que debe encontrar.](../../doc/img/ej2.jpg)

## Cómo ejecutarlo

```bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=2 semilla:=0
ros2 run uji_evaluador grabar --ejercicio 2 --bag entregas/ej2_semilla0
ros2 run ejercicio_2 solucion
ros2 run uji_evaluador evaluar --ejercicio 2 --semilla 0 --bag entregas/ej2_semilla0
```

Las tres primeras órdenes van en terminales distintas.

## Para el artículo

Compara tu solución con y sin predicción durante los apagones. Muestra el error de posición frente al tiempo marcando los apagones y estudia hasta qué duración aguanta.

## Preguntas para la defensa

- ¿Cómo distingues la corriente de un error de medida?
- ¿Por qué la orientación de un marcador visto de frente es ambigua? ¿Cómo lo tratas?
