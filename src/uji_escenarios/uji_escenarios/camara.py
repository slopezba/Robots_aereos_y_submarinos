"""Ejercicio 2: degrada la cámara frontal con ruido, poco contraste y apagones."""

import numpy as np
from cv_bridge import CvBridge
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image

from uji_escenarios.ros import NodoEscenario, ejecutar


class Camara(NodoEscenario):
    def __init__(self):
        super().__init__('camara_degradada', 2)
        self.parametros = self.escenario['camara']
        self.rng = np.random.default_rng(self.semilla)
        self.puente = CvBridge()
        self.inicio = None
        self.pub = self.create_publisher(Image, '/ej2/camara/image_raw', qos_profile_sensor_data)
        self.pub_info = self.create_publisher(CameraInfo, '/ej2/camara/camera_info',
                                              qos_profile_sensor_data)
        self.create_subscription(Image, '/bluerov/stonefish/front_camera/image_color',
                                 self.imagen, qos_profile_sensor_data)
        self.create_subscription(CameraInfo, '/bluerov/stonefish/front_camera/camera_info',
                                 self.pub_info.publish, qos_profile_sensor_data)

    def imagen(self, msg):
        ahora = self.ahora()
        self.inicio = self.inicio or ahora
        ciclo = self.parametros['pausa_s'] + self.parametros['apagon_s']
        apagada = (ahora - self.inicio) % ciclo > self.parametros['pausa_s']
        imagen = self.puente.imgmsg_to_cv2(msg, 'bgr8').astype(np.float32)
        if apagada:
            imagen[:] = 40.0
        else:
            imagen = 128.0 + self.parametros['contraste'] * (imagen - 128.0)
        ruido = self.rng.normal(0.0, self.parametros['ruido'], imagen.shape[:2])
        imagen = np.clip(imagen + ruido[..., None], 0, 255).astype(np.uint8)
        salida = self.puente.cv2_to_imgmsg(imagen, 'bgr8')
        salida.header = msg.header
        self.pub.publish(salida)


def main():
    ejecutar(Camara)
