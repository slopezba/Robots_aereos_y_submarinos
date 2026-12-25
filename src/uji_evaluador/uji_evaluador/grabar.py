"""Graba en un rosbag los tópicos que necesita el evaluador.

ros2 run uji_evaluador grabar --ejercicio 1 --bag entregas/ej1_semilla3
"""

import argparse
import os

from uji_evaluador.evaluar import TOPICOS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ejercicio', type=int, choices=TOPICOS, required=True)
    parser.add_argument('--bag', required=True)
    args = parser.parse_args()
    if os.path.exists(args.bag):
        parser.error(f'{args.bag} ya existe; usa otro nombre')
    os.makedirs(os.path.dirname(os.path.abspath(args.bag)), exist_ok=True)
    orden = ['ros2', 'bag', 'record', '-s', 'sqlite3', '-o', args.bag, *TOPICOS[args.ejercicio]]
    os.execvp(orden[0], orden)
