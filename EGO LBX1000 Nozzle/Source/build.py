"""Parametric EGO LBX1000 nozzle experiment. All values in mm. Inlet at Z=0."""
from pathlib import Path
from math import cos, sin, pi, sqrt
import json
import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Polygon

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / 'Revisions/v01-venturi'
P = json.loads((SRC/'tube.json').read_text())
N = 240
M = mf.Manifold
# +X points to the locking stud. +Y is transverse. The primary duct
# tapers from the tube ellipse to a round jet using an equal-area reference.
Rx,Ry = P['rim_vertical']/2, P['rim_horizontal']/2
gap = P['diametral_clearance']/2
bx,by = max(Rx,P['vertical_30_back']/2)+gap, max(Ry,P['horizontal_30_back']/2)+gap
ix,iy = Rx-P['tube_wall'],Ry-P['tube_wall']
ri = sqrt(ix*iy)
wall = 3.2
stud = P['rim_to_near_stud_edge'] + P['stud_axial_length']/2
slot_w = P['stud_width'] + 2*P['stud_clearance_per_side']
pin_z = 8.
pin_x = bx+2.7
pin_radius = 2.3
ear = max(21,slot_w/2+10)
seat = pin_z + 2. + 1.8 + P['stud_axial_length']/2
stop = stud + seat
z0 = stop + max(bx-ix,by-iy)+.35
jet = ri*P['jet_to_bore_ratio']
duct = jet*P['duct_to_jet_ratio']
taper = 0.67*(2*ri)
tip = z0 + taper
end = tip + 1.15*(2*jet)
shell = 2.15
# Slightly wider horizontal exit. Relative to a round flare at the same
# area, trade a little vertical height for a larger side-to-side spread.
exit_x = duct-.04*jet
exit_y = (duct+.09*jet)**2/exit_x


