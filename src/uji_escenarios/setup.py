from glob import glob

from setuptools import setup

package_name = 'uji_escenarios'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Robots aéreos y submarinos, UJI',
    maintainer_email='asignatura@example.com',
    description='Escenarios de los ejercicios de robótica marina de la UJI',
    license='Sin definir',
    entry_points={'console_scripts': [
        f'{nodo} = uji_escenarios.{nodo}:main'
        for nodo in ('ruta', 'camara', 'sensores', 'piloto', 'zona', 'enlace',
                     'camara_sintetica')
    ]},
)
