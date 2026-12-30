"""KD-tree matcher used for the null controls (thousands of realizations). Must agree with
emitghg.match exactly on tiers (checked in run_all.py and tests)."""
import numpy as np
from scipy.spatial import cKDTree

import emitghg as E


def xyz(lat, lon):
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]


def chord(R_km):
    return 2 * np.sin(R_km / (2 * E.R_EARTH))


class Index:
    def __init__(self, fac, lat=None, lon=None):
        lat = fac.lat.values if lat is None else np.asarray(lat)
        lon = fac.lon.values if lon is None else np.asarray(lon)
        self.ch4 = fac.ch4_co2e.values
        self.trees, self.idx = {}, {}
        for y in np.unique(fac.ry.values):
            sel = np.where(fac.ry.values == y)[0]
            self.idx[y] = sel
            self.trees[y] = cKDTree(xyz(lat[sel], lon[sel]))
        self.all_tree = cKDTree(xyz(lat, lon))
        self.ids = fac.fac_id.values
        self.ry_ids = {y: set(self.ids[self.idx[y]]) for y in self.idx}

    def tiers(self, plat, plon, ry, q_lo, has_rate, R_km):
        P = xyz(plat, plon)
        c = chord(R_km) * (1 + 1e-12)
        near_all = self.all_tree.query_ball_point(P, c)
        any_site = np.array([any(self.ids[j] not in self.ry_ids[y] for j in h) for h, y in zip(near_all, ry)])
        out = np.empty(len(P), dtype=object)
        nfac = np.zeros(len(P), int)
        rsum = np.zeros(len(P))
        for y in np.unique(ry):
            m = np.where(ry == y)[0]
            hits = self.trees[y].query_ball_point(P[m], c)
            for k, h in zip(m, hits):
                nfac[k] = len(h)
                rsum[k] = self.ch4[self.idx[y][h]].sum() if len(h) else 0.0
        for k in range(len(P)):
            out[k] = E.classify(nfac[k], rsum[k], any_site[k], q_lo[k], bool(has_rate[k]))
        return out, nfac, rsum
