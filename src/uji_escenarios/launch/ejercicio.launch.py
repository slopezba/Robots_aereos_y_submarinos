"""Lanza el simulador, los robots y los nodos auxiliares de un ejercicio.

ros2 launch uji_escenarios ejercicio.launch.py ejercicio:=1 semilla:=3
"""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory as compartido
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from uji_escenarios.generador import generar

AUXILIARES = {1: ['ruta'], 2: ['camara'], 3: ['sensores', 'piloto'], 4: ['zona'],
              5: ['enlace', 'piloto']}
RVIZ = {1: 'challenge1', 2: 'challenge2', 3: 'challenge2', 4: 'challenge1', 5: 'challenge3'}


def incluir(paquete, fichero, argumentos):
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(str(Path(compartido(paquete)) / 'launch' / fichero)),
        launch_arguments=argumentos.items())


def preparar(context):
    def arg(nombre):
        return LaunchConfiguration(nombre).perform(context)

    ejercicio, semilla, config = int(arg('ejercicio')), int(arg('semilla')), arg('config')
    grafico = arg('grafico') == 'true'
    escena, robots, _ = generar(ejercicio, semilla, config or None,
                                resolucion=float(arg('resolucion')), camaras=grafico)

    simulador = {'simulation_data': str(Path(compartido('roscon2026_stonefish')) / 'data'),
                 'scenario_desc': escena,
                 'simulation_rate': '100.0' if 'blueboat' in robots else '50.0'}
    if grafico:
        simulador.update(window_res_x=arg('ventana').split('x')[0],
                         window_res_y=arg('ventana').split('x')[1],
                         rendering_quality=arg('calidad'))
    acciones = [incluir('stonefish_ros2', 'stonefish_simulator.launch.py' if grafico
                        else 'stonefish_simulator_nogpu.launch.py', simulador)]

    for robot in robots:
        acciones.append(Node(
            package='roscon2026_stonefish', executable='battery_status_simulated',
            name=f'bateria_{robot}',
            parameters=[{'battery_topic': f'/{robot}/stonefish/sensors/battery',
                         'thruster_topics': [f'/{robot}/controller/thruster_setpoints_sim'],
                         'battery_frame_id': f'{robot}/battery'}]))
        acciones.append(incluir('sura_bringup', 'sura_bringup.launch.py',
                                {'robot_namespace': robot}))
    if 'bluerov' in robots:
        acciones.append(Node(
            package='roscon2026_stonefish', executable='dvl_to_twist_node', name='dvl_a_twist',
            parameters=[{'input_topic': '/bluerov/stonefish/sensors/dvl_sim',
                         'output_topic': '/bluerov/stonefish/sensors/dvl'}]))
        acciones.append(Node(
            package='roscon2026_stonefish', executable='leak_sensors_simulated', name='fugas',
            parameters=[{'leak_topic': '/bluerov/stonefish/sensors/leak',
                         'sensor_frames': ['bluerov/main_cylinder', 'bluerov/battery_cylinder'],
                         'leak_detected': [False, False]}]))

    auxiliares = list(AUXILIARES[ejercicio])
    if not grafico and ejercicio in (2, 3):
        auxiliares.append('camara_sintetica')
    for nodo in auxiliares:
        parametros = {'semilla': semilla, 'config': config}
        if nodo in ('piloto', 'camara_sintetica'):
            parametros['ejercicio'] = ejercicio
        if nodo == 'camara_sintetica':
            parametros['resolucion'] = float(arg('resolucion'))
        acciones.append(Node(package='uji_escenarios', executable=nodo, output='screen',
                             parameters=[parametros]))
    if arg('teleop') == 'true':
        acciones.append(incluir('roscon2026_bringup', 'sura_teleop_keyboard.launch.py',
                                {'robot_namespaces': ','.join(robots)}))
    if arg('rviz') == 'true':
        acciones.append(incluir('roscon2026_bringup', 'sura_gcs.launch.py', {
            'robot_namespace': robots[0], 'use_sim_time': 'false',
            'rviz_config_file': str(Path(compartido('roscon2026_bringup')) / 'config' / 'rviz'
                                    / f'{RVIZ[ejercicio]}.rviz')}))
    return acciones


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('ejercicio', choices=['1', '2', '3', '4', '5']),
        DeclareLaunchArgument('semilla', default_value='0',
                              description='Cada número genera un escenario distinto'),
        DeclareLaunchArgument('config', default_value='',
                              description='YAML alternativo con los parámetros'),
        DeclareLaunchArgument('rviz', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('teleop', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('grafico', default_value='true', choices=['true', 'false'],
                              description='false: sin ventana ni GPU; las cámaras se dibujan con OpenCV'),
        DeclareLaunchArgument('calidad', default_value='high',
                              choices=['low', 'medium', 'high']),
        DeclareLaunchArgument('ventana', default_value='1200x800'),
        DeclareLaunchArgument('resolucion', default_value='1.0',
                              description='Escala de la imagen de las cámaras, p. ej. 0.5'),
        OpaqueFunction(function=preparar),
    ])
