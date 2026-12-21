import math
import torch
def reference(t,cut):
    # Centroidal integrals of x², y², xy and z². Add the two
    # semicircles to the middle rectangle in the local slot axes.
    r,l,angle,q=t
    a=angle.deg2rad()
    c,s=a.cos(),a.sin()
    h=-10. if cut else 12.
    disk=math.pi*r*r
    v=h*(disk+2*r*l)
    x2=h*(l**3*r/6+disk*(l*l+r*r)/4+4*l*r**3/3)
    y2=h*(2*l*r**3/3+disk*r*r/4)
    z2=v*h*h/12
    stock=3000. if cut else 0.
    volume=stock+v
    # Shift from the stock center to the composite center.
    xx=x2*c*c+y2*s*s+stock*20**2/12+v*q*q*stock/volume
    yy=x2*s*s+y2*c*c+stock*15**2/12
    xy=(x2-y2)*s*c
    zz=z2+stock*10**2/12
    zero=0.*v
    return torch.stack([volume,10.*volume+v*q,7.5*volume,5.*volume,
                        yy+zz,xx+zz,xx+yy,-xy,zero,zero])


indices=[(0,0),(1,1),(2,2),(0,1),(0,2),(1,2)]
