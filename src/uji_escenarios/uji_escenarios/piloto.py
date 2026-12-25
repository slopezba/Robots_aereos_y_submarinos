"""Mueve el robot que no controla el alumno.

Ejercicio 3: el BlueROV2 recorre el tanque. Ejercicio 5: el BlueBoat sigue su
ruta. Usa los controladores de velocidad de SURA y el estado del simulador.
"""

import math

from controller_manager_msgs.srv import SwitchController
from std_srvs.srv import Trigger
from sura_msgs.msg import Navigator, SuraVelocityCommand

from uji_escenarios.ros import NodoEscenario, ejecutar, normalizar


class Piloto(NodoEscenario):
    def __init__(self):
        super().__init__('piloto')
        ejercicio = self.ejercicio
        self.robot = 'bluerov' if ejercicio == 3 else 'blueboat'
        self.estado = None
        self.indice = 0
        self.activo = False
        self.pendiente = False
        if ejercicio == 3:
            # Barrido del tanque con los marcadores del fondo a la vista solo a ratos.
            self.puntos = [(-3.0, -2.0), (4.0, -2.0), (4.0, 0.0), (-3.0, 0.0),
                           (-3.0, 2.0), (4.0, 2.0), (4.0, -2.0), (-3.0, 2.0)]
            self.velocidad = self.escenario['piloto']['velocidad']
        else:
            self.puntos = [tuple(p) for p in self.escenario['ruta']['xy'][1:]]
            self.velocidad = self.escenario['velocidad_barco']
        self.pub = self.create_publisher(
            SuraVelocityCommand, f'/{self.robot}/controller/arbitrator/velocity', 10)
        self.create_subscription(Navigator, f'/{self.robot}/navigator/navigation',
                                 self.guardar, 10)
        self.cambio = self.create_client(
            SwitchController, f'/{self.robot}/controller/controller_manager/switch_controller')
        self.create_service(Trigger, f'/ej{ejercicio}/empezar', self.empezar)
        self.create_timer(0.05, self.paso)
        self.get_logger().info(
            f'Listo. Empieza con: ros2 service call /ej{ejercicio}/empezar std_srvs/srv/Trigger')

    def guardar(self, msg):
        self.estado = msg

    def empezar(self, _, respuesta):
        # Si el robot aún está arrancando, el recorrido empieza en cuanto esté listo.
        self.pendiente = True
        respuesta.success = True
        respuesta.message = 'El recorrido empieza en cuanto el robot esté listo'
        return respuesta

    def arrancar(self):
        self.pendiente = False
        # En el BlueROV2, body_velocity actúa a través de depth_hold.
        cadena = ['body_force', 'depth_hold', 'body_velocity']
        if self.robot == 'blueboat':
            cadena.remove('depth_hold')
        for controlador in cadena:
            peticion = SwitchController.Request()
            peticion.activate_controllers = [controlador]
            peticion.strictness = SwitchController.Request.BEST_EFFORT
            self.cambio.call_async(peticion)
        self.indice = 0
        self.activo = True
        self.get_logger().info('Recorrido iniciado')

    def paso(self):
        if self.pendiente and self.estado is not None and self.cambio.service_is_ready():
            self.arrancar()
        if not self.activo or self.estado is None:
            return
        p, rumbo = self.estado.position.position, self.estado.rpy.z
        msg = SuraVelocityCommand()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.requester, msg.controller, msg.priority = 'piloto', 'body_velocity', 80
        terminado = self.indice >= len(self.puntos)
        x, y = self.puntos[min(self.indice, len(self.puntos) - 1)]
        dx, dy = x - p.x, y - p.y
        distancia = math.hypot(dx, dy)
        error = normalizar(math.atan2(dy, dx) - rumbo)
        if not terminado and distancia < (0.4 if self.ejercicio == 3 else 1.5):
            self.indice += 1
            if self.indice == len(self.puntos):
                self.get_logger().info('Recorrido terminado')
        v = msg.velocity
        if self.ejercicio == 3:
            z = self.escenario['piloto']['profundidad']
            v.linear.z = max(-0.2, min(0.2, 0.6 * (z - p.z)))
        if not terminado:
            v.linear.x = self.velocidad * max(0.0, math.cos(error)) ** 2
            v.angular.z = max(-0.4, min(0.4, 0.8 * error))
        self.pub.publish(msg)


def main():
    ejecutar(Piloto)
