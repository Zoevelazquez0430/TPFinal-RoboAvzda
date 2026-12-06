"""
Levanta todo el sistema contra CrazySim (que se corre aparte, en otra terminal).

    ros2 launch uav_nav_ros crazysim_mission.launch.py
    ros2 launch uav_nav_ros crazysim_mission.launch.py rviz:=false uri:=udp://127.0.0.1:19850

Mapa de topicos y servicios (aca es donde se "mapean" los nombres del lab):

    cf_driver   pose           -> /cf1/pose
                cmd_vel        <- /cf1/cmd_vel
                cmd_position   <- /cf1/cmd_position
                takeoff|land|go_to|stop  (servicios /cf1/...)
    wall_pub    wall_pose      -> /wall/pose
    mission     cf_pose        <- /cf1/pose
                wall_pose      <- /wall/pose
                markers        -> /viz/markers
                mission_state  -> /mission/state
                start          (servicio /mission/start)

Para el vuelo real: no se lanzan cf_driver ni wall_publisher (los reemplaza el
framework del lab) y se cambian los remaps de mission_node a sus topicos.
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
    params_file = LaunchConfiguration('params_file')
    uri = LaunchConfiguration('uri')
    rviz = LaunchConfiguration('rviz')
    tl_mode = LaunchConfiguration('takeoff_land_mode')

    cf_srv = [('takeoff', '/cf1/takeoff'), ('land', '/cf1/land'),
              ('go_to', '/cf1/go_to'), ('stop', '/cf1/stop')]

    return LaunchDescription([
        DeclareLaunchArgument('params_file',
                              default_value=os.path.join(share, 'config', 'params.yaml')),
        DeclareLaunchArgument('uri', default_value='udp://127.0.0.1:19850'),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('takeoff_land_mode', default_value='high_level',
                              description='high_level (takeoff/land del CF) o planner'),

        # frame "world" para RViz
        Node(package='tf2_ros', executable='static_transform_publisher',
             name='world_tf',
             arguments=['--frame-id', 'world', '--child-frame-id', 'arena']),

        Node(package='uav_nav_ros', executable='cf_driver', name='cf_driver',
             output='screen',
             parameters=[{'uri': uri}],
             remappings=[('pose', '/cf1/pose'), ('cmd_vel', '/cf1/cmd_vel'),
                         ('cmd_position', '/cf1/cmd_position')] + cf_srv),

        Node(package='uav_nav_ros', executable='wall_publisher', name='wall_publisher',
             output='screen',
             parameters=[{'params_file': params_file}],
             remappings=[('wall_pose', '/wall/pose')]),

        Node(package='uav_nav_ros', executable='mission_node', name='mission_node',
             output='screen',
             parameters=[{'params_file': params_file,
                          'takeoff_land_mode': tl_mode}],
             remappings=[('cf_pose', '/cf1/pose'), ('wall_pose', '/wall/pose'),
                         ('cmd_vel', '/cf1/cmd_vel'), ('cmd_position', '/cf1/cmd_position'),
                         ('markers', '/viz/markers'), ('mission_state', '/mission/state'),
                         ('start', '/mission/start')] + cf_srv),

        Node(package='rviz2', executable='rviz2', name='rviz2',
             arguments=['-d', os.path.join(share, 'rviz', 'uav.rviz')],
             condition=IfCondition(rviz)),
    ])
