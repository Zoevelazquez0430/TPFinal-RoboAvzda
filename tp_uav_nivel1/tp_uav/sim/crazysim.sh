#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Lanza CrazySim (MuJoCo) + firmware SITL del CF, SIN ventana por defecto.
#
#   bash sim/crazysim.sh                      # escena de la pared, ORIGEN (-1.2, -1.0)
#   bash sim/crazysim.sh --ventana            # con la ventana de MuJoCo
#   bash sim/crazysim.sh -x -1.0 -y -1.2      # otro ORIGEN
#   bash sim/crazysim.sh --wind-speed 0.5 --wind-direction 90   # extras de crazysim.py
#
# Por que no usar sitl_singleagent.sh: siempre abre la ventana, y con la ventana
# la fisica comparte un candado con el dibujo: la simulacion iba mas lenta que
# el tiempo real, cflib tardaba ~20 s en conectar (o no conectaba nunca) y
# Ctrl+C no la cerraba. Sin ventana conecta en ~1 s. Se mira todo en RViz.
#
# Ctrl+C cierra el simulador y el firmware.
# ---------------------------------------------------------------------------
set -u

FW="${CRAZYSIM_FW:-$HOME/crazysim/CrazySim/crazyflie-firmware}"
SIMDIR="$FW/tools/crazyflie-simulation/simulator_files/mujoco"
PY="${CRAZYSIM_PYTHON:-$HOME/venvs/uav/bin/python}"
PORT="${CRAZYSIM_PORT:-19950}"          # cflib queda en PORT - 100 (19850)

X=-1.2; Y=-1.0; SCENE="$HOME/crazysim/scene_tp.xml"; VIS=""; EXTRA=()
while [ $# -gt 0 ]; do
    case "$1" in
        -x) X="$2"; shift 2;;
        -y) Y="$2"; shift 2;;
        -s) SCENE="$2"; shift 2;;
        --ventana) VIS="--vis"; shift;;
        -h|--help) sed -n 2,16p "$0"; exit 0;;
        *) EXTRA+=("$1"); shift;;
    esac
done

[ -x "$FW/sitl_make/build/cf2" ] || { echo "No encuentro el firmware en $FW/sitl_make/build/cf2"; exit 1; }
[ -f "$SCENE" ] || { echo "No existe la escena $SCENE (generarla: python -m sim.mujoco_scene)"; exit 1; }

# matar instancias viejas en este mismo puerto (quedaban colgadas)
pkill -f "sitl_make/build/cf2 $PORT\$" 2>/dev/null
pkill -f "crazysim.py .*--port $PORT " 2>/dev/null
sleep 0.5

WORK="$FW/sitl_make/build/0"
mkdir -p "$WORK"
cd "$WORK" || exit 1
stdbuf -oL "$FW/sitl_make/build/cf2" "$PORT" > out.log 2> error.log &
FW_PID=$!
SIM_PID=""

cleanup() {
    trap - EXIT INT TERM
    [ -n "$SIM_PID" ] && kill "$SIM_PID" 2>/dev/null
    kill "$FW_PID" 2>/dev/null
    sleep 0.5
    [ -n "$SIM_PID" ] && kill -9 "$SIM_PID" 2>/dev/null
    kill -9 "$FW_PID" 2>/dev/null
    echo
    echo "CrazySim cerrado."
    exit 0
}
trap cleanup EXIT INT TERM

sleep 1
echo "CrazySim: ORIGEN=($X, $Y)  escena=$SCENE  cflib=udp://127.0.0.1:$((PORT - 100))  ventana=${VIS:-no}"
"$PY" -u "$SIMDIR/crazysim.py" --model-type cf2x_T350 --port "$PORT" --dt 0.001 \
    --scene "$SCENE" $VIS "${EXTRA[@]}" -- "$X,$Y" &
SIM_PID=$!
wait "$SIM_PID"
