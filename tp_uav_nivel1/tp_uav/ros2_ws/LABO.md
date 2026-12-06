# Día de laboratorio (LINAR): Nivel 1 con la estación terrena

Simulación en casa: `COMANDOS.md`. Esto es lo del labo.

## Cómo funciona allá

- La **estación terrena** (`linar-gs`) maneja la radio, la mocap (OptiTrack) y
  el despegue/aterrizaje. El operador la controla por ssh con `cfgs`.
- Nuestra notebook entra al **dominio DDS 66**. Desde ahí:
  - lee la mocap en `/poses`;
  - publica setpoints a 50 Hz en `/cf1/cmd_full_state` (o en
    `/cf1/cmd_velocity_world`).
- Nuestro `cf_driver` **no se usa**, porque la radio la tiene la estación. En
  su lugar corre `linar_mission.launch.py`.
- **No hay pared real.** La PARED y la VENTANA son virtuales: se ven en RViz,
  y la misión las respeta igual (plan, D_P, emergencias).
- El reparto de tareas:
  - **Despegue**: `cfgs takeoff`, lo hace el operador. El CF queda en HOLD,
    flotando.
  - **Misión** (de HOLD en adelante): nosotros.
  - **Aterrizaje**: lo hace la estación cuando dejamos de publicar (hueco de
    más de 0.25 s). Así terminan la misión, las emergencias y el Ctrl+C.

---

## A. Esta noche, en casa

**1. Instalar las interfaces del labo** (una vez; pide contraseña):

```bash
sudo apt install ros-humble-crazyflie-interfaces ros-humble-motion-capture-tracking-interfaces ros-humble-rmw-cyclonedds-cpp
```

(`rmw-cyclonedds` es un plan B por si Fast DDS no conecta.)

**2. Ensayar el vuelo del labo con la "estación falsa"** (sección 8 de
`COMANDOS.md`). Imita lo que describe la presentación sobre CrazySim:

- publica `/poses` y `/cf1/pad_z0`;
- `cfgs takeoff` y `cfgs land` se reemplazan por dos servicios;
- aterriza si dejamos de publicar.

**3. Llevar**:

- la notebook cargada y el cargador;
- **un cable de red** (la notebook se conecta por cable a la LAN del labo) y,
  si la notebook no tiene puerto Ethernet, un adaptador USB-Ethernet.

---

## B. Al llegar: conectar la notebook (una vez)

**B1. Red.** Enchufar el cable y conviene apagar el Wi-Fi. Verificar que hay
una IP `172.23.x.x`:

```bash
hostname -I
```

**B2. Perfil DDS.** El operador te da el usuario:clave (`RR_DDS_LOGIN`):

```bash
export GS_HOST=linar-gs.int.udesa.edu.ar
export RR_DDS_LOGIN='USUARIO:CLAVE'          # el que te dan
export MI_IP=$(hostname -I | tr ' ' '\n' | grep '^172\.23\.' | head -1); echo "$MI_IP"
mkdir -p ~/cf/dds
curl -fu "$RR_DDS_LOGIN" -o ~/cf/dds/fastdds_client.xml   "http://$GS_HOST/dds/fastdds_client.xml"
curl -fu "$RR_DDS_LOGIN" -o ~/cf/dds/cyclonedds_client.xml "http://$GS_HOST/dds/cyclonedds_client.xml"   # plan B
sed -i "s/__OWN_IP__/$MI_IP/g" ~/cf/dds/fastdds_client.xml ~/cf/dds/cyclonedds_client.xml
```

**B3. Firewall** (solo si está activo):

```bash
sudo ufw status
sudo ufw allow from $(getent hosts linar-gs.int.udesa.edu.ar | cut -d' ' -f1) proto udp   # si dice "active"
```

**B4. En CADA terminal del labo** (en vez del alias `uav`):

```bash
source "/home/zoe/Desktop/RobaAvzd/TP final/tp_uav_nivel1/tp_uav/linar_env.sh"
```

