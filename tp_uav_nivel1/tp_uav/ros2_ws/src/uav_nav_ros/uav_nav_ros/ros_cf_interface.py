"""
ros_cf_interface -- Implementa CrazyflieInterface mandando MENSAJES ROS al
cf_driver (o al nodo del framework real), en vez de usar cflib directo.

Es la tercera implementacion de la interfaz: SimCrazyflie (simu Python),
CflibCrazyflie (cflib directo) y esta (ROS 2). La mision no se entera.
"""

from geometry_msgs.msg import PoseStamped, TwistStamped
from std_srvs.srv import Trigger

from uav_nav.cf_interface import CrazyflieInterface
from uav_nav_interfaces.srv import GoTo, Land, Takeoff


class RosCrazyflie(CrazyflieInterface):
    def __init__(self, node, get_position, frame_id='world', ground_z=0.0):
        self.node = node
        self.get_position = get_position
        self.frame_id = frame_id
        self.ground_z = ground_z
        self.pub_vel = node.create_publisher(TwistStamped, 'cmd_vel', 10)
        self.pub_pos = node.create_publisher(PoseStamped, 'cmd_position', 10)
        self.cli_takeoff = node.create_client(Takeoff, 'takeoff')
        self.cli_land = node.create_client(Land, 'land')
        self.cli_goto = node.create_client(GoTo, 'go_to')
        self.cli_stop = node.create_client(Trigger, 'stop')

    def _stamp(self):
        return self.node.get_clock().now().to_msg()

    def _call(self, client, req, what):
        if not client.service_is_ready():
            self.node.get_logger().error(f'Servicio {client.srv_name} no disponible: no se pudo {what}')
            return
        client.call_async(req)   # no bloqueamos el timer de la mision

    # --- bajo nivel ------------------------------------------------------------
    def send_velocity_world(self, v, yaw_rate=0.0):
        msg = TwistStamped()
        msg.header.stamp = self._stamp()
        msg.header.frame_id = self.frame_id
        msg.twist.linear.x, msg.twist.linear.y, msg.twist.linear.z = map(float, v)
        msg.twist.angular.z = float(yaw_rate)
        self.pub_vel.publish(msg)

    def send_position(self, p, yaw=0.0):
        msg = PoseStamped()
        msg.header.stamp = self._stamp()
        msg.header.frame_id = self.frame_id
        msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = map(float, p)
        msg.pose.orientation.w = 1.0
        self.pub_pos.publish(msg)

    # --- alto nivel ------------------------------------------------------------
    def takeoff(self, height, duration):
        req = Takeoff.Request()
        req.height, req.duration = float(height), float(duration)
        self._call(self.cli_takeoff, req, 'despegar')

    def land(self, height, duration):
        req = Land.Request()
        req.height, req.duration = float(height), float(duration)
        self._call(self.cli_land, req, 'aterrizar')

    def go_to(self, p, duration):
        req = GoTo.Request()
        req.goal.x, req.goal.y, req.goal.z = map(float, p)
        req.duration = float(duration)
        self._call(self.cli_goto, req, 'ir al punto')

    def stop(self):
        self._call(self.cli_stop, Trigger.Request(), 'apagar motores')

    def emergency_land(self, speed):
        p = self.get_position()
        h = (float(p[2]) - self.ground_z) if p is not None else 1.0
        T = max(1.875 * h / max(speed, 1e-3), 0.5)
        self.land(self.ground_z, T)
