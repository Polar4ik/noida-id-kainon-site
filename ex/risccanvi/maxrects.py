from dataclasses import dataclass

@dataclass
class Rect:
    x: int
    y: int
    w: int
    h: int

class MaxRects:
    def __init__(self, w, h, allow_rotate=False):
        self.W, self.H = w, h
        self.allow_rotate = allow_rotate
        self.free = [Rect(0, 0, w, h)]

    def insert(self, w, h):
        best = None
        best_short = best_long = float('inf')
        
        for f in self.free:
            for rw, rh in self.orientation(w, h):
                if rw <= f.w and rh <= f.h:
                    dw, dh = f.w - rw, f.h - rh
                    short, long = min(dw, dh), max(dw, dh)
        
                    if (short, long) < (best_short, best_long):
                        best = Rect(f.x, f.y, rw, rh)
                        best_short, best_long = short, long

        if best is None:
            return None
        
        self.place(best)
        return best

    def orientation(self, w, h):
        yield w, h
        if self.allow_rotate and w != h:
            yield h, w

    def place(self, best):
        new_free = []
        for f in self.free:
            new_free.extend(self.split(f, best))
        self.free = self.clear(new_free)

    @staticmethod
    def split(free, best):
        if (best.x >= free.x + free.w or best.x + best.w <= free.x or best.y >= free.y + free.h or best.y + best.h <= free.y):
            return [free]

        res = []
        if best.x > free.x:
            res.append(Rect(free.x, free.y, best.x - free.x, free.h))
        if best.x + best.w < free.x + free.w:
            res.append(Rect(best.x + best.w, free.y, free.x + free.w - (best.x + best.w), free.h))
        if best.y > free.y:
            res.append(Rect(free.x, free.y, free.w, best.y - free.y))
        if best.y + best.h < free.y + free.h:
            res.append(Rect(free.x, best.y + best.h, free.w, free.y + free.h - (best.y + best.h)))
        return res

    def clear(self, new_free):
        out = []
        for i, a in enumerate(new_free):
            if not any(i != j and self.contains(b, a) and (a != b or j < i)
                       for j, b in enumerate(new_free)):
                out.append(a)
        return out

    @staticmethod
    def contains(a, b):
        return (b.x >= a.x and b.y >= a.y and
                b.x + b.w <= a.x + a.w and b.y + b.h <= a.y + a.h)