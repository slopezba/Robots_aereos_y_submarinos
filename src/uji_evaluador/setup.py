from setuptools import setup

package_name = 'uji_evaluador'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Robots aéreos y submarinos, UJI',
    maintainer_email='asignatura@example.com',
    description='Evaluador de los ejercicios de robótica marina de la UJI',
    license='Sin definir',
    entry_points={'console_scripts': [
        'evaluar = uji_evaluador.evaluar:main',
        'grabar = uji_evaluador.grabar:main',
    ]},
)
