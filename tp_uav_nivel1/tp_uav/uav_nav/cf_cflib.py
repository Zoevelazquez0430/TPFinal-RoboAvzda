"""
cf_cflib.py -- Implementacion REAL de CrazyflieInterface sobre cflib.

!!! BOCETO SIN PROBAR: no hay CF ni radio en la simulacion. Revisar en el
laboratorio antes de volar. Firmas tomadas de la doc de cflib:
  Commander:          send_velocity_world_setpoint(vx, vy, vz, yawrate)
                      send_position_setpoint(x, y, z, yaw)
                      send_notify_setpoint_stop(remain_valid_milliseconds=0)
                      send_stop_setpoint()   (NO usar: bloquea el CF, ver stop())
  HighLevelCommander: takeoff(absolute_height_m, duration_s, ...)
                      land(absolute_height_m, duration_s, ...)
                      go_to(x, y, z, yaw, duration_s, relative=False, ...)
                      stop()

Detalle importante: los setpoints de bajo nivel tienen prioridad sobre el
high-level commander. Para volver a usar takeoff/land/go_to DESPUES de haber
mandado setpoints hay que llamar send_notify_setpoint_stop() antes.

Tambien hay que asegurar que el CF reciba la pose del mocap (extpos) para que
su estimador a bordo funcione; eso normalmente lo hace el framework del lab.
Preguntar a los profes.
"""

from __future__ import annotations

from .cf_interface import CrazyflieInterface


class CflibCrazyflie(CrazyflieInterface):
    def __init__(self, cf, get_position=None):
        """
        cf: objeto cflib.crazyflie.Crazyflie ya conectado (p.ej. via SyncCrazyflie).
        get_position: callable -> np.ndarray, ultima pose conocida (para emergency_land).
        """
        self.cf = cf
        self.get_position = get_position
        self._lowlevel_active = False

    def _to_high_level(self):
        if self._lowlevel_active:
            self.cf.commander.send_notify_setpoint_stop()
            self._lowlevel_active = False

    # --- bajo nivel ----------------------------------------------------------
    def send_velocity_world(self, v, yaw_rate=0.0):
        self.cf.commander.send_velocity_world_setpoint(float(v[0]), float(v[1]), float(v[2]),
                                                       float(yaw_rate))
        self._lowlevel_active = True

    def send_position(self, p, yaw=0.0):
        self.cf.commander.send_position_setpoint(float(p[0]), float(p[1]), float(p[2]), float(yaw))
        self._lowlevel_active = True

    # --- alto nivel ----------------------------------------------------------
    def takeoff(self, height, duration):
        self._to_high_level()
        self.cf.high_level_commander.takeoff(float(height), float(duration))

    def land(self, height, duration):
        self._to_high_level()
        self.cf.high_level_commander.land(float(height), float(duration))

    def go_to(self, p, duration):
        self._to_high_level()
        self.cf.high_level_commander.go_to(float(p[0]), float(p[1]), float(p[2]), 0.0,
                                           float(duration))

    def stop(self):
        # NO send_stop_setpoint(): el supervisor del firmware lo toma como parada
        # de emergencia y deja el CF bloqueado ("SUP: Locked, reboot required")
        # hasta reiniciarlo. stop() del alto nivel apaga motores sin bloquear.
        self._to_high_level()
        self.cf.high_level_commander.stop()

    def emergency_land(self, speed):
        self._to_high_level()
        z = float(self.get_position()[2]) if self.get_position else 1.0
        T = max(1.875 * z / max(speed, 1e-3), 0.5)
        self.cf.high_level_commander.land(0.0, T)
