"""Ejercicio 5: formación con comunicación acústica degradada (BlueBoat y BlueROV2).

La entrada y la salida ya están conectadas. Falta la estimación y el control.
"""

from nav_msgs.msg import Odometry
from rclpy.node import Node
from sura_msgs.msg import Navigator, SuraVelocityCommand

from uji_escenarios.ros import activar_controladores, ejecutar

DT = 0.05                          # s
DETRAS, PROFUNDIDAD = 2.0, 3.0     # m, posición deseada respecto al barco


class Ejercicio5(Node):
    def __init__(self):
        super().__init__('ejercicio_5')
        self.estado = None     # navegación propia del BlueROV2, sin restricciones
        self.pub = self.create_publisher(
            SuraVelocityCommand, '/bluerov/controller/arbitrator/velocity', 10)
        self.create_subscription(Navigator, '/bluerov/navigator/navigation', self.guardar, 10)
        self.create_subscription(Odometry, '/ej5/enlace/blueboat', self.recibir, 10)
        activar_controladores(self, 'bluerov', ['body_force', 'depth_hold', 'body_velocity'])
        self.create_timer(DT, self.paso)

    def guardar(self, msg):
        self.estado = msg

    def recibir(self, msg):
        # msg.header.stamp es el instante de la medida, no el de llegada.
        # La pose está en NED y la velocidad, en ejes del barco.
        # TODO: actualizar la estimación del barco.
        pass

    def paso(self):
        if self.estado is None:
            return
        # TODO: predecir dónde está el barco ahora y seguir la posición de formación.
        self.mandar(0.0, 0.0, 0.0, 0.0)

    def mandar(self, avance, estribor, abajo, giro):
        """Velocidad en ejes del robot (m/s) y giro (rad/s)."""
        msg = SuraVelocityCommand()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.requester, msg.controller, msg.priority = 'ejercicio_5', 'body_velocity', 10
        v = msg.velocity
        v.linear.x, v.linear.y, v.linear.z = float(avance), float(estribor), float(abajo)
        v.angular.z = float(giro)
        self.pub.publish(msg)


def main():
    ejecutar(Ejercicio5)
