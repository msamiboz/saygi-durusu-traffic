import numpy as np

from saygi import geo


def test_queen_weights_grid():
    # a 3x3 block of neighbouring geohash-6 cells around sxk9cd
    center = "sxk9cd"
    lon0, lat0, lon1, lat1 = geo.geohash_bbox(center)
    cells = [center]
    import itertools

    from saygi.geo import _B32

    def encode(lat, lon, prec=6):
        la, lo, even, bits, out, ch = [-90.0, 90.0], [-180.0, 180.0], True, 0, "", 0
        while len(out) < prec:
            rng, v = (lo, lon) if even else (la, lat)
            mid = (rng[0] + rng[1]) / 2
            ch = ch * 2 + (v >= mid)
            rng[0 if v >= mid else 1] = mid
            even, bits = not even, bits + 1
            if bits == 5:
                out, bits, ch = out + _B32[ch], 0, 0
        return out

    dx, dy = lon1 - lon0, lat1 - lat0
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    cells = [encode(cy + j * dy, cx + i * dx) for i, j in itertools.product((-1, 0, 1), repeat=2)]
    order, W = geo.queen_weights(cells)
    k = order.index(center)
    assert W[k].nnz == 8
    assert np.allclose(np.asarray(W.sum(axis=1)).ravel(), 1)
    # a perfectly clustered pattern (left column high) has positive Moran's I
    x = np.array([1.0 if geo.geohash_bbox(g)[0] < lon0 else 0.0 for g in order])
    assert geo.morans_i(x, W) > 0
