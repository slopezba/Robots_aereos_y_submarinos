"""Ejercicio 1: publica la ruta que debe seguir el BlueBoat."""

from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path

from uji_escenarios.ros import NodoEscenario, QOS_FIJO, ejecutar


class Ruta(NodoEscenario):
    def __init__(self):
        super().__init__('ruta', 1)
        publicador = self.create_publisher(Path, '/ej1/ruta', QOS_FIJO)
        ruta = Path()
        ruta.header.frame_id = 'world_ned'
        ruta.header.stamp = self.get_clock().now().to_msg()
        for x, y in self.escenario['ruta']['xy']:
            pose = PoseStamped()
            pose.header = ruta.header
            pose.pose.position.x, pose.pose.position.y = x, y
            pose.pose.orientation.w = 1.0
            ruta.poses.append(pose)
        publicador.publish(ruta)
        self.get_logger().info(f'Ruta publicada: {self.escenario["ruta"]["xy"]}')


def main():
    ejecutar(Ruta)
