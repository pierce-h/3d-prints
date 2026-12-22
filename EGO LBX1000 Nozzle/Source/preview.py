"""Compose the CAD views from render.py with an explanatory section and a fit key."""
from pathlib import Path
import tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from build import OUT, Rx, Ry, jet, exit_y, exit_x, gap
cache=Path(tempfile.gettempdir())/'lbx1000-v01-renders'
FONT='/System/Library/Fonts/Avenir Next.ttc'
INK='#152c3a'
BG='#f5f7f6'
MUTED='#425c65'
ACCENT='#007871'
LINE='#becdc9'
WHITE='#ffffff'
AQUA='#3374db'
GREEN='#007d66'
S=2

def layout(w,h):
    global canvas,draw
    canvas=Image.new('RGB',(w*S,h*S),BG)
    draw=ImageDraw.Draw(canvas)
def line(p,c,w=2):
    draw.line([(round(x*S),round(y*S)) for x,y in p],fill=c,width=round(w*S),joint='curve')
def text(x,y,s,size=25,c=INK,b=5,anchor='lt'):
    draw.text((round(x*S),round(y*S)),s,font=ImageFont.truetype(FONT,round(size*S),index=b),fill=c,anchor=anchor)
def paste(key,x,y,w):
    pic=Image.open(cache/(key+'.png')).convert('RGBA')
    h=round(w*pic.height/pic.width)
    pic=pic.resize((w*S,h*S),Image.Resampling.LANCZOS)
    a=pic.getchannel('A')
    shade=Image.new('RGB',pic.size,'#314552')
    canvas.paste(shade,((x+4)*S,(y+10)*S),a.filter(ImageFilter.GaussianBlur(S*10)).point(lambda z:int(z*.15)))
    canvas.paste(pic,(x*S,y*S),a)
    return h
def arrow(p,color,width=5):
    p=np.array(p,float)
    t=np.linspace(0,1,101)[:,None]
    c=(1-t)**3*p[0]+3*t*(1-t)**2*p[1]+3*t*t*(1-t)*p[2]+t**3*p[3]
    v=p[3]-p[2]
    v/=np.linalg.norm(v)
    n=np.array([-v[1],v[0]])
    line(c[:-2],color,width)
    draw.polygon([tuple(i*S) for i in (p[3]+v*2,p[3]-v*17+n*9,p[3]-v*17-n*9)],fill=color)
def top(title,slug,w):
    text(65,47,'EGO   /   LBX1000                                         '+slug,21,ACCENT,0)
    text(w-65,47,'V01     /     FIT PROTOTYPE',21,MUTED,2,'rt')
    text(61,93,title,58,INK,0)
    line([(65,179),(w-65,179)],LINE)
def write(name):
    canvas.resize((canvas.width//S,canvas.height//S),Image.Resampling.LANCZOS).save(OUT/name)

def main():
    layout(1840,1050)
    top('Venturi nozzle for a wider sweep','BLOWER ATTACHMENT',1840)
    paste('body',40,199,864)
    x,y,w=955,315,825
    h=paste('cut',x,y,w)
    # Section camera follows the XY cut through two opposite air inlets.
    def pt(a,b):return (x+w*a,y+h*b)
    for sign in (-1,1):
        q=lambda a,b:pt(a,.5+sign*b)
        arrow([q(.31,.622 if sign<0 else .561),q(.38,.565),q(.355,.398),q(.515,.392)],'#0cba94',6)
        arrow([q(.085,.16),q(.48,.16),q(.54,.12),q(.944,.225)],'#a8dafe',5)
    arrow([pt(.085,.50),pt(.34,.5),pt(.68,.5),pt(.944,.50)],WHITE,5)
    text(960,227,'Outside air',24,ACCENT,0)
    line([(1106,238),(1186,238),pt(.31,-.122)],ACCENT,2)
    text(1745,227,'SECTION VIEW',19,MUTED,2,'rt')
    text(1037,y+h*.5-44,'Blower air',23,WHITE,2)
    text(1748,y+h*.5-44,'Mixed stream',23,WHITE,2,'rt')
    text(1380,803,'Illustrated airflow  /  Performance untested',21,MUTED,5,'mt')
    line([(65,860),(1775,860)],LINE)
    for x,head,detail in [(65,'Oval sleeve','Follows the two measured rim spans.'),
                            (643,'Ten air inlets',f'Side ports surround a {2*jet:.1f} mm inner jet.'),
                            (1240,'Wide outlet',f'{2*exit_y:.0f} mm across × {2*exit_x:.0f} mm high.')]:
        text(x,898,head,31,INK,0)
        text(x,950,detail,24,MUTED,5)
    write('Preview.png')
    layout(1540,950)
    top('How to check the tube','RIM GAUGE',1540)
    paste('ring',57,213,662)
    for i,(head,detail,sub) in enumerate([
        ('Line up the gauge','Remove the battery. Keep the bump on top','and put the numbered strip beside it.'),
        ('Seat the rim','Slide the ring on until the rim meets the inside','ledge. Stop if it binds or changes shape.'),
        ('Read both edges','Read the two ticks where the bump starts and','ends. Each small division is 1 mm.')]):
        y=272+177*i
        text(779,y,f'0{i+1}',25,ACCENT,0)
        text(843,y-4,head,32,INK,0)
        text(843,y+51,detail,25,MUTED)
        text(843,y+88,sub,25,MUTED)
    line([(778,797),(1470,797)],LINE)
    text(779,833,f'Opening   {2*(Rx+gap):.2f} mm high  ×  {2*(Ry+gap):.2f} mm wide',24,ACCENT,2)
    write('Gauge.png')
if __name__=='__main__':main()
