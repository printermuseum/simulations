"""Geometric checks shared by wire ends and travel checks, in millimeters."""
import numpy as np


def lead_inside(end, radius, contains, depth=2):
    """The last 2 mm, including the wire's rim, must be inside the loom."""
    center, normal, rim = end
    points = np.vstack([np.asarray(rim) - normal * d for d in np.linspace(0, depth, 9)])
    return all(contains(p) for p in points)


def stop_contact(gap_at, limit, direction, tolerance=.02):
    """A switch touches at its limit and clears half a millimeter inward."""
    return gap_at(limit) <= tolerance and gap_at(limit - direction * .5) > tolerance
