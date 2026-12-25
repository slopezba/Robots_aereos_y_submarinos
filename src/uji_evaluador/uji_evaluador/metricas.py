"""Métricas de cada ejercicio. Solo usa NumPy, para poder probarlas sin ROS."""

import math

import numpy as np

from uji_escenarios import escenario as esc


def normalizar(a):
    return np.arctan2(np.sin(a), np.cos(a))


def rms(v):
    v = np.asarray(v, float)
    return float(np.sqrt(np.mean(v ** 2))) if v.size else math.nan


def interpolar(t, t_ref, valores):
    """Interpola columnas (N, k) de t_ref en los instantes t."""
    return np.column_stack([np.interp(t, t_ref, c) for c in np.asarray(valores).T])


def distancia_a_tramo(p, a, b):
    """Distancia con signo de los puntos p (N, 2) al segmento a-b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    s = np.clip(((p - a) @ d) / (d @ d), 0.0, 1.0)
    resto = p - (a + s[:, None] * d)
    signo = np.sign(d[0] * resto[:, 1] - d[1] * resto[:, 0])
    return signo * np.hypot(resto[:, 0], resto[:, 1])


def seguimiento_ruta(t, xy, puntos, radio, t_mando=None, mando=None):
    """Ejercicio 1. El tramo activo avanza al entrar en el radio de cada punto."""
    puntos = np.asarray(puntos, float)
    errores, tramo, i_inicio, tiempos = [], 1, None, []
    desplazado = np.hypot(*(xy - xy[0]).T) > 0.3
    i_inicio = int(np.argmax(desplazado)) if desplazado.any() else 0
    i = i_inicio
    for i in range(i_inicio, len(t)):
        # Tras cambiar de tramo, el barco aún está sobre el anterior: cuenta el más cercano.
        candidatos = [distancia_a_tramo(xy[i:i + 1], puntos[k - 1], puntos[k])[0]
                      for k in range(max(1, tramo - 1), tramo + 1)]
        errores.append(min(candidatos, key=abs))
        if np.hypot(*(xy[i] - puntos[tramo])) < radio:
            tiempos.append(float(t[i] - t[i_inicio]))
            tramo += 1
            if tramo == len(puntos):
                break
    fin = i
    resultado = {
        'puntos_alcanzados': len(tiempos),
        'puntos_totales': len(puntos) - 1,
        'error_lateral_rms_m': rms(errores),
        'error_lateral_max_m': float(np.max(np.abs(errores))) if errores else math.nan,
        'tiempo_s': float(t[fin] - t[i_inicio]),
    }
    if mando is not None and len(mando):
        dentro = (t_mando >= t[i_inicio]) & (t_mando <= t[fin])
        resultado['esfuerzo_medio'] = float(np.mean(np.abs(mando[dentro]))) if dentro.any() else math.nan
    return resultado, (t[i_inicio:fin + 1] - t[i_inicio], np.asarray(errores))


CAMARA_ADELANTE = 0.18   # m, de la base del BlueROV2 a la cámara frontal
CAMARA_ABAJO = -0.03


def aproximacion(t, pose, marcador, distancia, final_s=30.0):
    """Ejercicio 2. pose: x, y, z, rumbo de la base del robot."""
    n = np.asarray(marcador['normal'], float)
    objetivo = np.asarray(marcador['posicion'], float) + distancia * np.array([n[0], n[1], 0.0])
    rumbo = math.atan2(-n[1], -n[0])
    camara = np.column_stack([pose[:, 0] + CAMARA_ADELANTE * np.cos(pose[:, 3]),
                              pose[:, 1] + CAMARA_ADELANTE * np.sin(pose[:, 3]),
                              pose[:, 2] + CAMARA_ABAJO])
    error = np.linalg.norm(camara - objetivo, axis=1)
    error_rumbo = np.abs(normalizar(pose[:, 3] - rumbo))
    dentro = (error < 0.3) & (error_rumbo < math.radians(10.0))
    final = t > t[-1] - final_s
    resultado = {
        'tiempo_hasta_objetivo_s': float(t[np.argmax(dentro)] - t[0]) if dentro.any() else None,
        'error_posicion_final_rms_m': rms(error[final]),
        'error_rumbo_final_rms_deg': math.degrees(rms(error_rumbo[final])),
        'permanencia_final': float(np.mean(dentro[final])),
        'duracion_s': float(t[-1] - t[0]),
    }
    return resultado, (t - t[0], error, np.degrees(error_rumbo))


def localizacion(t_est, est, cov, t_ref, ref, corte=None, espera=10.0):
    """Ejercicio 3. est y ref: x, y, z, rumbo. cov: (N, 4, 4) o None."""
    dentro = (t_est >= t_ref[0]) & (t_est <= t_ref[-1])
    t_est, est = t_est[dentro], est[dentro]
    verdad = interpolar(t_est, t_ref, np.column_stack([ref[:, :3], np.unwrap(ref[:, 3])]))
    error = est - verdad
    error[:, 3] = normalizar(error[:, 3])
    horizontal = np.hypot(error[:, 0], error[:, 1])
    vale = t_est - t_est[0] > espera
    resultado = {
        'error_horizontal_rms_m': rms(horizontal[vale]),
        'error_horizontal_max_m': float(horizontal[vale].max()) if vale.any() else math.nan,
        'error_vertical_rms_m': rms(error[vale, 2]),
        'error_rumbo_rms_deg': math.degrees(rms(error[vale, 3])),
        'frecuencia_hz': float((len(t_est) - 1) / (t_est[-1] - t_est[0])),
    }
    if corte is not None:
        en_corte = (t_est >= corte[0]) & (t_est <= corte[1])
        resultado['error_horizontal_max_en_corte_m'] = (
            float(horizontal[en_corte].max()) if en_corte.any() else None)
    if cov is not None:
        cov = cov[dentro][vale]
        nees = []
        for e, p in zip(error[vale], cov):
            try:
                nees.append(float(e @ np.linalg.solve(p, e)))
            except np.linalg.LinAlgError:
                nees.append(math.inf)
        resultado['nees_mediano'] = float(np.median(nees)) if nees else math.nan
        # 9.49 es el percentil 95 de una chi cuadrado de 4 grados de libertad.
        resultado['nees_dentro_95'] = float(np.mean(np.asarray(nees) < 9.49)) if nees else math.nan
    return resultado, (t_est - t_est[0], horizontal, np.degrees(error[:, 3]))


def batimetria(datos, mapa, objetos, xy, t, celda=1.0, tolerancia=2.0):
    """Ejercicio 4. mapa: (N, 3) puntos x, y, z. objetos: (M, 2)."""
    largo, ancho = datos['zona']['largo'], datos['zona']['ancho']
    mapa = np.asarray(mapa, float).reshape(-1, 3)
    mapa = mapa[np.isfinite(mapa).all(axis=1)]
    dentro = ((mapa[:, 0] >= 0) & (mapa[:, 0] < largo)
              & (np.abs(mapa[:, 1]) < ancho / 2))
    mapa = mapa[dentro]
    nx, ny = int(largo / celda), int(ancho / celda)
    celdas = np.zeros((nx, ny), bool)
    celdas[(mapa[:, 0] / celda).astype(int), ((mapa[:, 1] + ancho / 2) / celda).astype(int)] = True
    # El error del fondo se mide lejos de los objetos.
    verdad = np.array([[o['x'], o['y']] for o in datos['objetos']])
    lejos = np.ones(len(mapa), bool)
    for o in verdad:
        lejos &= np.hypot(mapa[:, 0] - o[0], mapa[:, 1] - o[1]) > 2.5
    fondo = mapa[lejos]
    error = fondo[:, 2] - esc.profundidad_fondo(datos, fondo[:, 0], fondo[:, 1])

    objetos = np.asarray(objetos, float).reshape(-1, 2)
    libres, parejas = list(range(len(objetos))), []
    for o in verdad:
        if not libres:
            break
        d = [np.hypot(*(objetos[i] - o)) for i in libres]
        j = int(np.argmin(d))
        if d[j] < tolerancia:
            parejas.append(d[j])
            libres.pop(j)
    resultado = {
        'cobertura': float(celdas.mean()),
        'error_mapa_rms_m': rms(error),
        'sesgo_mapa_m': float(error.mean()) if error.size else math.nan,
        'objetos_encontrados': len(parejas),
        'objetos_totales': len(verdad),
        'falsos_positivos': len(libres),
        'error_objetos_medio_m': float(np.mean(parejas)) if parejas else None,
        'distancia_recorrida_m': float(np.hypot(*np.diff(xy, axis=0).T).sum()),
        'duracion_s': float(t[-1] - t[0]),
    }
    return resultado, (mapa, objetos, verdad)


def formacion(t_rov, rov, t_barco, barco, detras, profundidad, espera=30.0):
    """Ejercicio 5. rov: x, y, z. barco: x, y, rumbo."""
    dentro = (t_rov >= t_barco[0]) & (t_rov <= t_barco[-1])
    t_rov, rov = t_rov[dentro], rov[dentro]
    b = interpolar(t_rov, t_barco, np.column_stack([barco[:, :2], np.unwrap(barco[:, 2])]))
    objetivo = b[:, :2] - detras * np.column_stack([np.cos(b[:, 2]), np.sin(b[:, 2])])
    movido = np.hypot(*(b[:, :2] - b[0, :2]).T) > 0.3
    inicio = int(np.argmax(movido)) if movido.any() else 0
    t_rel = t_rov - t_rov[inicio]
    # Termina cuando el barco completa su ruta y se para.
    ultimo = np.hypot(*(b[:, :2] - b[-1, :2]).T) > 0.5
    fin = len(t_rov) - int(np.argmax(ultimo[::-1])) if ultimo.any() else len(t_rov)
    vale = (t_rel > espera) & (np.arange(len(t_rov)) < fin)
    horizontal = np.hypot(*(rov[:, :2] - objetivo).T)
    vertical = rov[:, 2] - profundidad
    resultado = {
        'error_horizontal_rms_m': rms(horizontal[vale]),
        'error_horizontal_max_m': float(horizontal[vale].max()) if vale.any() else math.nan,
        'error_profundidad_rms_m': rms(vertical[vale]),
        'tiempo_en_formacion': float(np.mean(horizontal[vale] < 1.5)) if vale.any() else math.nan,
        'duracion_s': float(t_rel[fin - 1]),
    }
    return resultado, (t_rel, horizontal, vertical)