Tiene que imprimir `LINAR: dominio 66 | IPs en el perfil: 172.23... | IP del cable: 172.23...`
(las dos IP iguales).

---

## C. Verificación solo lectura (con la planta arriba, CF apoyado)

```bash
ros2 topic list | grep -E '^/(poses|cf[0-9])'
ros2 topic hz /poses --qos-reliability best_effort                       # ~100 Hz
ros2 topic echo /cf1/pad_z0 --once --qos-durability transient_local --qos-reliability reliable
ros2 topic info -v /cf1/cmd_full_state        # ANTES de lanzar lo nuestro: 0 publicadores, 1 suscriptor (la compuerta)
ros2 topic info -v /cf1/cmd_velocity_world    # idem
```

**¿Qué controlador tiene el CF?** Esto define el seguidor. Preguntarle al
operador, o:

```bash
ros2 param get /crazyflie_server cf1.params.stabilizer.controller        # 1 = PID, 2 = Mellinger
```

| controlador | usar | por qué (probado en CrazySim con PID) |
|---|---|---|
| Mellinger (2) | el default (`full_state`) | usa la velocidad y la aceleración de la referencia |
| PID (1) | `follower:=velocity` | el PID ignora la velocidad de `full_state` y queda ~0.3 m atrás; con `velocity`, 0.08 m |

---

## D. Preparar la misión (CF apoyado, todavía sin publicar comandos)

**Terminal B: nuestros nodos + RViz.**

```bash
ros2 launch uav_nav_ros linar_mission.launch.py
# con PID:   ros2 launch uav_nav_ros linar_mission.launch.py follower:=velocity
```

Esperar en B:

- `"cf1" encontrado en (x, y, z)`;
- `pad_z0 = ...`;
- `Mision lista ... (ESTACION DEL LINAR)`.

Hasta el `start` no publica ningún comando. Igual, desde ahora
`ros2 topic info -v /cf1/cmd_full_state` nos muestra como publicador.

**Ubicar la PARED virtual y el OBJETIVO** mirando RViz: el CF está en su
plataforma. El plan tiene que quedar **verde** y la PARED tiene que estar entre
el CF y el OBJETIVO. Todo esto se cambia en vivo, sin relanzar:

```bash
ros2 param set /wall_publisher position "[0.0, 0.0, 1.0]"                 # centro de la VENTANA
ros2 param set /wall_publisher quaternion_xyzw "[0.0, 0.0, 0.7071, 0.7071]"  # girar la PARED 90 grados (normal en y)
ros2 param set /wall_publisher quaternion_xyzw "[0.0, 0.0, 0.0, 1.0]"        # normal en x (default)
ros2 param set /mission_node goal "[1.3, 0.8, 1.0]"
```

Cuidado con los otros CF apoyados (cf2, cf3): el recorrido no tiene que
pasarles por encima.

Para cambiar el ENTORNO (volumen real del labo, a confirmar con el operador),
editar `config/params_lab.yaml` y relanzar B. Las z son absolutas: si
`pad_z0` no da ~0, sumárselo a `z_lim`, a la z de la PARED, a la del OBJETIVO y
a `min_flight_height`.

**Terminal C:**

```bash
ros2 topic echo /mission/state
```

---

## E. Vuelo

| paso | quién | qué |
|---|---|---|
| 1 | operador | `cfgs up`, `cfgs estop serve`, `cfgs preflight` |
| 2 | nosotros | B corriendo, plan verde, C mirando el estado, D con el `start` escrito |
| 3 | operador | `cfgs takeoff --target cf1 --height 0.5` → HOLD |
| 4 | operador | dice "adelante" |
| 5 | nosotros | **enseguida** (en HOLD la estación aterriza si nadie publica) |

Terminal D:

```bash
ros2 service call /mission/start std_srvs/srv/Trigger
```

La misión hace:

