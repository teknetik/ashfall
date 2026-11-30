"""Use the empty outward trip to steer the loaded Mule back along its own tyre path."""
import math


class ReturnSteering:
    # The failed native turn changed yaw by 23.98 degrees in 2.983 metres.
    full_curvature = 1 / 7.13
    look_ahead = 2.4

    def __init__(self):
        self.track = []
        self.pulse_remainder = 0.0
        self.frame = None
        self.steering_key = None

    @staticmethod
    def rear_axle(vehicle):
        left, right = (wheel['position'] for wheel in vehicle['wheels'][2:4])
        return (left[0] + right[0]) / 2, (left[2] + right[2]) / 2

    def record(self, rear):
        if not self.track or math.dist(self.track[-1], rear) >= .06:
            self.track.append(rear)

    def sightline(self, rear):
        nearest = min(range(len(self.track)), key=lambda index: math.dist(self.track[index], rear))
        remaining = self.look_ahead
        start = self.track[nearest]
        for index in range(nearest - 1, -1, -1):
            end = self.track[index]
            length = math.dist(start, end)
            if remaining <= length:
                ratio = remaining / length
                return (start[0] + ratio * (end[0] - start[0]),
                        start[1] + ratio * (end[1] - start[1]))
            remaining -= length
            start = end

        # A sightline past the first sample keeps the wheels aligned for the shop stop.
        first, following = self.track[:2]
        scale = remaining / math.dist(first, following)
        return (first[0] + scale * (first[0] - following[0]),
                first[1] + scale * (first[1] - following[1]))

    def key(self, rear, yaw, frame):
        if len(self.track) < 2:
            raise ValueError('Return steering requires an observed outward tyre path')
        if self.frame == frame:
            return self.steering_key

        target_x, target_z = self.sightline(rear)
        dx, dz = target_x - rear[0], target_z - rear[1]
        bearing_error = math.atan2(dx, dz) - (yaw + math.pi)
        curvature = -2 * math.sin(bearing_error) / max(.1, math.hypot(dx, dz))
        # Pulse the actual digital steering keys to approximate the desired curvature.
        self.pulse_remainder += max(-1., min(1., curvature / self.full_curvature))
        direction = max(-1, min(1, round(self.pulse_remainder)))
        self.pulse_remainder -= direction
        self.frame = frame
        self.steering_key = {1: 'd', 0: None, -1: 'a'}[direction]
        return self.steering_key
