# Comandos: simulación (CrazySim + ROS 2)

Todo se puede copiar tal cual. Las comillas en las rutas hacen falta porque la
carpeta "TP final" tiene un espacio. Para el vuelo real en el LINAR: ver
`LABO.md` (allá las terminales se preparan con `linar_env.sh`, no con `uav`).

## 0. Preparar cada terminal nueva

```bash
source /opt/ros/humble/setup.bash
source ~/venvs/uav/bin/activate
source "/home/zoe/Desktop/RobaAvzd/TP final/tp_uav_nivel1/tp_uav/ros2_ws/install/setup.bash"
cd "/home/zoe/Desktop/RobaAvzd/TP final/tp_uav_nivel1/tp_uav"
```

Atajo (una sola vez): después alcanza con escribir `uav` en cada terminal.

```bash
echo "alias uav='source /opt/ros/humble/setup.bash && source ~/venvs/uav/bin/activate && source \"/home/zoe/Desktop/RobaAvzd/TP final/tp_uav_nivel1/tp_uav/ros2_ws/install/setup.bash\" && cd \"/home/zoe/Desktop/RobaAvzd/TP final/tp_uav_nivel1/tp_uav\"'" >> ~/.bashrc
```

---

## 1. Misión completa (la receta de siempre)

El orden importa: primero A, después B.

**Terminal A: simulador.** Esperar `firmware connected`.

```bash
bash sim/crazysim.sh
```

**Terminal B: nodos + RViz.** Esperar `Publicando pose cada 10 ms` (~3 s).

```bash
ros2 launch uav_nav_ros crazysim_mission.launch.py
```

**Terminal C: etapa de la misión.**

```bash
ros2 topic echo /mission/state
```

**Terminal D: arrancar.**

```bash
ros2 service call /mission/start std_srvs/srv/Trigger
```

Cerrar: Ctrl+C en B y después en A. Si el dron está en el aire al cerrar B,
aterriza solo.

### Qué se ve en RViz

| color | qué es |
|---|---|
| caja gris | ENTORNO |
| plano marrón + aro rojo | PARED y VENTANA |
| planos rojizos transparentes | zona de D_P a cada lado de la pared (no se puede estar ahí salvo cruzando la ventana) |
| esfera violeta | OBJETIVO |
| línea verde | plan completo (se ve antes de despegar) |
| línea blanca / bolita naranja | tramo activo / referencia del seguidor |
| línea azul | estela: por dónde pasó el CF de verdad |
| esfera roja + texto | plan inválido, con el motivo (la misión no despega) |

### Opciones

```bash
bash sim/crazysim.sh --ventana                        # con la ventana de MuJoCo (va lenta)
bash sim/crazysim.sh -x -1.0 -y -1.2                  # otro ORIGEN
bash sim/crazysim.sh --wind-speed 0.5 --wind-direction 90 --gust-intensity 0.2
bash sim/crazysim.sh --sensor-noise --ground-effect
ros2 launch uav_nav_ros crazysim_mission.launch.py takeoff_land_mode:=planner   # despegue/aterrizaje con nuestras trayectorias
ros2 launch uav_nav_ros crazysim_mission.launch.py rviz:=false
```

---

## 2. Cambiar el OBJETIVO y repetir

Antes de `start`, o cuando la misión ya terminó (`DONE`, `ABORTED`, o
`EMERGENCY` con el CF en el piso). En vuelo se rechaza.

```bash
ros2 param set /mission_node goal "[1.0, -1.2, 1.4]"
ros2 service call /mission/start std_srvs/srv/Trigger
```

Cada `start` después de terminar arranca una misión nueva desde donde quedó el
CF. Recordar: el OBJETIVO no puede estar a menos de D_P = 0.30 m de la pared,
ni a menos de 0.15 m del borde, ni por debajo de 0.5 m.

---

## 3. Demos de parada de emergencia (consigna 3.2)

Con A y B corriendo (receta de la sección 1), en la terminal D, **un comando
por demo**. Arranca la misión sola, provoca la falla en el momento justo,
muestra qué emergencia saltó y deja todo como estaba.

```bash
python -m sim.demo_emergencias pose           # sin pose 0.5 s en pleno vuelo         -> POSE_TIMEOUT
python -m sim.demo_emergencias pose_ventana   # sin pose dentro de la VENTANA          -> POSE_TIMEOUT + se aleja de la pared y aterriza
python -m sim.demo_emergencias pared          # ráfaga lateral al entrar a la VENTANA  -> WALL_COLLISION + se aleja y aterriza
python -m sim.demo_emergencias limites        # ráfaga hacia afuera en el OBJETIVO     -> OUT_OF_BOUNDS
python -m sim.demo_emergencias seguimiento    # ráfaga en el primer tramo              -> TRACKING_ERROR (mecanismo extra)
```

**Entre una demo y otra, reiniciar A y B** (Ctrl+C en B, Ctrl+C en A, y de
nuevo A y B): así cada demo arranca desde el ORIGEN. Después de `limites` el CF
queda fuera del ENTORNO, y otra misión desde ahí ni despega.

El motivo se ve en la terminal B (`[EMERGENCIA:...]`), en la C
(`EMERGENCY: ...`) y en RViz (el CF y el texto se ponen rojos).

La 4.ª emergencia de la consigna (distancia entre CF < 0.15 m) está implementada
pero necesita dos drones: es para el Nivel 2.

Manual, sin el script (pérdida de pose con la misión volando):

```bash
ros2 param set /cf_driver publish_pose false
ros2 param set /cf_driver publish_pose true      # para la próxima
```

---

## 4. Mover el CF a mano (sin misión)

Terminal A con el simulador. En la terminal B, en vez del `launch`:

```bash
ros2 run uav_nav_ros cf_driver
```

