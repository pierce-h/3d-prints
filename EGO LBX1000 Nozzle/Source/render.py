"""CAD renders and section drawing from the same solids as the printable meshes."""
import argparse
from pathlib import Path
import tempfile
import numpy as np
import mitsuba as mi
from PIL import Image
from build import build, as_mesh

mi.set_variant('scalar_rgb')
T=mi.ScalarTransform4f
cache=Path(tempfile.gettempdir())/'lbx1000-v01-renders'
cache.mkdir(exist_ok=True)


def render(label,solid,eye,up,w,spp,split=False):
    mesh=as_mesh(solid)
    look=np.array(eye,dtype=float)
    look/=np.linalg.norm(look)
    right=np.cross(up,look)
    right/=np.linalg.norm(right)
    screen_up=np.cross(look,right)
    basis=np.array([right,screen_up,look]).T
    coord=np.asarray(mesh.vertices)@basis
    extent=np.ptp(coord,axis=0)
    center=((coord.min(0)+coord.max(0))/2)@basis.T
    h=int(w*extent[1]/extent[0])+1
    view=T.look_at(origin=(center+look*620).tolist(),target=center.tolist(),up=up)
    scene={'type':'scene',
        'integrator':{'type':'path','max_depth':5,'hide_emitters':True},
        'sensor':{'type':'orthographic','to_world':view@T.scale([.525*extent[0]]*3),
            'sampler':{'type':'independent','sample_count':spp},
            'film':{'type':'hdrfilm','width':w,'height':h,'pixel_format':'rgba',
                    'rfilter':{'type':'gaussian','stddev':.48}}},
        'ambient':{'type':'constant','radiance':{'type':'rgb','value':[.48,.51,.56]}}}
    for index,(pos,scale,power) in enumerate([([385,-170,220],[180,285,1],6.),
                                              ([160,260,-260],[125,240,1],3.5),
                                              ([5,35,520],[230,200,1],2.4),
                                              ([-220,140,45],[155,220,1],1.3)]):
        scene['light'+str(index)]={'type':'rectangle',
            'to_world':T.look_at(origin=(center+pos).tolist(),target=center.tolist(),up=[0,1,0])@T.scale(scale),
            'emitter':{'type':'area','radiance':{'type':'rgb','value':[power]*3}}}
    section=np.zeros(len(mesh.faces),bool)
    if split:
        section=np.abs(mesh.triangles[:,:,1]).max(1)<1.e-5
    for k,sel,col in [('part',~section,[.090,.127,.158]),('edge',section,[.52,.85,.086])]:
        if not sel.any():continue
        path=cache/(label+k+'.ply')
        mesh.submesh([sel],append=True).export(path)
        scene[k]={'type':'ply','filename':str(path),'face_normals':True,
          'bsdf':{'type':'roughplastic','alpha':.31,'diffuse_reflectance':{'type':'rgb','value':col}}}
    rgba=np.array(mi.render(mi.load_dict(scene),spp=spp,seed=18))
    alpha=rgba[:,:,3:4]
    rgb=rgba[:,:,:3]/np.maximum(.001,alpha)
    rgb=np.where(rgb<.0031308,12.92*rgb,1.055*np.maximum(0,rgb)**(1/2.4)-.055)
    im=Image.fromarray(np.uint8(np.clip(np.concatenate([rgb,alpha],axis=2),0,1)*255))
    im.save(cache/(label+'.png'))
    print(label,im.size,flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--spp',type=int,default=20)
    a.add_argument('--width',type=int,default=1550)
    a.add_argument('--only')
    opts=a.parse_args()
    parts=build()
    cuts=parts['Venturi'].rotate((0,0,0)).trim_by_plane((0,-1,0),0.)
    for lab,part,eye,up,factor,split in [
        ('body',parts['Venturi'],[.86,1.52,1.27],[1,0,0],1,False),
        ('cut',cuts,[.07,1,.15],[1,0,0],1,True),
        ('ring',parts['Rim_Gauge'],[1.,.64,1.18],[1,0,0],.72,False),
        ('fit',parts['Fit_Collar'],[1.25,.42,-1.12],[.2,-1,0],.46,False)]:
        if not opts.only or lab==opts.only:
            render(lab,part,eye,up,int(opts.width*factor),opts.spp,split)
