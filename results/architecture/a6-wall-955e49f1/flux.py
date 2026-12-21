"""Integrate normal speed independently along the retained portions of the tool."""
import math
import numpy as np


def quadrature(row):
    r, length, degrees, shift = row['theta']
    center = np.array([10.+shift, 7.5])
    cx, cy = np.array(row['values'][1:3])/row['values'][0]
    a = math.radians(degrees)
    axis = np.array([math.cos(a), math.sin(a)])
    across = np.array([-axis[1], axis[0]])
    J = np.zeros((10,4))

    def add(ds, xy, normal, side):
        x, y = xy
        dx, dy = xy-center
        u, v = x-cx, y-cy
        # After recentering, the derivative of the centroid cancels.
        axial = 100./12.
        columns = [1., x, y, 5., v*v+axial, u*u+axial, u*u+v*v, -u*v, 0., 0.]
        speed = [1., side*(axis @ normal)/2, math.pi/180 * (normal @ [-dy,dx]), normal[0]]
        J[:] -= 10.*ds*np.outer(columns,speed)

    nodes, weights = np.polynomial.legendre.leggauss(32)
    for sign in (-1,1):
        normal = sign*across
        for t, w in zip(nodes,weights):
            add(w*length/2, center+axis*t*length/2+r*normal, normal, 0.)
        c = center+sign*axis*length/2
        limits = [(a-math.pi/2, a+math.pi/2)]
        if sign < 0:
            limits = [(a+math.pi/2, a+3*math.pi/2)]
        elif c[0]+r>20.:
            beta = math.acos((20.-c[0])/r)
            limits = [(a-math.pi/2, -beta), (beta, a+math.pi/2)]
        for start, end in limits:
            assert start < end
            for t, w in zip(nodes,weights):
                u = (start+end+t*(end-start))/2
                n = np.array([math.cos(u), math.sin(u)])
                xy = c+r*n
                assert xy[0]<20.
                add(w*r*(end-start)/2, xy, n, sign)
    return J


def implicit(row):
    # x=20 and (x-cx)^2+(y-cy)^2=r^2. Differentiate both constraints.
    r, length, degrees, shift = row['theta']
    a = math.radians(degrees)
    x = 10+shift+length*math.cos(a)/2
    y = 7.5+length*math.sin(a)/2
    dx = np.array([0., math.cos(a)/2, -length*math.sin(a)*math.pi/360, 1.])
    dy = np.array([0., math.sin(a)/2, length*math.cos(a)*math.pi/360, 0.])
    return [dy+((20.-x)*dx+[r,0.,0.,0.])/(q-y) for q in row['mouth']]
