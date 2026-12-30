# Robots aéreos y submarinos · Ejercicios de robótica marina

Ejercicios de la asignatura Robots aéreos y submarinos de la Universitat Jaume I. Trabajan con un barco autónomo (BlueBoat) y un robot submarino (BlueROV2) simulados en Stonefish y controlados con ROS 2.

La guía completa, con la instalación, las normas y todos los enunciados, está en [doc/guia_ejercicios.pdf](doc/guia_ejercicios.pdf).

| Ejercicio | Robot | Enunciado |
|---|---|---|
| 0. Puesta en marcha | Los dos | [doc/guia.md](doc/guia.md) |
| 1. Seguimiento de trayectoria con corriente | BlueBoat | [src/ejercicio_1](src/ejercicio_1/README.md) |
| 2. Aproximación visual robusta | BlueROV2 | [src/ejercicio_2](src/ejercicio_2/README.md) |
| 3. Localización sin posición externa | BlueROV2 | [src/ejercicio_3](src/ejercicio_3/README.md) |
| 4. Batimetría y detección de objetos | BlueBoat con multihaz | [src/ejercicio_4](src/ejercicio_4/README.md) |
| 5. Cooperación con comunicación degradada | BlueBoat y BlueROV2 | [src/ejercicio_5](src/ejercicio_5/README.md) |

## Arranque rápido

```bash
xhost +SI:localuser:root
docker compose up -d robotica      # sin tarjeta NVIDIA: docker compose up -d sin-gpu
docker exec -it robotica bash
```

Dentro del contenedor:

```bash
colcon build --merge-install --symlink-install --packages-select \
  uji_escenarios uji_evaluador ejercicio_1 ejercicio_2 ejercicio_3 ejercicio_4 ejercicio_5
source install/setup.bash
ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=1 semilla:=0
```

Sin tarjeta gráfica, añade `grafico:=false`.

## Contenido

- `src/ejercicio_1` … `src/ejercicio_5`: plantilla y enunciado de cada ejercicio. Es lo único que tienes que modificar.
- `src/uji_escenarios`: genera los escenarios y los sensores de cada ejercicio.
- `src/uji_evaluador`: graba y evalúa los experimentos.
- `doc`: guía de la asignatura.

## Origen

Este repositorio parte de [roscones26_robotica_marina](https://github.com/inesperez03/roscones26_robotica_marina), el taller de robótica marina de ROSCon España 2026, de Inés Pérez y colaboradores. Los robots, las escenas base, SURA y la imagen de Docker proceden de ese trabajo.
