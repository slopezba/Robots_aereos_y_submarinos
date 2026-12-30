"""Evalúa un rosbag y escribe las métricas y una gráfica.

ros2 run uji_evaluador evaluar --ejercicio 1 --semilla 3 --bag entregas/ej1_semilla3
"""

import argparse
import json
from pathlib import Path

import numpy as np

from uji_escenarios import escenario as esc
from uji_evaluador import metricas

NAV_BARCO, NAV_ROV = '/blueboat/navigator/navigation', '/bluerov/navigator/navigation'
MANDO_BARCO = '/blueboat/controller/thruster_setpoints_sim'
TOPICOS = {
    1: [NAV_BARCO, MANDO_BARCO, '/ej1/ruta'],
    2: [NAV_ROV],
    3: [NAV_ROV, '/ej3/odometria', '/ej3/dvl'],
    4: [NAV_BARCO, '/ej4/mapa', '/ej4/objetos'],
    5: [NAV_ROV, NAV_BARCO, '/ej5/enlace/blueboat'],
}


def _exigir(datos, *topicos):
    for topico in topicos:
        if not datos[topico]:
            raise SystemExit(f'El rosbag no tiene mensajes en {topico}')


def evaluar(ejercicio, semilla, bag, config=None):
    """Devuelve (métricas, función que dibuja la gráfica)."""
    from uji_evaluador import bolsa
    datos = esc.cargar(ejercicio, semilla, config)
    m = bolsa.leer(bag, TOPICOS[ejercicio])

    if ejercicio == 1:
        _exigir(m, NAV_BARCO)
        t, pose = bolsa.navegacion(m[NAV_BARCO])
        t_mando = np.array([a for a, _ in m[MANDO_BARCO]])
        mando = np.array([list(b.data) for _, b in m[MANDO_BARCO]])
        puntos = np.array(datos['ruta']['xy'])
        res, (te, e) = metricas.seguimiento_ruta(t, pose[:, :2], puntos, datos['radio_paso'],
                                                 t_mando, mando)

        def dibujar(ejes):
            _planta(ejes[0], [(pose[:, :2], 'BlueBoat')], puntos)
            _serie(ejes[1], te, [(e, 'Error lateral')], 'm')
    elif ejercicio == 2:
        _exigir(m, NAV_ROV)
        t, pose = bolsa.navegacion(m[NAV_ROV])
        res, (te, e, er) = metricas.aproximacion(t, pose, datos['marcador'],
                                                 datos['distancia_objetivo'])

        def dibujar(ejes):
            _serie(ejes[0], te, [(e, 'Error de posición')], 'm')
            _serie(ejes[1], te, [(er, 'Error de rumbo')], 'grados')
    elif ejercicio == 3:
        _exigir(m, NAV_ROV, '/ej3/odometria')
        t, pose = bolsa.navegacion(m[NAV_ROV])
        te, est, cov = bolsa.odometria(m['/ej3/odometria'])
        # El corte se reconoce por el mayor hueco entre medidas del DVL.
        corte = None
        td = np.array([a for a, _ in m['/ej3/dvl']])
        if len(td) > 1 and np.diff(td).max() > 0.8 * datos['dvl']['corte_duracion_s']:
            i = int(np.diff(td).argmax())
            corte = (td[i], td[i + 1])
        res, (tr, h, r) = metricas.localizacion(te, est, cov, t, pose, corte)

        def dibujar(ejes):
            _planta(ejes[0], [(pose[:, :2], 'Real'), (est[:, :2], 'Estimada')])
            _serie(ejes[1], tr, [(h, 'Error horizontal')], 'm')
            if corte:
                ejes[1].axvspan(corte[0] - te[0], corte[1] - te[0], color='0.88',
                                label='Corte del DVL')
                ejes[1].legend(frameon=False)
    elif ejercicio == 4:
        _exigir(m, NAV_BARCO, '/ej4/mapa')
        from sensor_msgs_py.point_cloud2 import read_points
        t, pose = bolsa.navegacion(m[NAV_BARCO])
        nube = read_points(m['/ej4/mapa'][-1][1], field_names=('x', 'y', 'z'))
        mapa = np.column_stack([nube['x'], nube['y'], nube['z']])
        objetos = ([[p.position.x, p.position.y] for p in m['/ej4/objetos'][-1][1].poses]
                   if m['/ej4/objetos'] else [])
        res, (mapa, encontrados, verdad) = metricas.batimetria(datos, mapa, objetos,
                                                               pose[:, :2], t)

        def dibujar(ejes):
            color = ejes[0].scatter(mapa[:, 1], mapa[:, 0], c=mapa[:, 2], s=6, cmap='viridis_r')
            ejes[0].figure.colorbar(color, ax=ejes[0], label='Profundidad (m)')
            ejes[0].plot(verdad[:, 1], verdad[:, 0], 'o', mfc='none', mec='red', ms=12,
                         label='Objetos reales')
            if len(encontrados):
                ejes[0].plot(encontrados[:, 1], encontrados[:, 0], 'x', color='black',
                             label='Detectados')
            ejes[0].legend(loc='upper right', fontsize=8)
            _ejes_planta(ejes[0])
            _planta(ejes[1], [(pose[:, :2], 'BlueBoat')])
    else:
        _exigir(m, NAV_ROV, NAV_BARCO)
        t, rov = bolsa.navegacion(m[NAV_ROV])
        tb, barco = bolsa.navegacion(m[NAV_BARCO])
        if np.hypot(*np.ptp(barco[:, :2], axis=0)) < 2.0:
            raise SystemExit('El BlueBoat no se ha movido: llama a /ej5/empezar tras lanzar '
                             'la grabación')
        f = datos['formacion']
        res, (te, h, v) = metricas.formacion(t, rov[:, :3], tb, barco[:, [0, 1, 3]],
                                             f['detras'], f['profundidad'])

        def dibujar(ejes):
            _planta(ejes[0], [(barco[:, :2], 'BlueBoat'), (rov[:, :2], 'BlueROV2')])
            _serie(ejes[1], te, [(h, 'Error horizontal'), (v, 'Error de profundidad')], 'm')
    return {'ejercicio': ejercicio, 'semilla': semilla, **res}, dibujar


