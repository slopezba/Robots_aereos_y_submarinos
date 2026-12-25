"""Ejercicio 3: localización sin posición externa (BlueROV2).

La entrada y la salida ya están conectadas. Falta el estimador.
"""

import math

import numpy as np
from cv_bridge import CvBridge
from geometry_msgs.msg import TwistWithCovarianceStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, FluidPressure, Image, Imu

from uji_escenarios.escenario import MAPA_ARUCO   # ID -> (x, y, z) en NED
from uji_escenarios.ros import ejecutar

LADO = 0.375                                # m, lado del cuadrado negro de los marcadores
CAMARA = np.array([0.006, -0.13, 0.143])    # m, posición de la cámara: avance, estribor, abajo


class Ejercicio3(Node):
    def __init__(self):
        super().__init__('ejercicio_3')
        self.K = None
        self.puente = CvBridge()
        self.pub = self.create_publisher(Odometry, '/ej3/odometria', 10)
        for tipo, topico, funcion in (
                (Imu, 'imu', self.imu), (TwistWithCovarianceStamped, 'dvl', self.dvl),
                (FluidPressure, 'presion', self.presion), (Image, 'camara/image_raw', self.imagen),
                (CameraInfo, 'camara/camera_info', self.calibracion)):
            self.create_subscription(tipo, f'/ej3/{topico}', funcion, qos_profile_sensor_data)

    def imu(self, msg):
        # TODO: predicción. Llama a publicar() con cada estimación nueva.
        pass

    def dvl(self, msg):
        # TODO: velocidad en ejes del robot, con atípicos, error de escala y un corte.
        pass

    def presion(self, msg):
        # TODO: profundidad = presión / (densidad * gravedad), con 1000 kg/m3 y 9.81 m/s2.
        pass

    def calibracion(self, msg):
        self.K = np.array(msg.k).reshape(3, 3)

    def imagen(self, msg):
        imagen = self.puente.imgmsg_to_cv2(msg, 'bgr8')
        # TODO: detectar marcadores DICT_4X4_50 y corregir la posición con MAPA_ARUCO.

    def publicar(self, sello, x, y, z, rumbo, P):
        """P: covarianza 4x4 de x, y, z y rumbo. El evaluador comprueba si es realista."""
        msg = Odometry()
        msg.header.stamp, msg.header.frame_id = sello, 'world_ned'
        msg.child_frame_id = 'bluerov/base_link'
        p, o = msg.pose.pose.position, msg.pose.pose.orientation
        p.x, p.y, p.z = float(x), float(y), float(z)
        o.z, o.w = math.sin(rumbo / 2), math.cos(rumbo / 2)
        covarianza = np.zeros((6, 6))
        indices = [0, 1, 2, 5]
        covarianza[np.ix_(indices, indices)] = P
        msg.pose.covariance = covarianza.flatten().tolist()
        self.pub.publish(msg)


def main():
    ejecutar(Ejercicio3)
