"""Model data: Person (penumpang) dan Elevator (lift)."""
from config import NAMES


class Person:
    def __init__(self, pid, w, d, hue, src, dest):
        self.id, self.w, self.d, self.hue = pid, w, d, hue
        self.src, self.dest = src, dest
        self.dir = (dest > src) - (dest < src)
        self.assigned = None
        self.draw = None   # [x, y, angle] currently drawn
        self.tgt = None    # (x, y, angle) wanted


class Elevator:
    def __init__(self, i, floor):
        self.id, self.name = i, NAMES[i]
        self.floor, self.pos = floor, float(floor)
        self.dir = 0
        self.mode = "idle"        # idle | moving | service
        self.sub = None           # opening | unloading | loading | closing
        self.timer = 0.0
        self.passengers = []
        self.leaving = []         # [person, elapsed]
        self.blocked = False      # a boarding attempt failed -> "full" until someone gets off
        self.bdir = 0
        self.delivered = 0
