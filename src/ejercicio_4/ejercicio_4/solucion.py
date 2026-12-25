"""Ejercicio 4: batimetría y detección de objetos (BlueBoat con multihaz).

La entrada y la salida ya están conectadas. Falta planificar, cartografiar y detectar.
"""

import numpy as np
from geometry_msgs.msg import PolygonStamped, Pose, PoseArray
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, PointCloud2
from sensor_msgs_py.point_cloud2 import create_cloud_xyz32
from std_msgs.msg import Header
from sura_msgs.msg import Navigator, SuraVelocityCommand

from uji_escenarios.ros import QOS_FIJO, activar_controladores, ejecutar

DT = 0.05                              # s
SENSOR = np.array([0.0, 0.0, 0.2])     # m, posición del multihaz: avance, estribor, abajo


class Ejercicio4(Node):
    def __init__(self):
        super().__init__('ejercicio_4')
        self.estado = None    # sura_msgs/Navigator
        self.zona = None      # vértices (x, y) en NED
        self.pub = self.create_publisher(
            SuraVelocityCommand, '/blueboat/controller/arbitrator/velocity', 10)
        self.pub_mapa = self.create_publisher(PointCloud2, '/ej4/mapa', QOS_FIJO)
        self.pub_objetos = self.create_publisher(PoseArray, '/ej4/objetos', QOS_FIJO)
        self.create_subscription(PolygonStamped, '/ej4/zona', self.guardar_zona, QOS_FIJO)
        self.create_subscription(Navigator, '/blueboat/navigator/navigation', self.guardar, 10)
        self.create_subscription(LaserScan, '/blueboat/multibeam', self.barrido,
                                 qos_profile_sensor_data)
        activar_controladores(self, 'blueboat', ['body_force', 'body_velocity'])
        self.create_timer(DT, self.paso)

    def guardar_zona(self, msg):
        self.zona = [(p.x, p.y) for p in msg.polygon.points]

    def guardar(self, msg):
        self.estado = msg

    def barrido(self, msg):
        distancias = np.array(msg.ranges)
        # Ángulo 0 hacia abajo, positivo hacia estribor.
        angulos = msg.angle_min + msg.angle_increment * np.arange(len(distancias))
        # TODO: pasar cada haz a coordenadas NED con la pose completa del barco.

    def paso(self):
        if self.zona is None or self.estado is None:
            return
        # TODO: recorrer la zona y, al acabar, llamar a publicar_resultado().
        self.mandar(0.0, 0.0)

    def mandar(self, avance, giro):
        """Velocidad de avance (m/s) y de giro (rad/s)."""
        msg = SuraVelocityCommand()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.requester, msg.controller, msg.priority = 'ejercicio_4', 'body_velocity', 10
        msg.velocity.linear.x, msg.velocity.angular.z = float(avance), float(giro)
        self.pub.publish(msg)

    def publicar_resultado(self, mapa, objetos):
        """mapa: (N, 3) puntos x, y, z en NED. objetos: lista de (x, y)."""
        cabecera = Header(frame_id='world_ned', stamp=self.get_clock().now().to_msg())
        self.pub_mapa.publish(create_cloud_xyz32(cabecera, np.asarray(mapa, np.float32)))
        msg = PoseArray(header=cabecera)
        for x, y in objetos:
            pose = Pose()
            pose.position.x, pose.position.y = float(x), float(y)
            pose.orientation.w = 1.0
            msg.poses.append(pose)
        self.pub_objetos.publish(msg)


def main():
    ejecutar(Ejercicio4)
