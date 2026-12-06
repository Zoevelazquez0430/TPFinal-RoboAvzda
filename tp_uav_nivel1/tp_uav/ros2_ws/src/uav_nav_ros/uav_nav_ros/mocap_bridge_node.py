"""
mocap_bridge -- Saca la pose de UN cuerpo de la mocap del LINAR.

La estacion publica /poses (motion_capture_tracking_interfaces/NamedPoseArray,
best-effort, ~100 Hz) con todos los cuerpos rigidos de Motive. La mision espera
un PoseStamped con la pose del CF: este nodo filtra por nombre y lo republica.

  poses (entrada)  NamedPoseArray   remapear a /poses
  pose  (salida)   PoseStamped      remapear a lo que lea la mision

Parametros:
  body      nombre del cuerpo rigido en Motive (default cf1)
  frame_id  frame del PoseStamped (default world)
"""

import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data


class MocapBridge(Node):
    def __init__(self):
        super().__init__('mocap_bridge')
        try:
            from motion_capture_tracking_interfaces.msg import NamedPoseArray
        except ImportError as e:
            raise SystemExit(
                'Falta motion_capture_tracking_interfaces. Instalar con:\n  sudo apt install '
                'ros-humble-crazyflie-interfaces ros-humble-motion-capture-tracking-interfaces'
            ) from e
        self.declare_parameter('body', 'cf1')
        self.declare_parameter('frame_id', 'world')
        self.body = self.get_parameter('body').value
        self.frame = self.get_parameter('frame_id').value
        self.pub = self.create_publisher(PoseStamped, 'pose', 10)
        # best-effort conecta tanto con publicadores best-effort como reliable
        self.create_subscription(NamedPoseArray, 'poses', self._on_poses, qos_profile_sensor_data)
        self._found = False
        self._n_msgs = 0
        self._names = set()
        self.create_timer(3.0, self._report)
        self.get_logger().info(f'Esperando el cuerpo "{self.body}" en /poses ...')

    def _on_poses(self, msg):
        self._n_msgs += 1
        for p in msg.poses:
            self._names.add(p.name)
            if p.name != self.body:
                continue
            out = PoseStamped()
            out.header.stamp = msg.header.stamp
            out.header.frame_id = self.frame
            out.pose = p.pose
            self.pub.publish(out)
            if not self._found:
                self._found = True
                q = p.pose.position
                self.get_logger().info(
                    f'"{self.body}" encontrado en ({q.x:.3f}, {q.y:.3f}, {q.z:.3f}). Publicando su pose.')

    def _report(self):
        if self._found:
            return
        if self._n_msgs == 0:
            self.get_logger().warn('No llega nada por /poses: revisar ROS_DOMAIN_ID, perfil DDS y red.')
        else:
            self.get_logger().warn(
                f'Llegan /poses pero sin "{self.body}". Cuerpos vistos: {sorted(self._names)}. '
                'Cambiar con body:=<nombre>.')


def main(args=None):
    try:
        _main(args)
    except KeyboardInterrupt:      # Ctrl+C justo al arrancar o al cerrar
        pass


def _main(args=None):
    rclpy.init(args=args)
    node = MocapBridge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():
            raise
    finally:
        try:
            node.destroy_node()
        except BaseException:
            pass
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
