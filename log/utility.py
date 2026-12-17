import math

def cross(o, a, b):
    """Da je vektorski proizvod vektora oa i ob, te daje vrijednost >0 ako je b na lijevoj strani
    prave oa, <0 ako je na desnoj i 0 ako su kolinearne"""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def on_segment(p, q, r):
    """Provjerava da li kolinearna tačka q leži na segmentu pr."""
    return (min(p[0], r[0]) <= q[0] <= max(p[0], r[0]) and
            min(p[1], r[1]) <= q[1] <= max(p[1], r[1]))


def segments_intersect(p1, q1, p2, q2):
    """
    Vraća True ako zatvoreni segmenti p1q1 i p2q2 imaju BILO KOJU
    zajedničku tačku (presjek, dodir vrha o stranicu ili zajednički vrh).
    """
    if max(p1[0], q1[0]) < min(p2[0], q2[0]) or max(p2[0], q2[0]) < min(p1[0], q1[0]):
        return False
    if max(p1[1], q1[1]) < min(p2[1], q2[1]) or max(p2[1], q2[1]) < min(p1[1], q1[1]):
        return False

    o1 = cross(p1, q1, p2)
    o2 = cross(p1, q1, q2)
    o3 = cross(p2, q2, p1)
    o4 = cross(p2, q2, q1)

    if (o1 > 0 and o2 < 0 or o1 < 0 and o2 > 0) and (o3 > 0 and o4 < 0 or o3 < 0 and o4 > 0):
        return True

    if o1 == 0 and on_segment(p1, p2, q1):
        return True
    if o2 == 0 and on_segment(p1, q2, q1):
        return True
    if o3 == 0 and on_segment(p2, p1, q2):
        return True
    if o4 == 0 and on_segment(p2, q1, q2):
        return True

    return False


def points_on_segment(p, q):
    """Vraća sve cjelobrojne tačke mreže koje leže na segmentu pq (uključujući krajnje)."""
    dx = q[0] - p[0]
    dy = q[1] - p[1]
    g = math.gcd(abs(dx), abs(dy))
    sx = dx // g
    sy = dy // g
    return [(p[0] + i * sx, p[1] + i * sy) for i in range(g + 1)]


def point_in_triangle_strict(pt, a, b, c):
    """Vraća True ako je tačka pt strogo unutar trougla abc."""
    c1 = cross(a, b, pt)
    c2 = cross(b, c, pt)
    c3 = cross(c, a, pt)
    return (c1 > 0 and c2 > 0 and c3 > 0) or (c1 < 0 and c2 < 0 and c3 < 0)