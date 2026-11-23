"""Bounded ACC requests under SUMO's default speed safety checks."""

from dataclasses import dataclass

SPEED_MODE = 31


@dataclass(frozen=True)
class ACC:
    time_gap: float
    standstill_gap: float
    speed_gain: float
    gap_gain: float
    relative_speed_gain: float
    max_accel: float
    max_decel: float
    lookahead: float

    def target_speed(self, speed, allowed, step, *, leader_speed=None, gap=None):
        acceleration = self.speed_gain * (allowed - speed)
        if leader_speed is not None:
            desired_gap = self.standstill_gap + self.time_gap * speed
            following = self.gap_gain * (gap - desired_gap) + self.relative_speed_gain * (leader_speed - speed)
            acceleration = min(acceleration, following)
        acceleration = max(-self.max_decel, min(self.max_accel, acceleration))
        return max(0.0, speed + step * acceleration)

    def apply(self, vehicle, vehicle_id, step):
        leader = vehicle.getLeader(vehicle_id, self.lookahead)
        following = {}
        if leader and leader[0]:
            following = {"leader_speed": vehicle.getSpeed(leader[0]),
                         "gap": leader[1] + vehicle.getMinGap(vehicle_id)}
        target = self.target_speed(vehicle.getSpeed(vehicle_id), vehicle.getAllowedSpeed(vehicle_id), step, **following)
        vehicle.setSpeed(vehicle_id, target)
