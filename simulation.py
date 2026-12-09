"""Logika simulasi: pemanggilan, pemilihan lift, gerak sweep, lift penuh."""
import math
import random

from config import MIN_AREA
from models import Elevator, Person
from packing import pack


class Sim:
    def __init__(self, cfg, log_fn):
        self.cfg = cfg
        self.W, self.H = cfg["elev_w"], cfg["elev_d"]
        self.area = self.W * self.H
        self.max_fill = cfg["max_fill"]
        self.F = cfg["floors"]
        self.log_fn = log_fn
        self.counter = None          # fungsi(lift) -> jumlah orang menurut kamera (diisi oleh GUI); None = tidak ada kamera
        self.reset()

    def reset(self):
        F = self.F
        self.t = 0.0
        self.next_pid = 1
        self.spawned = 0
        self.waiting = [[] for _ in range(F + 1)]
        self.el = [Elevator(0, 1), Elevator(1, math.ceil(F / 2))]
        self.next_spawn = random.uniform(self.cfg["spawn_min"], self.cfg["spawn_max"])

    # ---------------------------------------------------------------- utils
    def log(self, msg, tag=""):
        self.log_fn(f"[{self.t:6.1f}s] {msg}", tag)

    @staticmethod
    def arrow(d):
        return "▲" if d > 0 else "▼" if d < 0 else "-"

    def make_person(self, src, dest, kind="random"):
        r = {"child": 0.0, "large": 0.2, "average": 0.9}.get(kind, random.random())
        if r < 0.12:
            w, d = random.uniform(0.28, 0.38), random.uniform(0.18, 0.25)   # child
        elif r < 0.27:
            w, d = random.uniform(0.58, 0.70), random.uniform(0.32, 0.42)   # large / backpack
        else:
            w, d = random.uniform(0.40, 0.58), random.uniform(0.24, 0.33)   # average adult
        p = Person(self.next_pid, w, d, random.randint(0, 359), src, dest)
        self.next_pid += 1
        return p

    # ------------------------------------------------------ elevator state
    def occupancy(self, e):
        """Jumlah orang di lift: dari pengenalan gambar kamera jika ada, kalau tidak dari daftar penumpang."""
        return self.counter(e) if self.counter else len(e.passengers)

    def fill_area(self, e):
        return sum(p.w * p.d for p in e.passengers)

    def is_full(self, e):
        return e.blocked or self.fill_area(e) + MIN_AREA > self.max_fill * self.area

    def call_floors(self, e):
        """Floors with people waiting for this elevator (a full elevator ignores them)."""
        if self.is_full(e):
            return set()
        return {f for f in range(1, self.F + 1) if any(p.assigned == e.id for p in self.waiting[f])}

    def all_targets(self, e):
        s = self.call_floors(e)
        s.update(p.dest for p in e.passengers)
        return s

    def has_ahead(self, e, f, d):
        return any((g - f) * d > 0 for g in self.all_targets(e))

    def try_board(self, e, p):
        items = e.passengers + [p]
        if sum(q.w * q.d for q in items) > self.max_fill * self.area:
            return False
        res = pack(items, self.W, self.H)          # everyone (old + new) is re-arranged
        if res is None:
            return False
        for q, (x, y, ex, ey, rot) in zip(items, res):
            q.tgt = (x + ex / 2, y + ey / 2, rot * math.pi / 2)
            if q.draw is None:
                q.draw = [self.W / 2, self.H + 0.5, q.tgt[2]]
        e.passengers.append(p)
        return True

    # ---------------------------------------------------------- dispatching
    def choose_elevator(self, f, d):
        best, bc = None, float("inf")
        for e in self.el:
            c = abs(e.pos - f)
            if e.dir != 0:
                if (f - e.pos) * e.dir < 0:
                    c += self.F                  # moving away: must finish its sweep first
                elif d != e.dir:
                    c += self.F / 2              # coming, but the call is for the other way
            c += 0.7 * len(self.call_floors(e)) + 0.15 * self.occupancy(e)
            if self.is_full(e):
                c += 1000
            c += random.random() * 0.01
            if c < bc:
                bc, best = c, e
        return best

    def spawn_group(self):
        f = random.randint(1, self.F)
        d = 1 if f == 1 else -1 if f == self.F else random.choice((1, -1))
        n = random.randint(self.cfg["group_min"], self.cfg["group_max"])
        people = [self.make_person(f, random.randint(f + 1, self.F) if d > 0 else random.randint(1, f - 1))
                  for _ in range(n)]
        e = self.choose_elevator(f, d)
        for p in people:
            p.assigned = e.id
            self.waiting[f].append(p)
        self.spawned += n
        self.log(f"Floor {f}: {n} {'person' if n == 1 else 'people'} call {self.arrow(d)} "
                 f"(to {', '.join(str(p.dest) for p in people)}) -> Elevator {e.name}", "call")

    def add_manual(self, src, dest, count, kind):
        if src == dest:
            self.log("Manual add ignored: 'from' and 'to' floors are the same", "warn")
            return
        d = (dest > src) - (dest < src)
        people = [self.make_person(src, dest, kind) for _ in range(count)]
        e = self.choose_elevator(src, d)
        for p in people:
            p.assigned = e.id
            self.waiting[src].append(p)
        self.spawned += count
        k = "" if kind == "random" else kind + " "
        self.log(f"Manual: {count} {k}{'person' if count == 1 else 'people'} at floor {src} "
                 f"call {self.arrow(d)} (to {dest}) -> Elevator {e.name}", "call")

    def reassign(self):
        """People waiting on a full elevator switch to the other one."""
        for f in range(1, self.F + 1):
            moved, to = 0, None
            for p in self.waiting[f]:
                e, o = self.el[p.assigned], self.el[1 - p.assigned]
                if self.is_full(e) and not self.is_full(o):
                    p.assigned = o.id
                    moved += 1
                    to = o
            if moved:
                self.log(f"Floor {f}: {moved} waiting re-assigned to Elevator {to.name} (the other is full)", "call")

    # ------------------------------------------------- elevator behaviour
    # Collective control ("sweep"): keep going while anything (a passenger's destination or a call,
    # whichever way the caller wants to go) lies ahead; reverse only when nothing is left ahead.
    # A full elevator ignores floor calls until someone gets off.
    def need_stop(self, e):
        f = e.floor
        if any(p.dest == f for p in e.passengers):
            return True
        if self.is_full(e):
            return False
        here = [p for p in self.waiting[f] if p.assigned == e.id]
        if any(p.dir == e.dir for p in here):
            return True
        return bool(here) and not self.has_ahead(e, f, e.dir)   # end of sweep: turn around for them

    def start_service(self, e):
        e.mode, e.sub, e.timer = "service", "opening", self.cfg["open_time"]
        self.log(f"Elevator {e.name} stops at floor {e.floor}", e.name)

    def decide(self, e):
        f, tg = e.floor, self.all_targets(e)
        if not tg:
            e.dir, e.mode = 0, "idle"
            return
        if e.dir != 0:
            if self.has_ahead(e, f, e.dir):
                pass                                          # keep sweeping
            elif self.has_ahead(e, f, -e.dir):
                e.dir = -e.dir
                self.log(f"Elevator {e.name} nothing left ahead - reverses {self.arrow(e.dir)}", e.name)
            else:
                self.start_service(e)                         # only people at this very floor
                return
        else:
            if f in tg:
                self.start_service(e)
                return
            near = min(tg, key=lambda g: abs(g - f))
            e.dir = (near > f) - (near < f)
            self.log(f"Elevator {e.name} heads {self.arrow(e.dir)} from floor {f}", e.name)
        e.mode = "moving"

    def compute_bdir(self, e):
        if self.is_full(e):
            return 0
        f = e.floor
        here = [p for p in self.waiting[f] if p.assigned == e.id]
        if not here:
            return 0
        if e.dir == 0:
            return here[0].dir
        if any(p.dir == e.dir for p in here):
            return e.dir
        return 0 if self.has_ahead(e, f, e.dir) else -e.dir

    def service_step(self, e, dt):
        e.timer -= dt
        if e.timer > 0:
            return
        f, cfg = e.floor, self.cfg
        if e.sub == "opening":
            e.sub, e.timer = "unloading", 0.0
            return

        if e.sub == "unloading":
            idx = next((i for i, p in enumerate(e.passengers) if p.dest == f), -1)
            if idx >= 0:
                p = e.passengers.pop(idx)
                e.blocked = False
                e.delivered += 1
                e.leaving.append([p, 0.0])
                self.log(f"Elevator {e.name}: person #{p.id} gets off at floor {f}", e.name)
                e.timer = cfg["step_time"]
            else:
                e.bdir = self.compute_bdir(e)
                e.sub, e.timer = "loading", 0.0
            return

        if e.sub == "loading":
            idx = -1
            if e.bdir != 0 and not self.is_full(e):
                idx = next((i for i, p in enumerate(self.waiting[f])
                            if p.assigned == e.id and p.dir == e.bdir), -1)
            if idx < 0:
                e.sub, e.timer = "closing", cfg["close_time"]
                return
            p = self.waiting[f][idx]
            if self.try_board(e, p):
                self.waiting[f].pop(idx)
                e.dir = e.bdir
                pct = round(100 * self.fill_area(e) / self.area)
                self.log(f"Elevator {e.name}: person #{p.id} boards at {f} -> {p.dest} "
                         f"({pct}% of area used)", e.name)
                e.timer = cfg["step_time"]
            else:
                e.blocked = True
                left = sum(1 for q in self.waiting[f] if q.assigned == e.id)
                self.log(f"Elevator {e.name} is FULL - {left} left waiting at floor {f}; "
                         f"ignoring calls until someone gets off", "warn")
                e.sub, e.timer = "closing", cfg["close_time"]
            return

        if e.sub == "closing":
            e.mode, e.sub = "idle", None
            self.decide(e)

    def update_elevator(self, e, dt):
        if e.mode == "idle":
            self.decide(e)
        elif e.mode == "moving":
            e.pos += e.dir * dt / self.cfg["floor_time"]
            if (e.dir > 0 and e.pos >= e.floor + 1) or (e.dir < 0 and e.pos <= e.floor - 1):
                e.floor += e.dir
                e.pos = float(e.floor)
                if self.need_stop(e):
                    self.start_service(e)
                else:
                    self.decide(e)
        elif e.mode == "service":
            self.service_step(e, dt)

    def step(self, dt):
        self.t += dt
        self.next_spawn -= dt
        if self.next_spawn <= 0:
            self.spawn_group()
            self.next_spawn = random.uniform(self.cfg["spawn_min"], self.cfg["spawn_max"])
        self.reassign()
        for e in self.el:
            self.update_elevator(e, dt)

    def animate(self, dt):
        """Smoothly slide drawn people toward their packed positions (purely visual)."""
        k = 1 - math.exp(-dt * 9)
        for e in self.el:
            for p in e.passengers:
                if p.draw is None or p.tgt is None:
                    continue
                p.draw[0] += (p.tgt[0] - p.draw[0]) * k
                p.draw[1] += (p.tgt[1] - p.draw[1]) * k
                da = math.atan2(math.sin(p.tgt[2] - p.draw[2]), math.cos(p.tgt[2] - p.draw[2]))
                p.draw[2] += da * k
            for l in e.leaving:
                l[1] += dt
                l[0].draw[1] += (self.H + 0.7 - l[0].draw[1]) * k
            e.leaving = [l for l in e.leaving if l[1] < 0.5]