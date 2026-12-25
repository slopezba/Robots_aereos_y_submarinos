# Ejercicio 4. Batimetría y detección de objetos

**Robot:** BlueBoat con multihaz. **Código:** `src/ejercicio_4/ejercicio_4/solucion.py`.

## Objetivo

El BlueBoat lleva un sonar multihaz que mira al fondo. Debe cubrir una zona rectangular de 40 × 24 m, construir un **mapa del fondo** y **localizar los objetos** depositados en él. Hay entre tres y seis objetos (contenedores, cilindros y esferas), y el fondo tiene relieve natural que no debes confundir con ellos. Hay corriente de hasta 0,12 m/s.

## Qué recibes y qué mandas

| Topic | Tipo | Contenido |
|---|---|---|
| `/ej4/zona` | `geometry_msgs/PolygonStamped` | Vértices de la zona en NED |
| `/blueboat/multibeam` | `sensor_msgs/LaserScan` | 64 haces en 90°. Ángulo 0 hacia abajo, positivo hacia estribor |
| `/blueboat/navigator/navigation` | `sura_msgs/Navigator` | Pose y velocidades del barco |
| `/blueboat/controller/arbitrator/velocity` | `sura_msgs/SuraVelocityCommand` | **Salida.** Velocidad de avance y de giro |
| `/ej4/mapa` | `sensor_msgs/PointCloud2` | **Salida.** Puntos `x, y, z` del fondo en NED |
| `/ej4/objetos` | `geometry_msgs/PoseArray` | **Salida.** Posición de cada objeto |

El multihaz está 0,2 m por debajo del centro del barco. Las distancias tienen un ruido de 5 cm de desviación típica. Los dos resultados se publican una vez, al terminar.

## Normas

- No puedes leer la escena, el fichero del terreno ni los parámetros del escenario.
- El recorrido debe calcularse a partir de `/ej4/zona`: la zona puede cambiar de tamaño.

## Cómo se mide

- `cobertura`: fracción de celdas de 1 × 1 m de la zona con algún punto en tu mapa.
- `error_mapa_rms_m` y `sesgo_mapa_m`: error de profundidad lejos de los objetos.
- `objetos_encontrados` y `falsos_positivos`: un objeto cuenta si lo sitúas a menos de 2 m.
- `error_objetos_medio_m`, `distancia_recorrida_m` y `duracion_s`.

**Referencia.** La solución del profesorado, con las semillas 0 y 1, obtiene una cobertura de 1,00, un error del mapa de 1,4 cm, todos los objetos sin falsos positivos y una duración entre 415 y 433 s.

![Mapa de la semilla 0 obtenido por la solución del profesorado, con los objetos reales y los detectados.](../../doc/img/ej4.png)

## Cómo ejecutarlo

```bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=4 semilla:=0
ros2 run uji_evaluador grabar --ejercicio 4 --bag entregas/ej4_semilla0
ros2 run ejercicio_4 solucion
ros2 run uji_evaluador evaluar --ejercicio 4 --semilla 0 --bag entregas/ej4_semilla0
```

Las tres primeras órdenes van en terminales distintas.

## Para el artículo

Estudia el compromiso entre la separación de las pasadas, la cobertura, el error y el tiempo. Muestra el mapa, la diferencia con un fondo suavizado y los objetos detectados. Compara el resultado con y sin compensación del balanceo del barco.

## Preguntas para la defensa

- ¿Por qué el error es mayor en los haces laterales?
- ¿Cómo distingues un objeto de una loma? ¿Con qué umbral y por qué ese?
