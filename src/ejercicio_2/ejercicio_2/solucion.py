"""Ejercicio 2: aproximación visual robusta (BlueROV2).

La entrada y la salida ya están conectadas. Falta la percepción y el control.
"""

import math

import numpy as np
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image
from sura_msgs.msg import AuvControllerSetPoint, Navigator, SuraWrenchCommand

from uji_escenarios.ros import activar_controladores, ejecutar

DT = 0.05                               # s
ID_MARCADOR, LADO = 20, 0.5             # diccionario DICT_4X4_50; lado en metros
DISTANCIA = 1.0                         # m, de la cámara al marcador
CAMARA = np.array([0.18, 0.0, -0.03])   # m, posición de la cámara: avance, estribor, abajo


class Ejercicio2(Node):
    def __init__(self):
        super().__init__('ejercicio_2')
        self.actitud = None        # alabeo, cabeceo y rumbo (rad)
        self.profundidad = None    # m
        self.K = None              # matriz de calibración
        self.puente = CvBridge()
        self.pub = self.create_publisher(
            SuraWrenchCommand, '/bluerov/controller/arbitrator/wrench', 10)
        self.pub_consigna = self.create_publisher(
            AuvControllerSetPoint, '/bluerov/controller/depth_hold/set_point', 10)
        self.create_subscription(Navigator, '/bluerov/navigator/navigation', self.navegador, 10)
        self.create_subscription(Image, '/ej2/camara/image_raw', self.imagen,
                                 qos_profile_sensor_data)
        self.create_subscription(CameraInfo, '/ej2/camara/camera_info', self.calibracion,
                                 qos_profile_sensor_data)
        activar_controladores(self, 'bluerov', ['body_force', 'depth_hold'])
        self.create_timer(DT, self.paso)

    def navegador(self, msg):
        # Norma del ejercicio: del navegador solo se pueden usar estos cuatro datos.
        self.actitud = (msg.rpy.x, msg.rpy.y, msg.rpy.z)
        self.profundidad = msg.position.position.z

    def calibracion(self, msg):
        self.K = np.array(msg.k).reshape(3, 3)

    def imagen(self, msg):
        imagen = self.puente.imgmsg_to_cv2(msg, 'bgr8')
        # TODO: detectar el marcador y actualizar la estimación de su posición.

    def paso(self):
        if self.actitud is None:
            return
        # TODO: buscar el marcador, acercarse y mantenerse, también cuando no hay imagen.
        self.mandar_fuerza(0.0, 0.0)

    def mandar_fuerza(self, avance, estribor):
        """Fuerza horizontal (N) en ejes del robot. depth_hold añade lo demás."""
        msg = SuraWrenchCommand()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.requester, msg.controller, msg.priority = 'ejercicio_2', 'depth_hold', 10
        msg.wrench.force.x, msg.wrench.force.y = float(avance), float(estribor)
        self.pub.publish(msg)

    def fijar_profundidad_y_rumbo(self, profundidad, rumbo):
        """Consigna de depth_hold. Cada mensaje reinicia su integral: envíala solo si cambia."""
        nan = math.nan
        msg = AuvControllerSetPoint()
        msg.position.x = msg.position.y = msg.rpy.x = msg.rpy.y = nan
        msg.position.z, msg.rpy.z = float(profundidad), float(rumbo)
        self.pub_consigna.publish(msg)


def main():
    ejecutar(Ejercicio2)
