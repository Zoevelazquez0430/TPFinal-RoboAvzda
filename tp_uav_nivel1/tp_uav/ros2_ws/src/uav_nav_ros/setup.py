import os
from glob import glob

from setuptools import setup

package_name = 'uav_nav_ros'

setup(
    name=package_name,
    version='0.1.0',
    # uav_nav es un symlink al nucleo (tp_uav/uav_nav): una sola copia del codigo
    packages=[package_name, 'uav_nav'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Zoe',
    maintainer_email='zoe@todo.com',
    description='TP UAV: nodos ROS 2 de navegacion para Crazyflie',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'cf_driver = uav_nav_ros.cf_driver_node:main',
            'wall_publisher = uav_nav_ros.wall_publisher_node:main',
            'mission_node = uav_nav_ros.mission_node:main',
            'mocap_bridge = uav_nav_ros.mocap_bridge_node:main',
        ],
    },
)