def _ejes_planta(eje):
    eje.set_aspect('equal')
    eje.set_xlabel('Este, y (m)')
    eje.set_ylabel('Norte, x (m)')


def _planta(eje, trayectorias, puntos=None):
    if puntos is not None:
        eje.plot(puntos[:, 1], puntos[:, 0], 'o--', color='0.6', label='Ruta')
    for (xy, nombre), color in zip(trayectorias, ('#0b6e99', '#d9730d')):
        eje.plot(xy[:, 1], xy[:, 0], color=color, label=nombre)
    eje.legend(frameon=False)
    _ejes_planta(eje)


def _serie(eje, t, series, unidad):
    for (v, nombre), color in zip(series, ('#0b6e99', '#d9730d')):
        eje.plot(t, v, color=color, label=nombre)
    eje.set_xlabel('Tiempo (s)')
    eje.set_ylabel(unidad)
    eje.grid(alpha=0.3)
    eje.legend(frameon=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ejercicio', type=int, choices=TOPICOS, required=True)
    parser.add_argument('--semilla', type=int, required=True,
                        help='La misma con la que se lanzó el ejercicio')
    parser.add_argument('--bag', type=Path, required=True)
    parser.add_argument('--config', help='YAML alternativo, si se usó al lanzar')
    parser.add_argument('--salida', type=Path, default=Path('entregas/resultados'))
    args = parser.parse_args()

    resultado, dibujar = evaluar(args.ejercicio, args.semilla, args.bag, args.config)
    args.salida.mkdir(parents=True, exist_ok=True)
    base = args.salida / args.bag.resolve().name
    texto = json.dumps(resultado, indent=2, ensure_ascii=False,
                       default=float).replace('NaN', 'null')
    base.with_suffix('.json').write_text(texto + '\n', encoding='utf-8')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    figura, ejes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    dibujar(ejes)
    figura.suptitle(f'Ejercicio {args.ejercicio}, semilla {args.semilla}')
    figura.savefig(base.with_suffix('.png'), dpi=150)
    print(texto)
    print(f'Guardado en {base}.json y {base}.png')
