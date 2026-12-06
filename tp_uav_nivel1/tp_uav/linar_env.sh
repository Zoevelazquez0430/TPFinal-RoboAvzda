# Entorno para el LINAR (estacion terrena linar-gs). En CADA terminal del labo:
#
#     source "/home/zoe/Desktop/RobaAvzd/TP final/tp_uav_nivel1/tp_uav/linar_env.sh"
#
# Carga ROS + venv + workspace, entra a tp_uav/ y conecta al dominio DDS de la
# planta (66) con el perfil de cliente. NO usar en casa con CrazySim: ahi va el
# alias uav (dominio 0, sin perfil).

TP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/humble/setup.bash
source ~/venvs/uav/bin/activate
source "$TP/ros2_ws/install/setup.bash"
cd "$TP"

export ROS_DOMAIN_ID=66
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTRTPS_DEFAULT_PROFILES_FILE="$HOME/cf/dds/fastdds_client.xml"
unset ROS_LOCALHOST_ONLY

if [ ! -f "$FASTRTPS_DEFAULT_PROFILES_FILE" ]; then
    echo "!! Falta el perfil DDS $FASTRTPS_DEFAULT_PROFILES_FILE: bajarlo (LABO.md, paso B2)."
elif grep -q "__OWN_IP__" "$FASTRTPS_DEFAULT_PROFILES_FILE"; then
    echo "!! El perfil DDS no tiene la IP propia (__OWN_IP__): hacer el sed de LABO.md, paso B2."
else
    PERFIL_IP=$(grep -o '172\.23\.[0-9]*\.[0-9]*' "$FASTRTPS_DEFAULT_PROFILES_FILE" | sort -u | tr '\n' ' ')
    CABLE_IP=$(hostname -I | tr ' ' '\n' | grep '^172\.23\.' | head -1)
    echo "LINAR: dominio 66 | IPs en el perfil: ${PERFIL_IP:-ninguna} | IP del cable: ${CABLE_IP:-NO HAY (conectar el cable)}"
fi
