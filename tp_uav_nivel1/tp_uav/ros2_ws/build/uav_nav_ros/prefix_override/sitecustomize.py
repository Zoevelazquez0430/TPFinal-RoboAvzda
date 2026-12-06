import sys
if sys.prefix == '/home/zoe/venvs/uav':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/home/zoe/Desktop/RobaAvzd/TP final/tp_uav_nivel1/tp_uav/ros2_ws/install/uav_nav_ros'
