"""The body's own frame from the pairs of equal features and the rims, and where the faces of the bumpers stand."""
import numpy as np
import bodyframe, rims
# how far forward the bumpers' faces stand, from side to side
ZF = lambda x: np.interp(np.abs(x), [0,300,550,735,782,815,828],[2045,2040,2018,1984,1962,1915,1840])
ZR = lambda x: np.interp(np.abs(x), [0,400,650,775,822,855],[-2264,-2264,-2260,-2252,-2236,-2194])
def body(cams):
    pt = bodyframe.points(cams); pr = bodyframe.pairs(pt); good = {k: v for k, v in pr.items() if k not in ('lock', 'gap rear', 'drip end', 'fbumper seam')}; n, d, l, s = bodyframe.plane(good)
    use = {w: (lambda o: o['c'] - 79.55 * o['n'])(rims.outer(cams, w) or dict(c=np.array(rims.OUT[w][0], float), n=np.array(rims.OUT[w][1], float))) for w in rims.OUT}; return bodyframe.basis(n, d, use)
