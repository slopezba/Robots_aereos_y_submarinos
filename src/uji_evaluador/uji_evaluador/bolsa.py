"""Lectura de rosbags."""

import math

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message


def leer(ruta, topicos):
    """Devuelve {tópico: [(tiempo en s, mensaje), ...]}."""
    lector = rosbag2_py.SequentialReader()
    lector.open(rosbag2_py.StorageOptions(uri=str(ruta), storage_id='sqlite3'),
                rosbag2_py.ConverterOptions('', ''))
    tipos = {t.name: get_message(t.type) for t in lector.get_all_topics_and_types()
             if t.name in topicos}
    datos = {t: [] for t in topicos}
    if tipos:
        lector.set_filter(rosbag2_py.StorageFilter(topics=list(tipos)))
        while lector.has_next():
            topico, crudo, t = lector.read_next()
            if topico in tipos:
                datos[topico].append((t * 1e-9, deserialize_message(crudo, tipos[topico])))
    return datos


def rumbo(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y ** 2 + q.z ** 2))


def navegacion(mensajes):
    """sura_msgs/Navigator -> tiempos y matriz x, y, z, rumbo."""
    t = np.array([m[0] for m in mensajes])
    pose = np.array([[m.position.position.x, m.position.position.y, m.position.position.z,
                      m.rpy.z] for _, m in mensajes])
    return t, pose


def odometria(mensajes):
    """nav_msgs/Odometry -> tiempos (de la cabecera), pose y covarianza."""
    t, pose, cov = [], [], []
    for _, m in mensajes:
        p = m.pose.pose
        t.append(m.header.stamp.sec + m.header.stamp.nanosec * 1e-9)
        pose.append([p.position.x, p.position.y, p.position.z, rumbo(p.orientation)])
        c = np.array(m.pose.covariance).reshape(6, 6)
        cov.append(c[np.ix_([0, 1, 2, 5], [0, 1, 2, 5])])
    return np.array(t), np.array(pose), np.array(cov)
