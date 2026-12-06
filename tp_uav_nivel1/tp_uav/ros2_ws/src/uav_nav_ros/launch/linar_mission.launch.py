"""
Mision en el LINAR, con la estacion terrena linar-gs (Crazyswarm2 + cmd_gate +
flight_director). La radio la tiene la estacion: nuestro cf_driver NO se usa.

    ros2 launch uav_nav_ros linar_mission.launch.py

Que corre:
  mocap_bridge    /poses (NamedPoseArray)  ->  /tp/<cf>/pose (PoseStamped)
  wall_publisher  PARED/VENTANA virtual (no hay pared real) en /tp/wall/pose
  mission_node    cf_interface=lab: publica /<cf>/cmd_full_state a 50 Hz,
                  lee /<cf>/pad_z0. No despega ni aterriza: eso es cfgs.
  rviz2

Argumentos:
  cf              nombre del vehiculo en la estacion y en Motive   (default cf1)
  body            cuerpo rigido en /poses, si no se llama como cf    (default = cf)
  wall_publisher  true = PARED virtual desde params_file             (default true)
  wall_topic      PoseStamped con T_v                                (default /tp/wall/pose)
  follower        full_state | velocity ('' = el de params_file)     (default '')
                  full_state si el CF usa Mellinger, velocity si usa PID
  rviz            true | false                                       (default true)
  params_file     YAML                                               (default params_lab.yaml)

Ojo: /<cf>/pose ya lo publica Crazyswarm2 (la estimacion del CF): por eso la
pose de la mocap que usa la mision va en /tp/<cf>/pose.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory('uav_nav_ros')
    A = LaunchConfiguration
    cf = A('cf')

    return LaunchDescription([
        DeclareLaunchArgument('cf', default_value='cf1'),
        DeclareLaunchArgument('body', default_value=cf),
        DeclareLaunchArgument('wall_publisher', default_value='true'),
        DeclareLaunchArgument('wall_topic', default_value='/tp/wall/pose'),
        DeclareLaunchArgument('follower', default_value=''),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('params_file',
                              default_value=os.path.join(share, 'config', 'params_lab.yaml')),

        Node(package='tf2_ros', executable='static_transform_publisher', name='world_tf',
             arguments=['--frame-id', 'world', '--child-frame-id', 'arena']),

        Node(package='uav_nav_ros', executable='mocap_bridge', name='mocap_bridge',
             output='screen', parameters=[{'body': A('body')}],
             remappings=[('poses', '/poses'), ('pose', ['/tp/', cf, '/pose'])]),

        Node(package='uav_nav_ros', executable='wall_publisher', name='wall_publisher',
             output='screen', condition=IfCondition(A('wall_publisher')),
             parameters=[{'params_file': A('params_file')}],
             remappings=[('wall_pose', A('wall_topic'))]),

        Node(package='uav_nav_ros', executable='mission_node', name='mission_node',
             output='screen',
             parameters=[{'params_file': A('params_file'), 'cf_interface': 'lab',
                          'follower_mode': A('follower')}],
             remappings=[('cf_pose', ['/tp/', cf, '/pose']), ('wall_pose', A('wall_topic')),
                         ('cmd_full_state', ['/', cf, '/cmd_full_state']),
                         ('cmd_velocity_world', ['/', cf, '/cmd_velocity_world']),
                         ('pad_z0', ['/', cf, '/pad_z0']),
                         ('markers', '/viz/markers'), ('mission_state', '/mission/state'),
                         ('start', '/mission/start')]),

        Node(package='rviz2', executable='rviz2', name='rviz2',
             arguments=['-d', os.path.join(share, 'rviz', 'uav.rviz')],
             condition=IfCondition(A('rviz'))),
    ])
