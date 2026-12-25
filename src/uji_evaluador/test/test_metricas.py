import math

import numpy as np
import pytest

from uji_escenarios import escenario as esc
from uji_evaluador import metricas


def test_ruta_paralela_da_su_desplazamiento():
    x = np.linspace(0.0, 20.0, 400)
    xy = np.column_stack([x, np.full_like(x, 0.5)])
    res, _ = metricas.seguimiento_ruta(x, xy, [(0, 0), (10, 0), (20, 0)], 1.5)
    assert res['puntos_alcanzados'] == 2
    assert res['error_lateral_rms_m'] == pytest.approx(0.5, abs=0.01)


def test_aproximacion_perfecta():
    marcador = {'posicion': [5.0, 0.0, 2.0], 'normal': [-1.0, 0.0]}
    t = np.linspace(0, 40, 400)
    pose = np.tile([4.0 - metricas.CAMARA_ADELANTE, 0.0, 2.0 - metricas.CAMARA_ABAJO, 0.0],
                   (len(t), 1))
    res, _ = metricas.aproximacion(t, pose, marcador, 1.0)
    assert res['error_posicion_final_rms_m'] == pytest.approx(0.0, abs=1e-9)
    assert res['permanencia_final'] == 1.0


def test_nees_coherente_con_la_covarianza():
    rng = np.random.default_rng(0)
    t = np.linspace(0, 100, 5000)
    ref = np.zeros((len(t), 4))
    est = rng.normal(0.0, 0.1, ref.shape)
    cov = np.tile(np.eye(4) * 0.01, (len(t), 1, 1))
    res, _ = metricas.localizacion(t, est, cov, t, ref)
    assert res['nees_dentro_95'] == pytest.approx(0.95, abs=0.02)
    res, _ = metricas.localizacion(t, est, cov / 100, t, ref)
    assert res['nees_dentro_95'] < 0.1


def test_mapa_perfecto():
    datos = esc.cargar(4, 0)
    x, y = np.meshgrid(np.arange(0.5, 40), np.arange(-11.5, 12))
    x, y = x.ravel(), y.ravel()
    mapa = np.column_stack([x, y, esc.profundidad_fondo(datos, x, y)])
    objetos = [(o['x'], o['y']) for o in datos['objetos']] + [(-50.0, 0.0)]
    t = np.linspace(0, 10, 10)
    res, _ = metricas.batimetria(datos, mapa, objetos, np.zeros((10, 2)), t)
    assert res['cobertura'] == 1.0
    assert res['error_mapa_rms_m'] < 1e-6
    assert res['objetos_encontrados'] == res['objetos_totales']
    assert res['falsos_positivos'] == 1


def test_formacion_perfecta():
    t = np.linspace(0, 100, 1000)
    barco = np.column_stack([0.4 * t, np.zeros_like(t), np.zeros_like(t)])
    rov = np.column_stack([0.4 * t - 2.0, np.zeros_like(t), np.full_like(t, 3.0)])
    res, _ = metricas.formacion(t, rov, t, barco, 2.0, 3.0)
    assert res['error_horizontal_rms_m'] == pytest.approx(0.0, abs=1e-9)
    assert math.isclose(res['tiempo_en_formacion'], 1.0)
