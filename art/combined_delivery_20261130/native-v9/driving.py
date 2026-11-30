"""Choose real keyboard inputs from the Mule's observed speed, heading and position."""
import math


def wrap(degrees):
    return (degrees + 180) % 360 - 180


class WalkingPaceDriver:
    def __init__(self):
        self.previous = None
        self.frame = None
        self.keys = []
        self.samples = []

    def update(self, state, target, reverse):
        v = state["vehicle"]
        x, _, z = v["position"]
        dx, dz = target[0]-x, target[2]-z
        distance = math.hypot(dx,dz)
        heading = math.degrees(math.atan2(v["forward"][0],v["forward"][2]))
        direction = -1 if reverse else 1
        speed = abs(v["speedMps"])
        frame = state["frame"]
        if frame == self.frame:
            return self.keys
        # The actual next observation can already reflect one frame of held keys.
        # Estimate its bearing using the measured change between the last two
        # frames. Clamp the lookahead to a fraction of the remaining distance.
        if self.previous:
            px,pz,ph,pf = self.previous
            span = max(1,frame-pf)
            vx,vz = (x-px)/span,(z-pz)/span
            length = math.hypot(vx,vz)
            factor = min(1.1, .3*distance/length) if length>1e-5 else 0
            dx -= factor*vx
            dz -= factor*vz
            heading += max(-6,min(6,factor*wrap(heading-ph)/span))
        self.previous = (x,z,math.degrees(math.atan2(v["forward"][0],v["forward"][2])),frame)
        self.frame = frame
        desired = math.degrees(math.atan2(dx,dz)) + (180 if reverse else 0)
        error = wrap(desired-heading)
        # Limit the distance advanced before the next observable frame. Braking
        # sooner leaves room to steer even during the quarter-texture CPU run.
        ceiling = min(.95, max(.20, (distance-.38)*.48))
        if abs(error)>12:
            ceiling=min(ceiling,.7)
        keys = ["space"] if speed >= ceiling else ["s" if reverse else "w"]
        if abs(error)>1.15:
            keys.append("d" if error*direction>0 else "a")
        self.keys = keys
        self.samples.append({"frame":frame,"position":[x,z],"distance":distance,
                             "predictedBearingError":error,"speed":speed,"keys":list(keys)})
        return keys
