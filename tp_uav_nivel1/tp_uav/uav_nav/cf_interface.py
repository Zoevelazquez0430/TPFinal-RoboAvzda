"""
cf_interface.py -- Interfaz abstracta hacia UN Crazyflie.

La mision solo habla con esta interfaz. Hay dos implementaciones:
  * sim/cf_sim.py       -> SimCrazyflie   (planta simulada, para probar todo)
  * uav_nav/cf_cflib.py -> CflibCrazyflie (cflib real; boceto, SIN probar)

Asi el mismo codigo de mision corre en simulacion y en el vuelo real.
Los nombres siguen los comandos de cflib (Commander / HighLevelCommander).
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class CrazyflieInterface(ABC):
    # --- setpoints de bajo nivel (hay que mandarlos a ritmo constante) -----
    @abstractmethod
    def send_velocity_world(self, v, yaw_rate: float = 0.0) -> None: ...

    @abstractmethod
    def send_position(self, p, yaw: float = 0.0) -> None: ...

    def send_full_state(self, p, v, a) -> None:
        """Setpoint completo (posicion + velocidad + aceleracion). Opcional:
        solo lo implementa la interfaz de la estacion terrena del LINAR."""
        raise NotImplementedError("Esta interfaz no acepta follower.mode = full_state")

    # --- comandos de alto nivel (el CF planifica a bordo) ------------------
    @abstractmethod
    def takeoff(self, height: float, duration: float) -> None: ...

    @abstractmethod
    def land(self, height: float, duration: float) -> None: ...

    @abstractmethod
    def go_to(self, p, duration: float) -> None:
        """Ir en linea recta a p (absoluto) en `duration` s, planificado a bordo."""

    # --- corte -------------------------------------------------------------
    @abstractmethod
    def stop(self) -> None:
        """Apaga motores (solo con el CF apoyado)."""

    @abstractmethod
    def emergency_land(self, speed: float) -> None:
        """Aterrizaje inmediato desde donde este, bajando en vertical."""
