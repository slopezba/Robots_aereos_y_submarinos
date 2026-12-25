"""Utilidades de ROS comunes a los nodos auxiliares."""

import math

import rclpy
from controller_manager_msgs.srv import SwitchController
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.signals import SignalHandlerOptions

from uji_escenarios import escenario

QOS_FIJO = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


class NodoEscenario(Node):
    """Nodo que conoce la semilla del ejercicio lanzado."""

    def __init__(self, nombre, ejercicio=None):
        super().__init__(nombre)
        self.ejercicio = ejercicio or self.declare_parameter('ejercicio', 0).value
        self.semilla = self.declare_parameter('semilla', 0).value
        config = self.declare_parameter('config', '').value
        self.escenario = escenario.cargar(self.ejercicio, self.semilla, config or None)

    def ahora(self):
        return self.get_clock().now().nanoseconds * 1e-9


def ejecutar(clase):
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    nodo = clase()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


def normalizar(angulo):
    return math.atan2(math.sin(angulo), math.cos(angulo))


def rpy_a_cuaternion(r, p, y):
    cr, sr = math.cos(r / 2), math.sin(r / 2)
    cp, sp = math.cos(p / 2), math.sin(p / 2)
    cy, sy = math.cos(y / 2), math.sin(y / 2)
    return (sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy, cr * cp * cy + sr * sp * sy)


def activar_controladores(nodo, robot, controladores):
    """Activa los controladores de SURA indicados, en orden. Bloquea hasta terminar."""
    cliente = nodo.create_client(
        SwitchController, f'/{robot}/controller/controller_manager/switch_controller')
    while rclpy.ok() and not cliente.wait_for_service(timeout_sec=2.0):
        nodo.get_logger().info(f'Esperando a los controladores de {robot}...')
    for nombre in controladores:
        peticion = SwitchController.Request()
        peticion.activate_controllers = [nombre]
        peticion.strictness = SwitchController.Request.BEST_EFFORT
        futuro = cliente.call_async(peticion)
        rclpy.spin_until_future_complete(nodo, futuro)
        if not futuro.result().ok:
            nodo.get_logger().error(f'No se ha podido activar {nombre}')
