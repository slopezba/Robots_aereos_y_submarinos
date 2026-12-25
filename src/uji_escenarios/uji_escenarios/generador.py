"""Genera la escena de Stonefish de cada ejercicio.

Reutiliza los robots y las mallas del paquete roscon2026_stonefish, que ya está
en la imagen de Docker, y solo escribe lo que cambia en cada ejercicio.
"""

import math
from pathlib import Path
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from ament_index_python.packages import get_package_share_directory

from uji_escenarios import escenario as esc


def _num(*valores):
    return ' '.join(f'{v:.5f}' for v in valores)


def _entorno(corriente):
    raiz = ET.Element('scenario')
    entorno = ET.SubElement(raiz, 'environment')
    ET.SubElement(entorno, 'ned', latitude='39.9944', longitude='-0.0741')
    mar = ET.SubElement(entorno, 'ocean')
    if any(abs(v) > 1e-6 for v in corriente):
        nodo = ET.SubElement(mar, 'current', type='uniform')
        ET.SubElement(nodo, 'velocity', xyz=_num(*corriente))
    atmosfera = ET.SubElement(entorno, 'atmosphere')
    ET.SubElement(atmosfera, 'sun', azimuth='-108.0', elevation='50.0')
    return raiz


def _escribir(raiz, fichero):
    ET.indent(raiz)
    ET.ElementTree(raiz).write(fichero, encoding='unicode', xml_declaration=True)
    return str(fichero)


def _camaras(raiz, usadas=(), resolucion=1.0):
    """Deja solo las cámaras que usa el ejercicio: cada una consume GPU."""
    robot = raiz.find('robot')
    for sensor in robot.findall('sensor'):
        if 'camera' not in sensor.get('type'):
            continue
        if sensor.get('name') not in usadas:
            robot.remove(sensor)
            continue
        specs = sensor.find('specs')
        for eje in ('resolution_x', 'resolution_y'):
            specs.set(eje, str(int(int(specs.get(eje)) * resolucion)))


def _tanque(origen, destino, corriente):
    raiz = ET.parse(origen / 'cirtesu_arucos.scn').getroot()
    raiz.remove(raiz.find('environment'))
    raiz.insert(0, _entorno(corriente).find('environment'))
    return _escribir(raiz, destino / 'tanque.scn')


def _bluerov(origen, destino, posicion, rumbo, camaras=(), resolucion=1.0):
    texto = (origen / 'bluerov.scn').read_text(encoding='utf-8')
    # En este modelo el avance es el eje Y del cuerpo de Stonefish.
    texto = texto.replace('$(arg start_yaw)', f'{rumbo - math.pi / 2:.5f}')
    texto = texto.replace('$(arg start_position)', _num(*posicion))
    texto = texto.replace('$(arg robot_name)', 'bluerov2')
    raiz = ET.fromstring(texto)
    _camaras(raiz, camaras, resolucion)
    return _escribir(raiz, destino / 'bluerov.scn')


def _blueboat(origen, destino, posicion, rumbo, multihaz=None):
    raiz = ET.parse(origen / 'blueboat.scn').getroot()
    robot = raiz.find('robot')
    pose = robot.find('world_transform')
    pose.set('xyz', _num(*posicion))
    pose.set('rpy', _num(0.0, 0.0, rumbo))
    _camaras(raiz)
    if multihaz:
        sensor = next(s for s in robot.findall('sensor') if s.get('type') == 'multibeam')
        sensor.set('rate', str(multihaz['frecuencia']))
        sensor.find('specs').set('fov', str(multihaz['apertura_deg']))
        sensor.find('specs').set('steps', str(multihaz['haces'] - 1))
        sensor.find('noise').set('distance', str(multihaz['ruido']))
        # En la escena original el abanico mira al frente; aquí, al fondo:
        # ángulo 0 hacia abajo y ángulos positivos hacia estribor.
        sensor.find('origin').set('rpy', _num(0.0, -math.pi / 2, 0.0))
        sensor.find('origin').set('xyz', _num(0.0, 0.0, 0.2))
    return _escribir(raiz, destino / 'blueboat.scn')


def placa_marcador(marcador):
    """Imagen de la placa, con su borde blanco, y lado de la placa en metros."""
    diccionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    lado = 600
    imagen = cv2.aruco.drawMarker(diccionario, marcador['id'], lado)
    # El borde blanco es parte de la placa: el lado útil sigue siendo marcador['lado'].
    margen = lado // 6
    placa = cv2.copyMakeBorder(imagen, margen, margen, margen, margen,
                               cv2.BORDER_CONSTANT, value=255)
    return placa, marcador['lado'] * placa.shape[0] / lado


def _marcador(destino, marcador):
    placa, lado_placa = placa_marcador(marcador)
    textura = destino / 'marcador.png'
    cv2.imwrite(str(textura), cv2.cvtColor(placa, cv2.COLOR_GRAY2BGR))

    raiz = ET.Element('scenario')
    aspectos = ET.SubElement(raiz, 'looks')
    ET.SubElement(aspectos, 'look', name='marcador_objetivo', gray='1.0', roughness='0.8',
                  texture=str(textura))
    cuerpo = ET.SubElement(raiz, 'static', name='marcador_objetivo', type='box')
    ET.SubElement(cuerpo, 'dimensions', xyz=_num(lado_placa, lado_placa, 0.02))
    ET.SubElement(cuerpo, 'material', name='Neutral')
    ET.SubElement(cuerpo, 'look', name='marcador_objetivo', uv_mode='1')
    nx, ny = marcador['normal']
    # La cara +Z de la caja mira hacia el interior del tanque.
    ET.SubElement(cuerpo, 'world_transform',
                  rpy=_num(0.0, math.pi / 2, math.atan2(ny, nx)),
                  xyz=_num(*marcador['posicion']))
    return _escribir(raiz, destino / 'marcador.scn')


