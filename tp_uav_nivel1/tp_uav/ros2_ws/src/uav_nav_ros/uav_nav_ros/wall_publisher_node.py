"""
wall_publisher_node -- Hace de "framework del lab" para la PARED: publica T_v
como geometry_msgs/PoseStamped (consigna 5.2).

Publica:
  wall_pose   geometry_msgs/PoseStamped   (t_v = centro de la ventana, R_v)
Parametros (por defecto salen de config/params.yaml, wall.default_*):
  position [x, y, z], quaternion_xyzw [x, y, z, w], rate_hz, frame_id
"""

import os

import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from uav_nav.params import load_params


class WallPublisher(Node):
    def __init__(self):
        super().__init__('wall_publisher')
        default_file = os.path.join(get_package_share_directory('uav_nav_ros'),
                                    'config', 'params.yaml')
        self.declare_parameter('params_file', default_file)
        P = load_params(self.get_parameter('params_file').value)
        self.declare_parameter('position', [float(x) for x in P.wall.default_position])
        self.declare_parameter('quaternion_xyzw',
                               [float(x) for x in P.wall.default_quaternion_xyzw])
        self.declare_parameter('rate_hz', 10.0)
        self.declare_parameter('frame_id', 'world')

        self.pub = self.create_publisher(PoseStamped, 'wall_pose', 10)
        self.create_timer(1.0 / float(self.get_parameter('rate_hz').value), self._tick)
        self.get_logger().info(
            f'Publicando T_v: t={self.get_parameter("position").value} '
            f'q={self.get_parameter("quaternion_xyzw").value}')

    def _tick(self):
        p = self.get_parameter('position').value
        q = self.get_parameter('quaternion_xyzw').value
        msg = PoseStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.get_parameter('frame_id').value
        msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = map(float, p)
        (msg.pose.orientation.x, msg.pose.orientation.y,
         msg.pose.orientation.z, msg.pose.orientation.w) = map(float, q)
        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = WallPublisher()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():
            raise          # error de verdad: que se vea
        # si no, es un callback que corrio mientras ROS ya se apagaba (Ctrl+C)
    finally:
        try:
            node.destroy_node()
        except BaseException:      # un segundo Ctrl+C mientras cierra: no ensuciar
            pass
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
