"""Check final STL files against a hypothetical oval tube, square-edged stud and M4 shank."""
import json
import numpy as np
import trimesh
from build import (OUT, P, M, mf, Rx, Ry, ix, iy, seat, stop, pin_z, pin_x, ear,
                   tip, jet, duct, z0, taper, box, loft, exit_x, gap)


def read_model(which):
    t = trimesh.load(OUT/f'LBX1000_v01_{which}_PROTOTYPE.stl', force='mesh')
    assert t.is_volume and t.body_count == 1
    shape = M(mf.Mesh64(np.array(t.vertices),np.array(t.faces,dtype=np.uint64)))
    assert shape.status() == mf.Error.NoError
    return shape


def tube(length):
    return loft([(Rx,Ry,0),(Rx,Ry,length),(ix,iy,length),(ix,iy,0)])


def check(which):
    # Full axial swept volume of a straight elliptical tube and rectangular stud.
    # Excludes unrelated body features, taper, screw head and nut.
    w,h,d = (P[k] for k in ('stud_width','stud_axial_length','stud_height'))
    lug = box(Rx-1,-w/2,-5,d+1,w,seat+h/2+5)
    shell = read_model(which)
    cylinder = tube(stop+10).translate((0,0,-10))
    pin = M.cylinder(ear*2+10,2,circular_segments=64).rotate((90,0,0)).translate((pin_x,ear+5,pin_z))
    pin_overlap = ((cylinder + shell) ^ pin).volume()
    stud_overlap = (shell ^ lug).volume()
    tube_overlap = (shell ^ cylinder).volume()
    fixed = box(Rx-1,-w/2,seat-h/2,d+1,w,h)
    collision = (pin ^ fixed).volume()
    blocked = (pin ^ fixed.translate((0,0,-4))).volume()
    assert max(stud_overlap,tube_overlap,pin_overlap,collision)<1.e-5 and blocked>1
    return dict(stud_sweep_overlap_mm3=stud_overlap,tube_sweep_overlap_mm3=tube_overlap,
                shank_interference_mm3=pin_overlap,seated_pin_stud_interference_mm3=collision,
                stud_pin_intersection_after_4mm_pull_mm3=blocked)


if __name__=='__main__':
    checks={name:check(name) for name in ['Fit_Collar','Venturi']}
    gauge=read_model('Rim_Gauge')
    probe_tube=tube(100).translate((0,0,2))
    stud_box=box(Rx-1,-P['stud_width']/2,2+P['rim_to_near_stud_edge'],
                 1+P['stud_height'],P['stud_width'],P['stud_axial_length'])
    checks['gauge_tube_and_stud_overlap_mm3']=abs((gauge ^ (probe_tube+stud_box)).volume())
    checks['gauge_stop_overlap_after_1mm_mm3']=(gauge ^ probe_tube.translate((0,0,-1))).volume()
    assert checks['gauge_tube_and_stud_overlap_mm3']<1.e-5
    assert checks['gauge_stop_overlap_after_1mm_mm3']>1.
    # Verify the 80 engraved tick centers, spacing, and the lands in between.
    for i in range(1,81):
        tick=box(Rx+gap+2.37,10.25,2+i-.075,1.,1.,.15)
        assert (tick ^ gauge).volume()<1.e-6
        assert (tick.translate((0,0,.5)) ^ gauge).volume()>.04
    checks.update(gauge_pitch_mm=1,gauge_tick_count=80)
    model=read_model('Venturi')
    for i in range(10):
        # Check outside-to-annulus and annulus-to-exit paths at every port.
        x=duct-5
        z=z0+.55*taper
        radial=box(x,-3,z-3,20.,6.,6.)
        axial=box(x,-1.5,z,3.,3.,tip-z+4)
        assert (model ^ (radial+axial).rotate((0,0,i*36))).volume()<1.e-6
    primary=M.cylinder(tip+1,jet-.1,circular_segments=120)
    outlet=M.cylinder(160,exit_x-.1,circular_segments=120).translate((0,0,tip+.1))
    assert (model ^ primary).volume()<1.e-6 and (model ^ outlet).volume()<1.e-6
    checks.update(secondary_air_paths_clear=10,primary_and_outlet_clear=True,
                  scope='Nominal CAD only. Actual shape behind rim, lug, retention and airflow unverified.')
    (OUT/'Validation/static_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    print(json.dumps(checks,indent=2))
