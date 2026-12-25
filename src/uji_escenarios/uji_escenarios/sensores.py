"""Ejercicio 3: sensores realistas del BlueROV2.

Los sensores del BlueROV2 en la escena original no tienen ruido. Este nodo
parte del estado del simulador y publica en /ej3/* medidas con ruido, sesgo,
error de escala, valores atípicos, un corte del DVL y una cámara inferior que
solo ve el fondo a ratos.
"""

import numpy as np
from geometry_msgs.msg import TwistWithCovarianceStamped
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, FluidPressure, Image, Imu
from sura_msgs.msg import Navigator

from uji_escenarios.ros import NodoEscenario, ejecutar, rpy_a_cuaternion

DENSIDAD, GRAVEDAD = 1000.0, 9.81


class Sensores(NodoEscenario):
    def __init__(self):
        super().__init__('sensores', 3)
        self.rng = np.random.default_rng(self.semilla)
        self.estado = None
        self.inicio = None
        self.ultima_imagen = 0.0
        self.create_subscription(Navigator, '/bluerov/navigator/navigation',
                                 self.guardar, 10)
        self.pub_imu = self.create_publisher(Imu, '/ej3/imu', qos_profile_sensor_data)
        self.pub_dvl = self.create_publisher(TwistWithCovarianceStamped, '/ej3/dvl',
                                             qos_profile_sensor_data)
        self.pub_presion = self.create_publisher(FluidPressure, '/ej3/presion',
                                                 qos_profile_sensor_data)
        self.pub_imagen = self.create_publisher(Image, '/ej3/camara/image_raw',
                                                qos_profile_sensor_data)
        self.pub_info = self.create_publisher(CameraInfo, '/ej3/camara/camera_info',
                                              qos_profile_sensor_data)
        self.create_subscription(Image, '/bluerov/stonefish/down_camera/image_color',
                                 self.imagen, qos_profile_sensor_data)
        self.create_subscription(CameraInfo, '/bluerov/stonefish/down_camera/camera_info',
                                 self.pub_info.publish, qos_profile_sensor_data)
        self.create_timer(1.0 / self.escenario['imu']['frecuencia'], self.imu)
        self.create_timer(1.0 / self.escenario['dvl']['frecuencia'], self.dvl)
        self.create_timer(1.0 / self.escenario['presion']['frecuencia'], self.presion)

    def guardar(self, msg):
        self.estado = msg
        self.inicio = self.inicio or self.ahora()

    def imagen(self, msg):
        p = self.escenario['camara']
        ahora = self.ahora()
        if self.inicio is None or ahora - self.ultima_imagen < 0.95 / p['frecuencia']:
            return
        if (ahora - self.inicio) % (p['visible_s'] + p['turbia_s']) > p['visible_s']:
            return
        self.ultima_imagen = ahora
        self.pub_imagen.publish(msg)

    def imu(self):
        if self.estado is None:
            return
        p = self.escenario['imu']
        giro = self.estado.body_velocity.angular
        msg = Imu()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'bluerov/base_link'
        ruido = self.rng.normal(0.0, p['ruido_giro'], 3)
        msg.angular_velocity.x = giro.x + ruido[0]
        msg.angular_velocity.y = giro.y + ruido[1]
        msg.angular_velocity.z = giro.z + p['sesgo_giro'] + ruido[2]
        actitud = self.rng.normal(0.0, p['ruido_actitud'], 2)
        o = msg.orientation
        o.x, o.y, o.z, o.w = rpy_a_cuaternion(self.estado.rpy.x + actitud[0],
                                              self.estado.rpy.y + actitud[1], 0.0)
        for i in (0, 4, 8):
            msg.angular_velocity_covariance[i] = p['ruido_giro'] ** 2
        msg.orientation_covariance[0] = msg.orientation_covariance[4] = p['ruido_actitud'] ** 2
        msg.orientation_covariance[8] = 1e6      # la IMU no da rumbo
        msg.linear_acceleration_covariance[0] = -1.0  # sin acelerómetro
        self.pub_imu.publish(msg)

    def dvl(self):
        if self.estado is None:
            return
        p = self.escenario['dvl']
        t = self.ahora() - self.inicio
        if 0.0 <= t - p['corte_inicio_s'] < p['corte_duracion_s']:
            return
        v = self.estado.body_velocity.linear
        medida = p['escala'] * np.array([v.x, v.y, v.z]) + self.rng.normal(0.0, p['ruido'], 3)
        if self.rng.random() < p['prob_atipico']:
            medida += self.rng.choice([-1.0, 1.0], 3) * p['atipico']
        msg = TwistWithCovarianceStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'bluerov/base_link'
        linear = msg.twist.twist.linear
        linear.x, linear.y, linear.z = (float(m) for m in medida)
        for i in (0, 7, 14):
            msg.twist.covariance[i] = p['ruido'] ** 2
        self.pub_dvl.publish(msg)

    def presion(self):
        if self.estado is None:
            return
        p = self.escenario['presion']
        msg = FluidPressure()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'bluerov/base_link'
        z = self.estado.position.position.z
        msg.fluid_pressure = DENSIDAD * GRAVEDAD * z + float(self.rng.normal(0.0, p['ruido']))
        msg.variance = p['ruido'] ** 2
        self.pub_presion.publish(msg)


def main():
    ejecutar(Sensores)
