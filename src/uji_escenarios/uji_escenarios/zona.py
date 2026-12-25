"""Ejercicio 4: publica el rectángulo que hay que cartografiar."""

from geometry_msgs.msg import Point32, PolygonStamped

from uji_escenarios.ros import NodoEscenario, QOS_FIJO, ejecutar


class Zona(NodoEscenario):
    def __init__(self):
        super().__init__('zona', 4)
        publicador = self.create_publisher(PolygonStamped, '/ej4/zona', QOS_FIJO)
        largo, ancho = self.escenario['zona']['largo'], self.escenario['zona']['ancho']
        msg = PolygonStamped()
        msg.header.frame_id = 'world_ned'
        msg.header.stamp = self.get_clock().now().to_msg()
        for x, y in ((0.0, -ancho / 2), (largo, -ancho / 2), (largo, ancho / 2), (0.0, ancho / 2)):
            msg.polygon.points.append(Point32(x=x, y=y, z=0.0))
        publicador.publish(msg)


def main():
    ejecutar(Zona)
