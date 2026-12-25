"""Ejercicio 5: enlace acústico entre el BlueBoat y el BlueROV2.

Reenvía la navegación del barco con baja frecuencia, retardo, ruido y pérdidas.
La marca de tiempo del mensaje es la del instante en que se midió.
"""

from collections import deque

import numpy as np
from nav_msgs.msg import Odometry
from sura_msgs.msg import Navigator

from uji_escenarios.ros import NodoEscenario, ejecutar, rpy_a_cuaternion


class Enlace(NodoEscenario):
    def __init__(self):
        super().__init__('enlace_acustico', 5)
        self.parametros = self.escenario['enlace']
        self.rng = np.random.default_rng(self.semilla)
        self.estado = None
        self.cola = deque()
        self.pub = self.create_publisher(Odometry, '/ej5/enlace/blueboat', 10)
        self.create_subscription(Navigator, '/blueboat/navigator/navigation', self.guardar, 10)
        self.create_timer(self.parametros['periodo'], self.enviar)
        self.create_timer(0.02, self.entregar)

    def guardar(self, msg):
        self.estado = msg

    def enviar(self):
        if self.estado is None or self.rng.random() < self.parametros['perdida']:
            return
        msg = Odometry()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'world_ned'
        msg.child_frame_id = 'blueboat/base_link'
        ruido = self.rng.normal(0.0, self.parametros['ruido_posicion'], 2)
        posicion = msg.pose.pose.position
        posicion.x = self.estado.position.position.x + float(ruido[0])
        posicion.y = self.estado.position.position.y + float(ruido[1])
        o = msg.pose.pose.orientation
        o.x, o.y, o.z, o.w = rpy_a_cuaternion(0.0, 0.0, self.estado.rpy.z)
        msg.twist.twist = self.estado.body_velocity
        self.cola.append((self.ahora() + self.parametros['retardo'], msg))

    def entregar(self):
        while self.cola and self.cola[0][0] <= self.ahora():
            self.pub.publish(self.cola.popleft()[1])


def main():
    ejecutar(Enlace)
