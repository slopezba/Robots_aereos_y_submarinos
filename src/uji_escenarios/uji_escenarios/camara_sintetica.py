"""Cámara calculada con OpenCV para los ejercicios 2 y 3 en ordenadores sin GPU.

Dibuja solo los marcadores sobre un fondo de agua y publica en los mismos topics
que la cámara del simulador.
"""

import math
from pathlib import Path

import cv2
import numpy as np
from ament_index_python.packages import get_package_share_directory
from cv_bridge import CvBridge
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image
from sura_msgs.msg import Navigator

from uji_escenarios.escenario import MAPA_ARUCO
from uji_escenarios.generador import placa_marcador
from uji_escenarios.ros import NodoEscenario, ejecutar

AGUA = np.array([150.0, 120.0, 40.0], np.float32)   # BGR
ATENUACION = 0.12                                   # 1/m
CONTRASTE = 0.6                                     # ajustado con imágenes de Stonefish

# Por ejercicio: topic, tamaño, campo de visión horizontal, posición en ejes del robot
# (avance, estribor, abajo) y matriz de la cámara a esos ejes.
CAMARAS = {
    2: ('front_camera', (1200, 800), 90.0, (0.18, 0.0, -0.03),
        [[0, 0, 1], [1, 0, 0], [0, 1, 0]]),
    3: ('down_camera', (960, 540), 82.0, (0.006, -0.13, 0.143),
        [[0, -1, 0], [1, 0, 0], [0, 0, 1]]),
}


def esquinas_placa(centro, derecha, abajo, lado):
    """Esquinas en el orden de la imagen: superior izquierda, superior derecha, ..."""
    centro, dx, dy = (np.array(v, float) for v in (centro, derecha, abajo))
    return [centro + lado / 2 * (a * dx + b * dy) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def dibujar(imagen, textura, esquinas, posicion, R, K):
    """Proyecta una placa plana. R pasa de los ejes de la cámara a NED."""
    puntos = np.array([R.T @ (e - posicion) for e in esquinas])
    if np.any(puntos[:, 2] < 0.05):
        return
    pixeles = (K @ puntos.T).T
    pixeles = (pixeles[:, :2] / pixeles[:, 2:]).astype(np.float32)
    alto, ancho = imagen.shape[:2]
    if (pixeles.max(0) < 0).any() or (pixeles.min(0) > (ancho, alto)).any():
        return
    n = textura.shape[0]
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [n, 0], [n, n], [0, n]]), pixeles)
    # Se reduce antes la textura para que de lejos no aparezca moaré.
    lado = float(np.linalg.norm(pixeles[1] - pixeles[0]))
    if lado < n / 2:
        m = max(8, int(lado * 2))
        textura = cv2.resize(textura, (m, m), interpolation=cv2.INTER_AREA)
        H = H @ np.diag([n / m, n / m, 1.0])
    x0, y0 = np.maximum(np.floor(pixeles.min(0)).astype(int) - 1, 0)
    x1, y1 = np.minimum(np.ceil(pixeles.max(0)).astype(int) + 2, (ancho, alto))
    H = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1.0]]) @ H
    tam = (int(x1 - x0), int(y1 - y0))
    placa = cv2.warpPerspective(textura, H, tam).astype(np.float32)[..., None]
    mascara = cv2.warpPerspective(np.ones(textura.shape, np.float32), H, tam)[..., None]
    visible = CONTRASTE * math.exp(-ATENUACION * float(np.linalg.norm(puntos.mean(0))))
    color = AGUA + (placa - AGUA) * visible
    zona = imagen[y0:y1, x0:x1]
    zona[:] = (zona * (1 - mascara) + color * mascara).astype(np.uint8)


class CamaraSintetica(NodoEscenario):
    def __init__(self):
        super().__init__('camara_sintetica')
        escala = self.declare_parameter('resolucion', 1.0).value
        nombre, tamano, campo, self.posicion, ejes = CAMARAS[self.ejercicio]
        self.ancho, self.alto = (int(v * escala) for v in tamano)
        foco = self.ancho / 2 / math.tan(math.radians(campo) / 2)
        self.K = np.array([[foco, 0, self.ancho / 2], [0, foco, self.alto / 2], [0, 0, 1]])
        self.ejes = np.array(ejes, float)
        self.placas = self.crear_placas()
        self.estado = None
        self.puente = CvBridge()
        base = f'/bluerov/stonefish/{nombre}'
        self.pub = self.create_publisher(Image, f'{base}/image_color', qos_profile_sensor_data)
        self.pub_info = self.create_publisher(CameraInfo, f'{base}/camera_info',
                                              qos_profile_sensor_data)
        self.create_subscription(Navigator, '/bluerov/navigator/navigation', self.guardar, 10)
        self.create_timer(0.1, self.paso)

    def crear_placas(self):
        if self.ejercicio == 2:
            marcador = self.escenario['marcador']
            textura, lado = placa_marcador(marcador)
            nx, ny = marcador['normal']
            return [(textura, esquinas_placa(marcador['posicion'], (ny, -nx, 0), (0, 0, 1), lado))]
        carpeta = Path(get_package_share_directory('roscon2026_stonefish')) / 'data' / 'cirtesu'
        placas = []
        for ident, centro in MAPA_ARUCO.items():
            fichero = next(carpeta.glob(f'a*_4x4_1000-{ident}.png'))
            placas.append((cv2.imread(str(fichero), cv2.IMREAD_GRAYSCALE),
                           esquinas_placa(centro, (0, -1, 0), (1, 0, 0), 0.5)))
        return placas

    def guardar(self, msg):
        self.estado = msg

    def paso(self):
        if self.estado is None:
            return
        rpy, p = self.estado.rpy, self.estado.position.position
        (cr, sr), (cp, sp), (cy, sy) = ((math.cos(a), math.sin(a)) for a in (rpy.x, rpy.y, rpy.z))
        R = np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                      [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                      [-sp, cp * sr, cp * cr]])
        posicion = np.array([p.x, p.y, p.z]) + R @ np.array(self.posicion)
        imagen = np.empty((self.alto, self.ancho, 3), np.uint8)
        imagen[:] = AGUA
        for textura, esquinas in self.placas:
            dibujar(imagen, textura, esquinas, posicion, R @ self.ejes, self.K)
        msg = self.puente.cv2_to_imgmsg(imagen, 'bgr8')
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'bluerov/camara'
        self.pub.publish(msg)
        info = CameraInfo(header=msg.header, width=self.ancho, height=self.alto,
                          distortion_model='plumb_bob', d=[0.0] * 5,
                          k=self.K.flatten().tolist(), r=np.eye(3).flatten().tolist(),
                          p=np.hstack([self.K, np.zeros((3, 1))]).flatten().tolist())
        self.pub_info.publish(info)


def main():
    ejecutar(CamaraSintetica)
