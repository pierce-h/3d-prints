"""Low-material oval check ring with a stud setback scale. Markings in mm."""
import manifold3d as mf


def gauge(rx,ry,loft,box):
    M=mf.Manifold
    def p(offset,z):
        return rx+offset,ry+offset,z
    # Zero is the top of the internal shoulder. The ruler grows away from the
    # bed, beside the 12 o'clock stud. The fit face is the same as the sleeve.
    zero=2.
    rim=loft([p(-3.,0),p(2.2,0),p(2.2,10),p(.85,10),p(0,9.15),
              p(0,zero),p(-3.,zero)])
    side=10.
    face=rx+2.8
    root=box(rx-4.,side,0,6.8,15,10)-M.cylinder(12,1,circular_segments=240).scale((rx,ry,1)).translate((0,0,-1))
    strip=box(rx+.1,side,0,2.7,15.,87)
    relief=[]
    # The tick centers are the reference, including the 10 mm graduations.
    for i in range(1,81):
        width=.65 if i%5==0 else .42
        length=6.0 if i%10==0 else (4.2 if i%5==0 else 2.15)
        relief.append(box(face-.65,side-.2,zero+i-width/2,1.,length+.2,width))
    # Seven-segment recesses. Read from above with the open tube on the left.
    active=['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg']
    def digit(number,x,y):
        for name,dx,dy,w,h in [('a',0,0,2.9,.65),('b',2.25,0,.65,2.8),
                               ('c',2.25,2.5,.65,2.8),('d',0,4.65,2.9,.65),
                               ('e',0,2.5,.65,2.8),('f',0,0,.65,2.8),('g',0,2.3,2.9,.65)]:
            if name in active[number]:
                relief.append(box(face-.65,y+dy,x+dx,1.,h,w))
    for tens in range(1,9):
        digit(tens,zero+tens*10-3.3,17.6)
        digit(0,zero+tens*10+.4,17.6)
    return ((rim+root+strip)-M.batch_boolean(relief,mf.OpType.Add)).simplify(1.e-6)
