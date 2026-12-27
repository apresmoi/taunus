"""How far sound travels from a microphone to any place round the engine when parts stand in its way.

A front spreads from the microphone through cells of 1.5 cm. Every surface of the car model is a wall, except the
bonnet, which stood open. The sound of a part that is boxed in is taken where it leaves the walls.
"""
from heapq import heapify, heappop, heappush

import numpy as np
from numba import njit

from car import surfaces

CELL = .015
LOW = np.array([-.96,0,.2])         # corner of the grid in car metres
SIZE = 128,108,142


def cell(points):
    return ((np.asarray(points)-LOW)/CELL).astype(int)


def walls(filter_fitted):
    solid = np.zeros(SIZE,bool)
    for part,mesh in surfaces():
        if part['group']=='wiring' or part['node'] in ('hood','hood-catch','hood-rod') or (
                'air-filter' in part['node'] and not filter_fitted):
            continue
        a,b,c = mesh[((mesh.max(1)>LOW)&(mesh.min(1)<LOW+np.multiply(SIZE,CELL))).all(1)].transpose(1,0,2)
        longest = np.maximum(np.linalg.norm(b-a,axis=1),np.linalg.norm(c-a,axis=1))
        steps = np.clip(np.ceil(longest/.006),1,400).astype(int)
        for n in np.unique(steps):
            u,v = np.meshgrid(np.arange(n+1)/n,np.arange(n+1)/n)
            u,v = (w[u+v<1.000001][:,None] for w in (u,v))
            some = np.flatnonzero(steps==n)
            for few in np.array_split(some,len(some)*len(u)//2_000_000+1):
                at = cell(a[few,None]*(1-u-v)+b[few,None]*u+c[few,None]*v).reshape(-1,3)
                solid[tuple(at[((at>=0)&(at<SIZE)).all(1)].T)] = True
    return solid


@njit(cache=True)
def finished(way,done,i,j,k):
    """Length at a cell that the front has passed, otherwise infinite."""
    inside = 0<=i<way.shape[0] and 0<=j<way.shape[1] and 0<=k<way.shape[2]
    return way[i,j,k] if inside and done[i,j,k] else np.inf


@njit(cache=True)
def arrive(way,done,i,j,k,step):
    """Length at one cell from its finished neighbours, to second order where two lie behind each other."""
    square,linear,rest,least = 0.,0.,-step*step,np.inf
    for a,b,c in ((1,0,0),(0,1,0),(0,0,1)):
        near,far = np.inf,np.inf
        for side in (-1,1):
            one = finished(way,done,i+side*a,j+side*b,k+side*c)
            if one<near:
                near,far = one,finished(way,done,i+2*side*a,j+2*side*b,k+2*side*c)
        if near<np.inf:
            weight,value = (2.25,(4*near-far)/3) if far<=near else (1.,near)
            square += weight
            linear += weight*value
            rest += weight*value*value
            least = min(least,near)
    root = max(linear*linear-square*rest,0)
    return min(max((linear+np.sqrt(root))/square,least),least+step)


@njit(cache=True)
def spread(solid,way,step):
    """Fast marching. `way` comes with the lengths close to the microphone and infinity elsewhere."""
    done = np.zeros(solid.shape,np.bool_)
    heap = [(way[i,j,k],i,j,k) for i,j,k in zip(*np.nonzero(way<np.inf))]
    heapify(heap)
    while heap:
        _,i,j,k = heappop(heap)
        if done[i,j,k]:
            continue
        done[i,j,k] = True
        for a,b,c in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            x,y,z = i+a,j+b,k+c
            if (0<=x<way.shape[0] and 0<=y<way.shape[1] and 0<=z<way.shape[2]
                    and not solid[x,y,z] and not done[x,y,z]):
                length = arrive(way,done,x,y,z,step)
                if length<way[x,y,z]:
                    way[x,y,z] = length
                    heappush(heap,(length,x,y,z))
    return way


def ways(solid,mic):
    """Length of the way from the microphone to every cell, in metres. A wall takes that of the air beside it."""
    middle = LOW+(np.stack(np.indices(SIZE),-1)+.5)*CELL
    direct = np.linalg.norm(middle-mic,axis=-1)
    way = spread(solid,np.where((direct<.05)&~solid,direct,np.inf),CELL)
    for _ in range(2):                                      # two cells deep into the walls
        beside = [np.roll(way,side,axis)+CELL for axis in range(3) for side in (-1,1)]
        way = np.where(solid,np.minimum(way,np.min(beside,0)),way)
    return way


def look(way,points):
    """Infinite where no sound gets to, or outside the grid."""
    at = cell(points)
    inside = ((at>=0)&(at<SIZE)).all(1)
    out = np.full(len(at),np.inf)
    out[inside] = way[tuple(at[inside].T)]
    return out