def loft(profile):
    """Stitch a closed axial section of elliptical rings, avoiding tiny CSG seams."""
    a = np.arange(N)*2*pi/N
    vertices = np.vstack([np.column_stack([x*np.cos(a),y*np.sin(a),np.full(N,z)])
                          for x,y,z in profile])
    k = np.arange(len(vertices))
    nxt = (k//N)*N+(k+1)%N
    up = (k+N)%len(k)
    upnext = (nxt+N)%len(k)
    faces = np.vstack([np.column_stack([k,nxt,up]),np.column_stack([nxt,upnext,up])])
    signed = Polygon([(x,z) for x,y,z in profile])
    assert signed.is_valid
    if not signed.exterior.is_ccw:
        faces = faces[:,::-1].copy()
    return M(mf.Mesh64(vertices,faces.astype(np.uint64)))


def box(x,y,z,l,w,h):
    return M.cube((l,w,h)).translate((x,y,z))


def radial(polygon, near, far, angle, fillet=.0):
    """Extrude a tangential/axial window radially through just one side."""
    shape = Polygon(polygon)
    if fillet:
        shape = shape.buffer(-fillet, quad_segs=6).buffer(fillet,quad_segs=6)
    sect = mf.CrossSection([np.array(shape.exterior.coords[:-1])], mf.FillRule.EvenOdd)
    return sect.extrude(far-near).transform(np.array([
        [0,0,1,near],[1,0,0,0],[0,1,0,0]],float)).rotate((0,0,angle))


def socket():
    # Positive capture experiment: insert straight, slide a transverse M4
    # fastener behind the fixed lug. Fastener stays outside the blower tube.
    def b(dr,z):
        return bx+dr,by+dr,z
    cuff=loft([b(.85,0),b(wall+.35,0),b(wall+1.1,.75),b(wall+1.1,4.2),
               b(wall,5.6),b(wall,stop),(ix+shell,iy+shell,z0+2.4),
               (ix,iy,z0+2.4),(ix,iy,z0),b(0,stop),b(0,.85)])
    w = slot_w/2
    h = seat + P['stud_axial_length']/2+3
    # Reinforced shoulders on both sides of the opening.
    ears = radial([(-ear,0),(ear,0),(ear,15),(ear-6,21),(-ear+6,21),(-ear,15)],
                  bx-7,bx+8.2,0,0)
    ears -= M.cylinder(24,1,circular_segments=N).scale((bx,by,1)).translate((0,0,-1))
    cut = radial([(-w,-2),(w,-2),(w,h),(0,h+w+1),(-w,h)],bx-11,bx+14,0,1.5)
    # Teardrop roof on the transverse bore for support-free printing.
    r=pin_radius
    profile=[(pin_x+r*cos(t),pin_z+r*sin(t)) for t in np.linspace(.75*pi,2.25*pi,61)]
    profile.append((pin_x,pin_z+r*sqrt(2)))
    borecut=radial(profile,-ear-1,ear+1,-90)
    return (cuff+ears)-cut-borecut


def inner():
    points=[]
    for t in np.linspace(0,1,33):
        s=.5-.5*cos(pi*t)
        points.append((ix+(jet-ix)*s,iy+(jet-iy)*s,z0+2.2+(taper-2.2)*t))
    outside=[(x+shell,y+shell,z) for x,y,z in points[:-2]]
    return loft(points+[(jet+1.3,jet+1.3,tip)]+outside[::-1])


def shroud():
    # This shell branches off the cone at its base. Subtract the ten intake
    # ports from the shell alone, leaving the primary duct continuous.
    start=z0+2.6
    crown=z0+.88*taper
    dstart=tip+.34*jet
    shoulder=z0+min(.34*taper, 2.0*(duct-ri)+4)
    def circ(r,z):
        return r,r,z
    def lip(dr,z):
        return exit_x+dr,exit_y+dr,z
    sh=loft([(ix+.55,iy+.55,start),(ix+shell,iy+shell,start),
             circ(duct+shell,shoulder),circ(duct+shell,dstart),
             lip(shell,end-6),lip(shell+1.15,end-4.2),
             lip(shell+1.15,end-.85),lip(shell+.3,end),
             lip(.5,end),lip(0,end-.65),circ(duct,dstart),
             circ(duct,shoulder),(ix+.55,iy+.55,start+2.6)])
    nports=10
    w=duct*sin(pi/nports)-3.6
    lower=shoulder-.14*taper
    port=[(-w+2,lower),(w-2,lower),(w,lower+2.5),(w,crown-w-1.2),
          (0,crown),(-w,crown-w-1.2),(-w,lower+2.5)]
    assert crown-w-1.2>lower+3
    cuts=[radial(port,ri-6,duct+12,i*360/nports,1.65) for i in range(nports)]
    return sh - M.batch_boolean(cuts,mf.OpType.Add)


def skeleton(base):
    # Two full-size lands, identical stud slot and seating bevel. Use arched
    # windows to save material while retaining the clocking between the lands.
    upper=stop-4
    low=8
    w=min(13., (upper-low)*.43)
    assert upper-w-1>low+3
    cuts=[radial([(-w,low),(w,low),(w,upper-w-1),(0,upper),(-w,upper-w-1)],
                 ri-9,max(bx,by)+12,i*40,1.6) for i in range(1,9)]
    return base-M.batch_boolean(cuts,mf.OpType.Add)


def as_mesh(solid):
    raw=solid.to_mesh64()
    return trimesh.Trimesh(raw.vert_properties[:,:3],raw.tri_verts,process=False)


def build():
    from gauge import gauge
    assert 0 < min(ix,iy) and 0.8*ri < jet < min(ix,iy) and max(ix,iy)<duct
    assert P['rim_to_near_stud_edge']>24 and P['stud_height'] > pin_x-2-Rx
    base=socket().simplify(1.e-6)
    core=(base+inner()).simplify(1.e-6)
    whole=(core+shroud()).simplify(1.e-6)
    return {'Rim_Gauge':gauge(Rx+gap,Ry+gap,loft,box),
            'Fit_Collar':skeleton(base).simplify(1e-5),'Venturi':whole}


if __name__=='__main__':
    (OUT/'Validation').mkdir(exist_ok=True,parents=True)
    data=dict(inputs_mm=P,sleeve_height=2*bx,sleeve_width=2*by,stud_center_from_lip=stud,
              cross_pin_diameter=4.,insertion_depth=stop,jet_id=2*jet,mixing_duct_id=2*duct,
              outlet_width=2*exit_y,outlet_height=2*exit_x,
              primary_area_fraction=(jet/ri)**2,port_count=10,objects={})
    for name,solid in build().items():
        mesh=as_mesh(solid)
        path=OUT/f'LBX1000_v01_{name}_PROTOTYPE.stl'
        mesh.export(path)
        mesh=trimesh.load(path,force='mesh')
        print(name,solid.status(),len(mesh.faces),mesh.is_volume,mesh.body_count,mesh.extents,flush=True)
        assert mesh.is_volume and mesh.body_count==1 and abs(mesh.bounds[0,2])<.001
        data['objects'][name]=dict(extents_mm=mesh.extents.tolist(),triangles=len(mesh.faces),
            volume_cm3=mesh.volume/1000,watertight=mesh.is_watertight,body_count=mesh.body_count)
    (OUT/'Validation/geometry.json').write_text(json.dumps(data,indent=2)+'\n')
