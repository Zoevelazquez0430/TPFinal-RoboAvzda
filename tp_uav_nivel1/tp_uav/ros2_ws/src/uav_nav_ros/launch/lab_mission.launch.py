"""
Mision en el LABORATORIO con un CF real. Todos los nombres se pasan por
argumento porque la consigna dice que el mapeo de topicos se define al volar.

    ros2 launch uav_nav_ros lab_mission.launch.py pose_topic:=/cf1/pose wall_topic:=/wall/pose

Argumentos:
  pose_topic        PoseStamped del mocap con la pose del CF          (default /cf1/pose)
  wall_topic        PoseStamped con T_v (PARED/VENTANA)               (default /wall/pose)
  wall_publisher    true = publicamos T_v nosotros desde params.yaml en wall_topic
                    (si el lab no la publica)                          (default false)
  uri               radio del CF                                       (default radio://0/80/2M/E7E7E7E7E7)
  mocap_to_cf       true = nuestro driver le manda la pose del mocap al CF (extpos)
                    para su estimador. false si eso ya lo hace el framework del lab.
                                                                       (default false)
  driver            true = nuestro cf_driver habla con el CF por radio (cflib).
                    false = no lo lanza (si el framework del lab tiene la radio:
                    entonces hay que adaptar ros_cf_interface.py a su interfaz)
                                                                       (default true)
  takeoff_land_mode high_level | planner                               (default high_level)
  rviz              true | false                                       (default true)
  params_file       YAML de parametros                                 (default el del paquete)

Topicos/servicios internos (los de siempre): /cf1/cmd_vel, /cf1/cmd_position,
/cf1/takeoff, /cf1/land, /cf1/go_to, /cf1/stop, /mission/start, /mission/state,
/viz/markers. La estimacion a bordo del CF sale en /cf1/estimated_pose (solo para
comparar con el mocap; la mision usa pose_topic).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory('uav_nav_ros')
    A = LaunchConfiguration
    cf_srv = [('takeoff', '/cf1/takeoff'), ('land', '/cf1/land'),
              ('go_to', '/cf1/go_to'), ('stop', '/cf1/stop')]
    mocap_param = PythonExpression(["'", A('pose_topic'), "' if '", A('mocap_to_cf'),
                                    "'.lower() == 'true' else ''"])

    return LaunchDescription([
        DeclareLaunchArgument('pose_topic', default_value='/cf1/pose'),
        DeclareLaunchArgument('wall_topic', default_value='/wall/pose'),
        DeclareLaunchArgument('wall_publisher', default_value='false'),
        DeclareLaunchArgument('uri', default_value='radio://0/80/2M/E7E7E7E7E7'),
        DeclareLaunchArgument('mocap_to_cf', default_value='false'),
        DeclareLaunchArgument('driver', default_value='true'),
        DeclareLaunchArgument('takeoff_land_mode', default_value='high_level'),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('params_file',
                              default_value=os.path.join(share, 'config', 'params.yaml')),

        Node(package='tf2_ros', executable='static_transform_publisher', name='world_tf',
             arguments=['--frame-id', 'world', '--child-frame-id', 'arena']),

        Node(package='uav_nav_ros', executable='cf_driver', name='cf_driver', output='screen',
             condition=IfCondition(A('driver')),
             parameters=[{'uri': A('uri'), 'mocap_topic': mocap_param}],
             remappings=[('pose', '/cf1/estimated_pose'), ('cmd_vel', '/cf1/cmd_vel'),
                         ('cmd_position', '/cf1/cmd_position')] + cf_srv),

        Node(package='uav_nav_ros', executable='wall_publisher', name='wall_publisher',
             output='screen', condition=IfCondition(A('wall_publisher')),
             parameters=[{'params_file': A('params_file')}],
             remappings=[('wall_pose', A('wall_topic'))]),

        Node(package='uav_nav_ros', executable='mission_node', name='mission_node',
             output='screen',
             parameters=[{'params_file': A('params_file'),
                          'takeoff_land_mode': A('takeoff_land_mode')}],
             remappings=[('cf_pose', A('pose_topic')), ('wall_pose', A('wall_topic')),
                         ('cmd_vel', '/cf1/cmd_vel'), ('cmd_position', '/cf1/cmd_position'),
                         ('markers', '/viz/markers'), ('mission_state', '/mission/state'),
                         ('start', '/mission/start')] + cf_srv),

        Node(package='rviz2', executable='rviz2', name='rviz2',
             arguments=['-d', os.path.join(share, 'rviz', 'uav.rviz')],
             condition=IfCondition(A('rviz'))),
    ])
