"""One Euro filter (Casiez, Roussel and Vogel, CHI 2012).

A fixed low-pass filter forces a choice between a jittery cursor and a laggy one.
This one raises its cutoff with speed: steady when still, responsive when moving.
"""
import math


def _alpha(cutoff, dt):
    r = 2 * math.pi * cutoff * dt
    return r / (r + 1)


class OneEuroFilter:
    def __init__(self, min_cutoff, beta, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.reset()

    def reset(self):
        self.value = None
        self.speed = 0.0
        self.time = None

    def __call__(self, x, now):
        if self.value is None:
            self.value, self.time = x, now
            return x
        dt = now - self.time
        if dt <= 0:
            return self.value
        self.speed += _alpha(self.d_cutoff, dt) * ((x - self.value) / dt - self.speed)
        cutoff = self.min_cutoff + self.beta * abs(self.speed)
        self.value += _alpha(cutoff, dt) * (x - self.value)
        self.time = now
        return self.value
