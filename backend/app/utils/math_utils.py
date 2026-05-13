import math
import random


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smooth_noise(seed: float, t: float) -> float:
    """Cheap cinematic noise in [-1, 1]. Not cryptographically safe."""
    x = t * 0.37 + seed * 1.13
    return math.sin(x) * 0.55 + math.sin(x * 2.17 + 1.2) * 0.35 + (random.random() - 0.5) * 0.08
