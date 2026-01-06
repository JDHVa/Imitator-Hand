import math


def angle(p1, p2, p3):
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]

    dot = sum(v1[i] * v2[i] for i in range(3))
    norm1 = math.sqrt(sum(v1[i] ** 2 for i in range(3)))
    norm2 = math.sqrt(sum(v2[i] ** 2 for i in range(3)))

    if norm1 == 0 or norm2 == 0:
        return 0.0

    cos_theta = dot / (norm1 * norm2)
    cos_theta = max(min(cos_theta, 1.0), -1.0)

    return math.degrees(math.acos(cos_theta))


def map_value(value, de_min, de_max, a_min, a_max):
    if de_min == de_max:
        return a_min
    return max(
        min((value - de_min) * (a_max - a_min) / (de_max - de_min) + a_min, a_max),
        a_min,
    )