def _fondo(destino, datos):
    """Terreno del ejercicio 4 y objetos apoyados en él."""
    paso, lado = 0.5, 160
    largo = datos['zona']['largo']
    # Terreno cuadrado de 80 m centrado en la zona.
    eje = (np.arange(lado) - (lado - 1) / 2) * paso
    yy, xx = np.meshgrid(eje, eje + largo / 2)   # filas: x (norte), columnas: y (este)
    z = esc.profundidad_fondo(datos, xx, yy)
    z_min, z_max = float(z.min()), float(z.max())
    altura = z_max - z_min
    # Stonefish recorre las columnas de la imagen en X y las filas en Y;
    # el blanco es el punto más alto (menor profundidad).
    gris = ((z_max - z) / altura * 65535).astype(np.uint16).T
    mapa = destino / 'fondo.png'
    cv2.imwrite(str(mapa), gris)

    raiz = ET.Element('scenario')
    aspectos = ET.SubElement(raiz, 'looks')
    ET.SubElement(aspectos, 'look', name='arena', rgb='0.76 0.66 0.44', roughness='0.9')
    ET.SubElement(aspectos, 'look', name='oxido', rgb='0.45 0.2 0.1', roughness='0.7')
    terreno = ET.SubElement(raiz, 'static', name='fondo', type='terrain')
    ET.SubElement(terreno, 'height_map', filename=str(mapa))
    ET.SubElement(terreno, 'dimensions', scalex=str(paso), scaley=str(paso),
                  height=f'{altura:.5f}')
    ET.SubElement(terreno, 'material', name='Rock')
    ET.SubElement(terreno, 'look', name='arena')
    ET.SubElement(terreno, 'world_transform', rpy='0 0 0', xyz=_num(largo / 2, 0.0, z_max))
    for i, objeto in enumerate(datos['objetos']):
        clase, medidas = esc.TIPOS_OBJETO[objeto['tipo']]
        base = float(esc.profundidad_fondo(datos, objeto['x'], objeto['y']))
        cuerpo = ET.SubElement(raiz, 'static', name=f'objeto_{i}', type=clase)
        if clase == 'box':
            ET.SubElement(cuerpo, 'dimensions', xyz=_num(*medidas))
        elif clase == 'cylinder':
            ET.SubElement(cuerpo, 'dimensions', radius=str(medidas[0]), height=str(medidas[1]))
        else:
            ET.SubElement(cuerpo, 'dimensions', radius=str(medidas[0]))
        ET.SubElement(cuerpo, 'material', name='Steel')
        ET.SubElement(cuerpo, 'look', name='oxido')
        ET.SubElement(cuerpo, 'world_transform', rpy=_num(0.0, 0.0, objeto['rumbo']),
                      xyz=_num(objeto['x'], objeto['y'], base - esc.altura_objeto(objeto['tipo']) / 2))
    return _escribir(raiz, destino / 'fondo.scn')


def generar(ejercicio, semilla, config=None, destino=None, resolucion=1.0, camaras=True):
    """Escribe la escena y devuelve (fichero principal, robots, parámetros)."""
    datos = esc.cargar(ejercicio, semilla, config)
    origen = Path(get_package_share_directory('roscon2026_stonefish')) / 'scenarios'
    destino = Path(destino or f'/tmp/uji/ejercicio_{ejercicio}')
    destino.mkdir(parents=True, exist_ok=True)
    corriente = datos['corriente']['xyz']

    partes = [str(origen / 'materials.scn')]
    if ejercicio in (2, 3):
        partes.append(_tanque(origen, destino, corriente))
    else:
        partes.append(_escribir(_entorno(corriente), destino / 'mar.scn'))

    if ejercicio == 1:
        robots = ['blueboat']
        partes.append(_blueboat(origen, destino, (0.0, 0.0, 0.1), 0.0))
    elif ejercicio == 2:
        robots = ['bluerov']
        partes.append(_marcador(destino, datos['marcador']))
        partes.append(_bluerov(origen, destino, datos['robot']['posicion'],
                               datos['robot']['rumbo'], ('front_camera',) if camaras else (), resolucion))
    elif ejercicio == 3:
        robots = ['bluerov']
        partes.append(_bluerov(origen, destino, (-3.0, -2.0, 0.5), 0.0,
                               ('down_camera',) if camaras else (), resolucion))
    elif ejercicio == 4:
        robots = ['blueboat']
        partes.append(_fondo(destino, datos))
        partes.append(_blueboat(origen, destino, (-5.0, 0.0, 0.1), 0.0, datos['multihaz']))
    else:
        robots = ['bluerov', 'blueboat']
        partes.append(_bluerov(origen, destino, (-3.0, 0.0, 0.5), 0.0))
        partes.append(_blueboat(origen, destino, (0.0, 0.0, 0.1), 0.0))

    raiz = ET.Element('scenario')
    for parte in partes:
        ET.SubElement(raiz, 'include', file=parte)
    return _escribir(raiz, destino / 'escena.scn'), robots, datos