En la terminal C (en este modo los nombres van **sin** `/cf1`):

```bash
ros2 topic echo /pose --once
ros2 service call /takeoff uav_nav_interfaces/srv/Takeoff "{height: 0.5, duration: 2.0}"
ros2 service call /go_to uav_nav_interfaces/srv/GoTo "{goal: {x: -0.6, y: 0.0, z: 1.0}, duration: 5.0}"
ros2 service call /go_to uav_nav_interfaces/srv/GoTo "{goal: {x: 0.6, y: 0.0, z: 1.0}, duration: 5.0}"   # cruza la ventana
ros2 service call /go_to uav_nav_interfaces/srv/GoTo "{goal: {x: -1.2, y: -1.0, z: 0.5}, duration: 8.0}" # vuelta al ORIGEN
ros2 service call /land uav_nav_interfaces/srv/Land "{height: 0.0, duration: 3.0}"
ros2 service call /stop std_srvs/srv/Trigger                                                             # corta motores (si vuela, cae)
ros2 topic pub -t 100 -r 50 /cmd_vel geometry_msgs/msg/TwistStamped "{twist: {linear: {x: 0.2}}}"       # 2 s de velocidad y corta
```

Con el `launch` de la misión los mismos servicios existen como `/cf1/takeoff`,
`/cf1/land`, `/cf1/go_to`, `/cf1/stop`, y la pose es `/cf1/pose`.

---

## 5. Parámetros y escena

Todo está en `config/params.yaml`. No hace falta recompilar: alcanza con
relanzar B. Si cambiaste la PARED, el ENTORNO o el OBJETIVO, regenerar también
la escena de MuJoCo y relanzar A:

```bash
python -m sim.mujoco_scene
```

Recompilar solo si cambiás `.srv`, `setup.py` o agregás archivos nuevos:

```bash
cd ros2_ws && python -m colcon build --symlink-install && source install/setup.bash && cd ..
```

---

## 6. Simulador propio (sin ROS ni CrazySim) y tests

```bash
python -m pytest -q                                             # 36 tests (módulos + 14 escenarios)
python -m sim.live sim/scenarios/01_nominal_cruce.yaml          # en vivo (espacio pausa, +/- velocidad, r reinicia)
python -m sim.run_sim sim/scenarios/*.yaml --quiet --plot       # todos los escenarios, figuras en out/
```

---

## 7. Diagrama de nodos y tópicos (para la entrega)

Con la misión corriendo:

```bash
rqt_graph
```

---

## 8. Ensayo del LINAR en casa ("estación falsa")

Igual que en el labo (`LABO.md`), pero la estación es `sim/estacion_falsa.py`
sobre CrazySim. Necesita las interfaces del labo instaladas (`LABO.md`, A1). Se
usa el alias `uav`, **no** `linar_env.sh`. No va el `crazysim_mission.launch.py`
(la estación falsa ya se conecta al simulador).

**Terminal A: simulador.** Esperar `firmware connected`.

```bash
bash sim/crazysim.sh
```

**Terminal B: la "estación".** Esperar `Estacion falsa lista`.

```bash
python -m sim.estacion_falsa
```

**Terminal C: nuestros nodos + RViz.** CrazySim usa PID, así que conviene
`velocity`.

```bash
ros2 launch uav_nav_ros linar_mission.launch.py follower:=velocity
```

**Terminal D: estado.**

```bash
ros2 topic echo /mission/state
```

**Terminal E: vuelo.** El `start` va **dentro de los 20 s** del HOLD: si no,
la estación aterriza sola (D3.4).

```bash
ros2 service call /mission/start std_srvs/srv/Trigger       # en el piso: lo rechaza ("Primero cfgs takeoff")
ros2 service call /estacion/takeoff std_srvs/srv/Trigger     # = cfgs takeoff --height 0.5
ros2 service call /mission/start std_srvs/srv/Trigger       # ya en HOLD: vuela
ros2 service call /estacion/land std_srvs/srv/Trigger       # = cfgs land (solo si hace falta)
```

En B se ve `HOLD -> cliente` y, al final, `Hueco de 0.26 s en los setpoints:
la estacion aterriza el CF`. Para probar, sin cambiar nada más:

- Ctrl+C en C en pleno vuelo: aterriza la estación.
- Mover la PARED con `ros2 param set /wall_publisher position "[x, y, z]"`.
- El seguidor `full_state`: sacar `follower:=velocity`. Con el PID de CrazySim
  queda ~0.3 m atrás; en el labo con Mellinger debería ir bien.

---

## Si algo falla

| síntoma | qué hacer |
|---|---|
| `No such file or directory` al hacer `source` | falta la ruta completa o las comillas |
| `No module named ...` | falta `source ~/venvs/uav/bin/activate` |
| B dice "No pude conectar ... Está corriendo CrazySim?" | lanzar A primero |
| B dice "Sin conexión hace 30 s" | Ctrl+C en B y en A, y de nuevo A y B |
| `start` dice "Falta la pose del CF o la de la pared" | esperar a que B diga `Publicando pose` |
| `start` dice "La misión ya está en ..." | todavía está volando: esperar a que termine |
| el CF quedó dado vuelta o fuera del ENTORNO | reiniciar A y B |
| quedó un simulador colgado | `pkill -f crazysim.py; pkill -x cf2` |
| `colcon build` dice `option --editable not recognized` | `pip install "setuptools<80"` (con el venv activo) |
| `Falta crazyflie_interfaces` / `motion_capture_tracking_interfaces` | `sudo apt install ros-humble-crazyflie-interfaces ros-humble-motion-capture-tracking-interfaces` |
| en casa no se ve nada después de haber usado `linar_env.sh` | esa terminal quedó en el dominio 66: abrir una nueva y usar `uav` |
