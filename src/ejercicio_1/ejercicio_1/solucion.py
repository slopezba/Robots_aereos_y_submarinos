"""Ejercicio 1: seguimiento de trayectoria con corriente (BlueBoat).

La entrada y la salida ya están conectadas. Falta el controlador: función calcular().
"""

from geometry_msgs.msg import Wrench
from nav_msgs.msg import Path
from rclpy.node import Node
from sura_msgs.msg import Navigator

from uji_escenarios.ros import QOS_FIJO, activar_controladores, ejecutar

DT = 0.05   # s


class Ejercicio1(Node):
    def __init__(self):
        super().__init__('ejercicio_1')
        self.ruta = None      # [(x, y), ...] en NED
        self.estado = None    # sura_msgs/Navigator
        self.pub = self.create_publisher(Wrench, '/blueboat/controller/body_force/command', 10)
        self.create_subscription(Path, '/ej1/ruta', self.guardar_ruta, QOS_FIJO)
        self.create_subscription(Navigator, '/blueboat/navigator/navigation', self.guardar, 10)
        activar_controladores(self, 'blueboat', ['body_force'])
        self.create_timer(DT, self.paso)

    def guardar_ruta(self, msg):
        self.ruta = [(p.pose.position.x, p.pose.position.y) for p in msg.poses]

    def guardar(self, msg):
        self.estado = msg

    def paso(self):
        if self.ruta is None or self.estado is None:
            return
        posicion = self.estado.position.position
        velocidad = self.estado.body_velocity
        avance, giro = self.calcular(posicion.x, posicion.y, self.estado.rpy.z,
                                     velocidad.linear.x, velocidad.linear.y, velocidad.angular.z)
        msg = Wrench()
        msg.force.x, msg.torque.z = float(avance), float(giro)
        self.pub.publish(msg)

    def calcular(self, x, y, rumbo, u, v, r):
        """Devuelve la fuerza de avance (N) y el momento de guiñada (N·m).

        x, y, rumbo: pose en NED. u, v, r: velocidades en ejes del barco, respecto al fondo.
        """
        # TODO: elegir el tramo activo de self.ruta, guiar y controlar.
        return 0.0, 0.0


def main():
    ejecutar(Ejercicio1)
