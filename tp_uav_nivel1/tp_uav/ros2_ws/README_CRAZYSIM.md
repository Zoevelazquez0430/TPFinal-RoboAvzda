# TP UAV Nivel 1: ROS 2 + CrazySim (Gazebo)

Probado: NADA todavia (escrito sin poder correr ROS). Ir paso a paso y
anotar en que paso falla.

Supuestos: Ubuntu 22.04, ROS 2 Humble en /opt/ros/humble.

```
Terminal A: CrazySim (Gazebo + firmware del CF)  <--UDP/cflib-->  Terminal B: nuestros nodos ROS 2
```

## 0. Entorno de Python (una vez)

El venv anterior no veia los paquetes de sistema (por eso fallaba `lark`).
Este si, con `--system-site-packages`, como en el apunte de la materia.

```bash
source /opt/ros/humble/setup.bash
python3 -m venv ~/venvs/uav --system-site-packages
source ~/venvs/uav/bin/activate
pip install numpy pyyaml matplotlib pytest Jinja2 transforms3d
```

## 1. Gazebo Garden (una vez)

CrazySim usa Gazebo Garden (no el Gazebo clasico de TurtleBot).

```bash
sudo apt-get install lsb-release wget gnupg cmake build-essential
sudo wget https://packages.osrfoundation.org/gazebo.gpg -O /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
sudo apt-get update
sudo apt-get install gz-garden
gz sim --version      # tiene que decir 7.x
```

Si `gz-garden` no aparece (Garden ya no tiene soporte oficial), avisame: la
alternativa es el backend MuJoCo de CrazySim, que no necesita Gazebo.

## 2. CrazySim + firmware SITL (una vez, ~20-30 min)

Con el venv activo (el build usa Jinja2):

```bash
mkdir -p ~/crazysim && cd ~/crazysim
git clone https://github.com/gtfactslab/CrazySim.git --recursive
cd CrazySim/crazyflie-firmware
mkdir -p sitl_make/build && cd sitl_make/build
cmake ..
make all
```

## 3. cflib desde el codigo fuente (una vez)

El de `pip install cflib` es viejo y no tiene el driver UDP de CrazySim.

```bash
cd ~/crazysim
git clone https://github.com/bitcraze/crazyflie-lib-python.git
cd crazyflie-lib-python
pip install -e .
python -c "import cflib; print(cflib.__file__)"
```

## 4. Compilar nuestro workspace (cada vez que cambies .srv o setup.py)

```bash
source /opt/ros/humble/setup.bash
source ~/venvs/uav/bin/activate
cd <donde descomprimiste>/tp_uav/ros2_ws
python -m colcon build --symlink-install
source install/setup.bash
```

Con `--symlink-install`, los cambios en .py se ven sin recompilar.

---

## PRUEBA 1: CrazySim solo

Terminal A:

```bash
cd ~/crazysim/CrazySim/crazyflie-firmware
bash tools/crazyflie-simulation/simulator_files/gazebo/launch/sitl_singleagent.sh -m crazyflie -x -1.2 -y -1.0
```

Tiene que abrirse Gazebo con un Crazyflie apoyado en (-1.2, -1.0), que es el
ORIGEN de nuestros escenarios. Dejar esta terminal abierta todo el tiempo.

## PRUEBA 2: el driver y los mensajes ROS (sin mision)

Terminal B (con el `source` del paso 4):

```bash
ros2 run uav_nav_ros cf_driver
```

Tiene que decir "Conectado", "Estimador reseteado" y "Publicando pose".

Terminal C (mismos `source`):

```bash
ros2 topic list                       # /pose, /cmd_vel, /cmd_position ...
ros2 topic hz /pose                   # ~100 Hz
ros2 topic echo /pose --once          # x ~ -1.2, y ~ -1.0, z ~ 0
ros2 service list                     # /takeoff /land /go_to /stop
ros2 service call /takeoff uav_nav_interfaces/srv/Takeoff "{height: 0.5, duration: 2.0}"
#   -> el CF despega en Gazebo
ros2 service call /go_to uav_nav_interfaces/srv/GoTo "{goal: {x: -0.8, y: -0.5, z: 0.8}, duration: 3.0}"
ros2 service call /land uav_nav_interfaces/srv/Land "{height: 0.0, duration: 3.0}"
ros2 service call /stop std_srvs/srv/Trigger
```

Velocidad (lo que usa nuestro seguidor). Despegar primero y despues:

```bash
ros2 topic pub -r 50 /cmd_vel geometry_msgs/msg/TwistStamped "{twist: {linear: {x: 0.2, y: 0.0, z: 0.0}}}"
# Ctrl+C: deja de mandar y a los ~0.5 s el CF se nivela solo (watchdog del firmware)
```

Cerrar el driver con Ctrl+C. Si al volver a conectar no anda, reiniciar
CrazySim (terminal A).

## PRUEBA 3: la pared

```bash
ros2 run uav_nav_ros wall_publisher
ros2 topic echo /wall_pose --once
```

## PRUEBA 4: TODO junto, con RViz

Terminal A: CrazySim corriendo (reiniciarlo si se uso en la prueba 2).
Terminal B:

```bash
ros2 launch uav_nav_ros crazysim_mission.launch.py
```

Se abre RViz con: la caja del ENTORNO, la PARED con el agujero, la VENTANA
(aro rojo), el OBJETIVO (violeta), el CF y un texto con la etapa.
La mision espera. Terminal C:

```bash
ros2 topic echo /mission/state
```

Terminal D:

```bash
ros2 service call /mission/start std_srvs/srv/Trigger
```

Lo ves volar en Gazebo y en RViz a la vez: despega, cruza la ventana, espera
2 s, vuelve y aterriza. En la terminal B salen los eventos de la mision.

Para ver el grafo de nodos y topicos (sirve para el diagrama de la entrega):

```bash
rqt_graph
```

## PRUEBA 5: parada de emergencia en vivo

Con la mision volando:

```bash
ros2 param set /cf_driver publish_pose false
```

El driver deja de publicar la pose y a los 0.2 s la mision dispara
`POSE_TIMEOUT` y aterriza. Si fue mientras cruzaba la ventana, primero se
aleja de la pared por la normal. Volver a `true` para la proxima.

## Cambiar cosas

- Objetivo, pared, ganancias: `tp_uav/config/params.yaml` (no hace falta recompilar).
- Despegue con nuestras trayectorias en vez de takeoff() del CF:
  `ros2 launch uav_nav_ros crazysim_mission.launch.py takeoff_land_mode:=planner`
- Sin RViz: `rviz:=false`.

## Si algo falla

Pegame la salida de la terminal donde fallo y en que prueba estabas.
