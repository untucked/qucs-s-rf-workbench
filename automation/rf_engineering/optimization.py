"""Deterministic parameter searches and tolerance evaluations."""
from itertools import product

import numpy as np


def discrete_search(options, objective):
    candidates = product(*options)
    return min(((float(objective(candidate)), candidate) for candidate in candidates), key=lambda pair: pair[0])


def tolerance_samples(values, fractional_tolerances, count, seed):
    nominal = np.asarray(values, dtype=float)
    tolerances = np.broadcast_to(np.asarray(fractional_tolerances), nominal.shape)
    if count < 1 or np.any(tolerances < 0) or np.any(tolerances >= 1):
        raise ValueError("Sample count must be positive and fractional tolerances in [0, 1)")
    return nominal * (1 + np.random.default_rng(seed).uniform(-tolerances, tolerances, (count, len(nominal))))


def tolerance_corners(values, fractional_tolerances):
    return np.array([np.asarray(values) * (1 + np.asarray(fractional_tolerances) * sign)
                     for sign in product((-1, 1), repeat=len(values))])


def sensitivity(values, objective, fraction=0.01):
    nominal = np.array(values, dtype=float)
    result = []
    for i in range(len(nominal)):
        low, high = nominal.copy(), nominal.copy()
        low[i] *= 1 - fraction
        high[i] *= 1 + fraction
        result.append((float(objective(high)) - float(objective(low))) / (2 * fraction))
    return result
