# Cómo funciona la asignatura

Hay cinco ejercicios evaluables y uno previo de puesta en marcha. Cada ejercicio fija un objetivo, unas normas y unas métricas, pero no el método: elegirlo y justificarlo es parte del trabajo.

Los escenarios cambian con un número, la **semilla**. La misma semilla genera siempre el mismo escenario; otra semilla cambia la corriente, la ruta, los objetos o los fallos de los sensores. Desarrolla con varias semillas: la evaluación se hace con semillas y parámetros que no conoces.

## Qué se entrega

Una sola entrega por pareja, con dos partes:

1. **El enlace a vuestro fork** de este repositorio, con el código de los ejercicios. Debe compilar y ejecutarse con las instrucciones de esta guía. Marcad la versión entregada con una etiqueta de Git llamada `entrega`.
2. **Un artículo en inglés o en español con el formato de *IEEE Robotics and Automation Letters* (RA-L)**: dos columnas y seis páginas como máximo, en PDF, guardado en el fork como `articulo/articulo.pdf`.

Los forks de un repositorio público son públicos: no subáis datos personales ni contraseñas.

## El artículo

Usad la plantilla LaTeX de RA-L que ofrece el [Template Selector de IEEE](https://template-selector.ieee.org/). Debe leerse como un trabajo de investigación, no como una memoria de prácticas:

- **Introducción y trabajos relacionados**, con referencias que hayáis leído.
- **Método**: qué habéis diseñado y por qué, con las ecuaciones necesarias para reproducirlo.
- **Experimentos**: al menos cinco semillas por ejercicio. Dad media y desviación típica, no solo el mejor caso.
- **Comparación** con al menos una alternativa razonable o una versión simplificada de vuestra solución.
- **Limitaciones**: casos en los que falla y la causa.
- **Declaración de uso de IA**.

Todas las cifras deben poder regenerarse con el código del fork. Incluid en el fork un fichero `REPRODUCIR.md` con las órdenes, las semillas y los parámetros usados.

No hace falta dedicar el mismo espacio a cada ejercicio. Podéis centrar el artículo en uno o dos y resumir los demás en una tabla de resultados.

## Uso de inteligencia artificial

Podéis usar asistentes de IA para programar y para escribir. A cambio:

- Declarad qué herramientas habéis usado y para qué.
- Sois responsables de todo lo que entregáis, incluidas las referencias: una cita inventada es un error grave.
- En la **defensa oral**, cada miembro de la pareja explica cualquier parte del código y hace un cambio pequeño en directo, por ejemplo añadir un sensor averiado, cambiar la distancia objetivo o quitar un término del controlador.

## Cómo se valora

| Aspecto | Insuficiente | Correcto | Excelente |
|---|---|---|---|
| Funcionamiento | Solo funciona con la semilla 0 o necesita ajustes a mano | Cumple el objetivo en la mayoría de las semillas ocultas | Cumple en todas y mejora los valores de referencia |
| Método | No se justifica o se copia sin entenderlo | Adecuado y bien explicado | Bien fundamentado, con decisiones apoyadas en datos |
| Experimentos | Un caso aislado | Varias semillas, con media y dispersión | Comparaciones, ablación y análisis de fallos |
| Código | No compila o no se puede reproducir | Claro y reproducible | Además, probado y fácil de modificar |
| Artículo | Memoria de prácticas | Estructura y formato de RA-L | Podría enviarse a un congreso |
| Defensa | No explica su código | Explica el código y hace el cambio pedido | Razona las consecuencias del cambio antes de probarlo |

# Los robots

| | BlueBoat | BlueROV2 |
|---|---|---|
| Tipo | Barco autónomo de superficie | Robot submarino |
| Propulsión | Dos hélices fijas en popa | Ocho hélices |
| Puede mandar | Avance y giro | Avance, lateral, vertical y giros |
| Sensores usados | Navegación y multihaz | IMU, DVL, presión y cámaras frontal e inferior |
| Ejercicios | 1, 4 y 5 | 2, 3 y 5 |

## Ejes y unidades

Todo está en el SI y en ejes **NED** (`world_ned`): `x` hacia el norte, `y` hacia el este y `z` **hacia abajo**. Una profundidad de 3 m es `z = 3`. El rumbo es cero hacia el norte y crece en sentido horario visto desde arriba. En los ejes del robot, `x` es avance, `y` estribor y `z` abajo.

## Control con SURA

Cada robot tiene varios controladores que se activan por capas. Las plantillas ya activan los que permite cada ejercicio.

| Controlador | Qué recibe |
|---|---|
| `body_force` | Fuerzas y momentos en ejes del robot |
| `depth_hold` (BlueROV2) | Mantiene profundidad y rumbo; acepta fuerzas adicionales |
| `body_velocity` | Velocidades en ejes del robot |
| `position_hold` | Posición. **No se permite en ningún ejercicio** |

Para ver cuáles están activos:

```bash
ros2 control list_controllers -c /bluerov/controller/controller_manager
```

# Instalación

Necesitas Linux con Docker, un procesador x86-64 y unos 20 GB de disco libres. Una tarjeta NVIDIA con el *NVIDIA Container Toolkit* permite usar la ventana 3D y las cámaras del simulador; sin ella también puedes hacer los cinco ejercicios.

1. Haz un fork de `https://github.com/slopezba/Robots_aereos_y_submarinos` desde GitHub y clónalo:

```bash
git clone https://github.com/TU_USUARIO/Robots_aereos_y_submarinos.git
cd Robots_aereos_y_submarinos
```

2. Da permiso al contenedor para abrir ventanas y arráncalo:

```bash
xhost +SI:localuser:root
docker compose up -d robotica      # con tarjeta NVIDIA
docker compose up -d sin-gpu       # sin ella
```

3. Entra en el contenedor y compila. Todas las órdenes `ros2` y `colcon` de esta guía se ejecutan dentro:

```bash
docker exec -it robotica bash
colcon build --merge-install --symlink-install --packages-select \
  uji_escenarios uji_evaluador ejercicio_1 ejercicio_2 ejercicio_3 ejercicio_4 ejercicio_5
source install/setup.bash
```

Gracias a `--symlink-install`, después basta con guardar los cambios en los ficheros Python; solo hay que recompilar si añades ficheros o paquetes.

# Cómo trabajar

Necesitas tres terminales dentro del contenedor (`docker exec -it robotica bash`). El ejemplo usa el ejercicio 1 con la semilla 3.

**Terminal 1: el simulador.** Espera unos 30 s a que arranquen todos los nodos.

```bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=1 semilla:=3
```

**Terminal 2: la grabación.** Se detiene con Ctrl+C.

```bash
ros2 run uji_evaluador grabar --ejercicio 1 --bag entregas/ej1_semilla3
```

**Terminal 3: tu solución.**

```bash
ros2 run ejercicio_1 solucion
```

Al terminar, para la grabación y evalúala:

```bash
ros2 run uji_evaluador evaluar --ejercicio 1 --semilla 3 --bag entregas/ej1_semilla3
```

El evaluador escribe las métricas en pantalla y guarda un JSON y una gráfica en `entregas/resultados`. La carpeta `entregas` no se sube a Git: copia al fork solo las figuras que uses.

## Opciones del simulador

| Opción | Valor por defecto | Para qué sirve |
|---|---|---|
| `ejercicio` | — | De 1 a 5 |
| `semilla` | `0` | Escenario |
| `config` | — | Ruta a tu copia de `ejercicios.yaml` con otros parámetros |
| `grafico` | `true` | `false`: sin ventana 3D ni GPU |
| `calidad` | `high` | `low`, `medium` o `high` |
| `resolucion` | `1.0` | Escala de la imagen de las cámaras, p. ej. `0.5` |
| `ventana` | `1200x800` | Tamaño de la ventana 3D |
| `rviz` | `true` | `false`: sin RViz |
| `teleop` | `false` | `true`: control con el teclado |

Con `grafico:=false`, las cámaras de los ejercicios 2 y 3 se dibujan con OpenCV: solo aparecen los marcadores sobre un fondo de agua. Sirve para desarrollar, pero comprueba el resultado final con las imágenes del simulador en el laboratorio.

## Cambiar los parámetros

```bash
cp src/roscones26_robotica_marina/src/uji_escenarios/config/ejercicios.yaml entregas/mis_parametros.yaml
```

Edita la copia y pásala con su ruta absoluta en `config:=` al lanzar, y en `--config` al evaluar. Un valor `{rango: [a, b]}` se sortea con la semilla; un número suelto queda fijo.

# Ejercicio 0. Puesta en marcha

No se evalúa, pero sin él no podrás hacer los demás.

1. Lanza los dos robots con teclado:

```bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=5 teleop:=true
```

2. En la ventana del teclado, pulsa `4` para activar el control de velocidad y mueve el robot con `w`, `s`, `q` y `e`. El BlueROV2 usa además `a`, `d`, `r` y `f`. El tabulador cambia de robot.
3. En otra terminal, explora el sistema:

```bash
ros2 topic list
ros2 topic echo /bluerov/navigator/navigation --once
ros2 topic hz /blueboat/navigator/navigation
ros2 control list_controllers -c /blueboat/controller/controller_manager
```

4. Graba un minuto conduciendo el BlueBoat y mide cuánto tarda en frenar al soltar la tecla y cuánto derrapa al girar. Te hará falta en el ejercicio 1.
5. Dibuja la trayectoria grabada con un script tuyo.

**Está hecho cuando** puedes responder a estas preguntas: ¿por qué `z` aumenta al sumergirse? ¿Qué controladores están activos en cada robot en modo velocidad? ¿Qué ocurre con el BlueROV2 si activas solo `body_force` y no mandas nada?
