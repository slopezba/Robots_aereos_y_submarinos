import math

import pytest

from uji_escenarios import escenario as esc


@pytest.mark.parametrize('ejercicio', range(1, 6))
def test_la_semilla_fija_el_escenario(ejercicio):
    assert esc.cargar(ejercicio, 4) == esc.cargar(ejercicio, 4)
    assert esc.cargar(ejercicio, 4) != esc.cargar(ejercicio, 5)


@pytest.mark.parametrize('semilla', range(20))
def test_ruta_dentro_de_limites(semilla):
    ruta = esc.cargar(1, semilla)['ruta']
    puntos = ruta['xy']
    assert len(puntos) == ruta['puntos'] + 1
    for (ax, ay), (bx, by) in zip(puntos, puntos[1:]):
        assert math.hypot(bx - ax, by - ay) == pytest.approx(ruta['separacion'], abs=0.01)


@pytest.mark.parametrize('semilla', range(20))
def test_marcador_en_la_pared_y_robot_dentro(semilla):
    datos = esc.cargar(2, semilla)
    x, y, _ = datos['marcador']['posicion']
    assert abs(x) <= esc.TANQUE_X and abs(y) <= esc.TANQUE_Y
    rx, ry, _ = datos['robot']['posicion']
    nx, ny = datos['marcador']['normal']
    # El robot empieza delante del marcador, a más de 1 m de la pared.
    assert (rx - x) * nx + (ry - y) * ny > 1.0


@pytest.mark.parametrize('semilla', range(20))
def test_objetos_separados_y_en_la_zona(semilla):
    datos = esc.cargar(4, semilla)
    objetos, zona = datos['objetos'], datos['zona']
    assert 3 <= len(objetos) <= 6
    for i, a in enumerate(objetos):
        assert 0 < a['x'] < zona['largo'] and abs(a['y']) < zona['ancho'] / 2
        for b in objetos[:i]:
            assert math.hypot(a['x'] - b['x'], a['y'] - b['y']) >= 7.0
