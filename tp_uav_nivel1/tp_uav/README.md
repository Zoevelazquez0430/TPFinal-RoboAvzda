# TP UAV - Nivel 1 (un Crazyflie)

Nucleo de navegacion en Python puro + simulador para probar cada modulo
antes de pasar a ROS 2 y al vuelo real.

```
tp_uav/
  config/params.yaml      TODOS los parametros (consigna 5.3)
  uav_nav/                nucleo (sin ROS)
    params.py             YAML -> dataclasses
    geometry.py           ENTORNO, PARED, VENTANA a partir de T_v
    planner.py            generador de trayectorias (waypoints + quintico)
    follower.py           seguidor (velocidad con feedforward + P, o posicion)
    safety.py             paradas de emergencia
    mission.py            maquina de estados de la mision
    cf_interface.py       interfaz abstracta del CF
    cf_cflib.py           implementacion real con cflib (BOCETO, sin probar)
  sim/
    cf_sim.py             CF simulado en lazo cerrado + interfaz simulada
    run_sim.py            corre escenarios y valida requisitos contra la verdad
    viz.py                figuras y animaciones
    scenarios/*.yaml      14 escenarios (nominales, rechazos, emergencias)
  tests/test_modules.py   tests por modulo + todos los escenarios
  out/                    figuras, videos y reporte generados
```

## Requisitos

Python 3.10+, `numpy`, `matplotlib`, `pyyaml`, `pytest`. Para los videos, `ffmpeg`.

```bash
pip install numpy matplotlib pyyaml pytest
```

## Uso

Todo desde la carpeta `tp_uav/`:

```bash
# simulacion EN VIVO (ventana: espacio pausa, +/- velocidad, r reinicia)
python -m sim.live sim/scenarios/01_nominal_cruce.yaml

# todos los tests (unitarios + 14 escenarios)
python -m pytest -q

# un escenario, con reporte en pantalla
python -m sim.run_sim sim/scenarios/01_nominal_cruce.yaml

# todos, con figuras en out/
python -m sim.run_sim sim/scenarios/*.yaml --quiet --plot

# animacion 3D (mp4)
python -m sim.run_sim sim/scenarios/01_nominal_cruce.yaml --anim
```

Para probar algo nuevo: copiar un YAML de `sim/scenarios/`, cambiar `params`
(misma estructura que `config/params.yaml`), `sim` (origen, viento, fallas) y
`expect` (resultado esperado).

Fallas disponibles en `sim.faults`:

| type           | efecto                                                  |
|----------------|---------------------------------------------------------|
| `pose_dropout` | el mocap no publica entre t0 y t1                       |
| `gust`         | aceleracion externa `accel` entre t0 y t1               |
| `link_loss`    | los comandos no llegan al CF entre t0 y t1              |

## Parametros sin valor en la consigna (supuestos)

Delta_P = 0.05 m, r_v = 0.25 m, D_P = 0.30 m, normal = eje x de R_v.
Cambiarlos en `config/params.yaml` cuando los confirmen.
