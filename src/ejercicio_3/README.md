# Ejercicio 3. Localización sin posición externa

**Robot:** BlueROV2. **Código:** `src/ejercicio_3/ejercicio_3/solucion.py`.

## Objetivo

El BlueROV2 recorre el tanque solo. Tu nodo no lo controla: debe **estimar su posición, su profundidad y su rumbo**, con una covarianza realista, usando solo sensores imperfectos.

- La IMU mide velocidad de giro con ruido y un sesgo constante desconocido, y da alabeo y cabeceo, pero no rumbo.
- El DVL mide velocidad con ruido, un error de escala desconocido y valores atípicos, y deja de medir durante 20 s.
- El sensor de presión da la profundidad con ruido.
- La cámara inferior ve el fondo durante 8 s y luego nada durante 15 a 25 s. En el fondo hay nueve marcadores ArUco de posición conocida.

## Qué recibes y qué publicas

| Topic | Tipo | Contenido |
|---|---|---|
| `/ej3/imu` | `sensor_msgs/Imu` | 50 Hz. El rumbo de `orientation` es siempre 0: no lo uses |
| `/ej3/dvl` | `geometry_msgs/TwistWithCovarianceStamped` | 5 Hz, en ejes del robot |
| `/ej3/presion` | `sensor_msgs/FluidPressure` | 10 Hz, presión relativa a la superficie |
| `/ej3/camara/image_raw`, `/ej3/camara/camera_info` | `sensor_msgs/Image`, `CameraInfo` | Hasta 2 Hz |
| `/ej3/odometria` | `nav_msgs/Odometry` | **Salida.** Pose en NED con covarianza |

El mapa está en `uji_escenarios.escenario.MAPA_ARUCO` (ID → posición NED del centro). Los marcadores son `DICT_4X4_50` y su cuadrado negro mide **0,375 m** de lado; la placa completa mide 0,5 m. Todos están orientados igual: su eje X (de la esquina superior izquierda a la superior derecha) apunta hacia −Y de NED.

La cámara mira hacia abajo. La parte superior de la imagen corresponde a proa y la derecha, a estribor. Está 0,006 m a proa, 0,13 m a babor y 0,143 m por debajo del centro del robot.

## Normas

- Solo puedes suscribirte a los topics `/ej3/*`. Todo lo que venga de `/bluerov/*` es la solución.
- No conoces la posición inicial: tienes que obtenerla de los marcadores.

El recorrido empieza cuando llamas al servicio:

```bash
ros2 service call /ej3/empezar std_srvs/srv/Trigger
```

## Cómo se mide

El evaluador compara `/ej3/odometria` con la posición real, a partir de 10 s después de tu primer mensaje:

- `error_horizontal_rms_m`, `error_horizontal_max_m`, `error_vertical_rms_m` y `error_rumbo_rms_deg`.
- `error_horizontal_max_en_corte_m`: error máximo mientras el DVL no mide.
- `nees_dentro_95`: fracción del tiempo en que el error cabe en la covarianza que declaras. Lo ideal es 0,95. Mucho menos indica exceso de confianza; siempre 1,0, una covarianza inflada.
- `frecuencia_hz`: de tu odometría.

**Referencia.** La solución del profesorado, con las semillas 0, 1 y 2, obtiene un error horizontal RMS entre 0,12 y 0,17 m, un máximo entre 0,45 y 0,63 m, un error de rumbo entre 0,7 y 0,9° y un `nees_dentro_95` entre 0,98 y 1,00. Medido con la cámara calculada con OpenCV (`grafico:=false`).

![Imagen de la cámara inferior con dos marcadores del fondo.](../../doc/img/ej3.jpg)

## Cómo ejecutarlo

```bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=3 semilla:=0
ros2 run uji_evaluador grabar --ejercicio 3 --bag entregas/ej3_semilla0
ros2 run ejercicio_3 solucion
ros2 run uji_evaluador evaluar --ejercicio 3 --semilla 0 --bag entregas/ej3_semilla0
```

Las tres primeras órdenes van en terminales distintas. Con tu nodo ya en marcha, llama a `/ej3/empezar`.

## Para el artículo

Haz un estudio de ablación: quita un sensor o una parte del filtro cada vez y mide el efecto. Dibuja el error junto a la banda de ±2 desviaciones típicas.

## Preguntas para la defensa

- ¿Qué estados de tu filtro son observables cuando no se ven marcadores?
- ¿Cómo decides que una medida es atípica? ¿Qué ocurre si el filtro ya estaba equivocado?
