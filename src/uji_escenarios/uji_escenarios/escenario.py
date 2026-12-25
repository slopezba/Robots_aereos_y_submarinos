"""Sorteo de los parámetros de cada ejercicio a partir de una semilla.

No depende de ROS: lo usan el generador de escenas, los nodos auxiliares y el
evaluador, de modo que todos reconstruyen exactamente el mismo escenario.
"""

import math
from pathlib import Path

import numpy as np
import yaml

# Interior del tanque del CIRTESU (NED, metros).
TANQUE_X = 6.0
TANQUE_Y = 4.0


def ruta_config():
    from ament_index_python.packages import get_package_share_directory
    return Path(get_package_share_directory('uji_escenarios')) / 'config' / 'ejercicios.yaml'


def cargar(ejercicio, semilla, config=None):
    """Devuelve los parámetros del ejercicio, ya sorteados."""
    datos = yaml.safe_load(Path(config or ruta_config()).read_text(encoding='utf-8'))
    rng = np.random.default_rng([int(ejercicio), int(semilla)])
    escenario = _sortear(datos[f'ejercicio_{ejercicio}'], rng)
    escenario['ejercicio'] = int(ejercicio)
    escenario['semilla'] = int(semilla)

    corriente = escenario['corriente']
    direccion = math.radians(corriente['direccion_deg'])
    corriente['xyz'] = [corriente['modulo'] * math.cos(direccion),
                        corriente['modulo'] * math.sin(direccion), 0.0]

    if ejercicio in (1, 5):
        escenario['ruta']['xy'] = _ruta(escenario['ruta'], rng)
    if ejercicio == 2:
        _marcador(escenario, rng)
    if ejercicio == 4:
        _objetos(escenario, rng)
    return escenario


def _sortear(valor, rng):
    if isinstance(valor, dict):
        if set(valor) == {'rango'}:
            a, b = valor['rango']
            if isinstance(a, int) and isinstance(b, int):
                return int(rng.integers(a, b + 1))
            return float(rng.uniform(a, b))
        return {clave: _sortear(v, rng) for clave, v in valor.items()}
    return valor


def _ruta(ruta, rng):
    """Puntos sucesivos con separación y cambio de rumbo acotados."""
    x = y = rumbo = 0.0
    puntos = [(x, y)]
    for i in range(ruta['puntos']):
        if i:
            rumbo += math.radians(rng.uniform(-ruta['giro_max_deg'], ruta['giro_max_deg']))
        x += ruta['separacion'] * math.cos(rumbo)
        y += ruta['separacion'] * math.sin(rumbo)
        puntos.append((x, y))
    return [[round(a, 3), round(b, 3)] for a, b in puntos]


def _marcador(escenario, rng):
    """Coloca el marcador en una pared y el robot en un punto alejado de ella."""
    marcador = escenario['marcador']
    pared = int(rng.integers(4))
    z = marcador['profundidad']
    # normal: sentido hacia el interior del tanque
    if pared == 0:
        posicion, normal = [TANQUE_X - 0.06, rng.uniform(-2.0, 2.0), z], [-1.0, 0.0]
        robot = [rng.uniform(-3.5, -1.0), rng.uniform(-2.0, 2.0), 0.6]
    elif pared == 1:
        posicion, normal = [-TANQUE_X + 0.06, rng.uniform(-2.0, 2.0), z], [1.0, 0.0]
        robot = [rng.uniform(1.0, 3.5), rng.uniform(-2.0, 2.0), 0.6]
    elif pared == 2:
        posicion, normal = [rng.uniform(-3.5, 3.5), TANQUE_Y - 0.06, z], [0.0, -1.0]
        robot = [rng.uniform(-3.5, 3.5), rng.uniform(-2.5, -1.0), 0.6]
    else:
        posicion, normal = [rng.uniform(-3.5, 3.5), -TANQUE_Y + 0.06, z], [0.0, 1.0]
        robot = [rng.uniform(-3.5, 3.5), rng.uniform(1.0, 2.5), 0.6]
    marcador['posicion'] = [float(v) for v in posicion]
    marcador['normal'] = normal
    escenario['robot'] = {'posicion': [float(v) for v in robot],
                          'rumbo': float(rng.uniform(-math.pi, math.pi))}


TIPOS_OBJETO = {
    # nombre: (tipo Stonefish, dimensiones, altura sobre el fondo)
    'contenedor': ('box', (3.0, 1.6, 1.6)),
    'cilindro': ('cylinder', (0.9, 1.8)),
    'esfera': ('sphere', (1.1,)),
}


def _objetos(escenario, rng):
    zona = escenario['zona']
    nombres = list(TIPOS_OBJETO)
    objetos = []
    intentos = 0
    while len(objetos) < escenario['objetos'] and intentos < 1000:
        intentos += 1
        x = float(rng.uniform(4.0, zona['largo'] - 4.0))
        y = float(rng.uniform(-zona['ancho'] / 2 + 3.0, zona['ancho'] / 2 - 3.0))
        if any(math.hypot(x - o['x'], y - o['y']) < 7.0 for o in objetos):
            continue
        objetos.append({'tipo': nombres[int(rng.integers(len(nombres)))],
                        'x': x, 'y': y, 'rumbo': float(rng.uniform(0.0, math.pi))})
    escenario['objetos'] = objetos
    ondas = []
    for _ in range(5):
        longitud = rng.uniform(14.0, 40.0)
        angulo = rng.uniform(0.0, 2 * math.pi)
        ondas.append([2 * math.pi / longitud * math.cos(angulo),
                      2 * math.pi / longitud * math.sin(angulo),
                      rng.uniform(0.0, 2 * math.pi)])
    escenario['fondo']['ondas'] = [[float(v) for v in o] for o in ondas]


def profundidad_fondo(escenario, x, y):
    """Profundidad (z NED, m) del fondo natural del ejercicio 4, sin objetos."""
    fondo = escenario['fondo']
    x, y = np.asarray(x, float), np.asarray(y, float)
    suma = sum(np.sin(kx * x + ky * y + fase) for kx, ky, fase in fondo['ondas'])
    return fondo['profundidad'] + fondo['relieve'] * suma / len(fondo['ondas'])


def altura_objeto(tipo):
    clase, medidas = TIPOS_OBJETO[tipo]
    return {'box': medidas[-1], 'cylinder': medidas[-1], 'sphere': 2 * medidas[0]}[clase]


# Marcadores del fondo del tanque: ID -> (x, y, z) en NED.
MAPA_ARUCO = {
    1: (4.5, 3.0, 4.79), 6: (4.5, 0.0, 4.79), 5: (4.5, -3.0, 4.79),
    7: (1.5, 3.0, 4.79), 4: (1.5, 0.0, 4.79), 0: (1.5, -3.0, 4.79),
    8: (-1.5, 3.0, 4.79), 2: (-1.5, 0.0, 4.79), 3: (-1.5, -3.0, 4.79),
}