1. `TAKEOFF`: ajuste a 0.5 m sobre la plataforma.
2. `TO_GOAL`: cruza la VENTANA virtual.
3. `HOVER_GOAL`: 2 s en el OBJETIVO.
4. `TO_HOME`: vuelve.
5. `LAND`: dejamos de publicar y aterriza la estación.
6. `DONE`.

Al final B muestra `error final ... error de seguimiento max ...`. Con
`full_state`, si el máximo da más de ~0.2 m, el CF tiene PID: el próximo vuelo,
con `follower:=velocity`.

**Otro vuelo** (el CF ya en la plataforma):

```bash
ros2 param set /mission_node goal "[X, Y, Z]"      # opcional
# operador: cfgs takeoff --target cf1 --height 0.5
ros2 service call /mission/start std_srvs/srv/Trigger
```

El `start` se rechaza solo, con el motivo, si:

- el CF no está en el aire (`Primero cfgs takeoff`);
- falta `pad_z0`;
- nadie escucha nuestro tópico de comandos;
- el plan es inválido.

### Si algo sale mal en el aire

| situación | qué hacer |
|---|---|
| cualquier duda | **Ctrl+C en B**: dejamos de publicar y la estación aterriza (probado en simulación) |
| el operador va a hacer `cfgs land` | primero Ctrl+C en B: si seguimos publicando, competimos con el aterrizaje |
| riesgo para personas o equipos | e-stop del operador (corta motores, el CF cae) |

Las paradas automáticas (consigna 3.2) siguen activas: PARED (virtual),
límites del ENTORNO, pérdida de pose y error de seguimiento. Todas terminan
igual: dejamos de publicar y la estación aterriza. Si la emergencia salta cerca
de la PARED, primero se aleja hasta D_P.

---

## F. Si algo no anda

| síntoma | qué hacer |
|---|---|
| `linar_env.sh` avisa que falta el perfil o la IP | repetir B2 |
| no aparece ningún tópico | IP del perfil = IP del cable; firewall (B3); que el operador confirme que la planta está arriba; `ros2 daemon stop; ros2 topic list --no-daemon` |
| siguen sin aparecer | plan B, Cyclone: `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; export CYCLONEDDS_URI=file://$HOME/cf/dds/cyclonedds_client.xml` |
| se ve el tópico pero no llegan datos | QoS: `ros2 topic info -v <topico>` |
| B: `Llegan /poses pero sin "cf1"` | el cuerpo se llama distinto: relanzar B con `body:=<nombre que lista>` |
| `start`: `Falta pad_z0` | `ros2 param set /mission_node pad_z0 <z del CF apoyado, de /poses>` |
| `start`: `Nadie escucha /cf1/cmd_...` | la estación no tiene ese tópico: probar el otro seguidor (`follower:=velocity` o `full_state`) |
| aterriza a los pocos segundos del `start` | hueco en los setpoints: cable (no Wi-Fi), `rviz:=false`, cerrar programas pesados; que nadie más publique en `/cf1/cmd_*` |

Nuestra notebook tiene ROS 2 **Humble** y la estación usa **Jazzy**. Para
tópicos debería andar (mismo protocolo DDS; no usamos servicios de la
estación), pero no lo pudimos probar. Si no hay forma, preguntar si otros
alumnos conectaron con Humble.

---

## G. Qué está probado y qué no

| cosa | estado |
|---|---|
| misión completa contra la "estación falsa" (`full_state` y `velocity`) | probado en CrazySim con PID |
| `start` rechazado con el CF en el piso, aterrizaje al dejar de publicar | probado |
| emergencia cruzando la VENTANA (escape publicado por nosotros + aterrizaje de la estación) | probado |
| Ctrl+C en pleno vuelo → la estación aterriza | probado |
| controlador Mellinger | **sin probar**: en CrazySim no está ajustado para el modelo (queda ~8 cm corrido) |
| red, perfil DDS, Humble ↔ Jazzy, estación real, CF real | **sin probar**: mañana |

La "estación falsa" es nuestra lectura de la presentación, no la estación real.
Por ejemplo, no sabemos cuánto espera en HOLD sin cliente: preguntarle al operador.
