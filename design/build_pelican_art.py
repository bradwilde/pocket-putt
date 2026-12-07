"""Paint Pelican Bay at native resolution from its shoreline and nautical miniatures."""
import json
import uuid
import re
from itertools import groupby
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from build_back_four import set_link
from build_championship_art import fit_tiles, paint_surface, texture
from build_course_art import HUD, check_tile_budget, encode, write_json
from build_hud import paint_hole_id
from pelican import HOLES, SHORT_NAMES

ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / 'project/scenes'
BACKGROUNDS = ROOT / 'assets/backgrounds'
PALETTES = ROOT / 'project/palettes'
STRIPES = ((1,2),(2,-1),(0,1),(1,-1),(2,1),(0,1),(1,2),(1,-2),(2,1),
           (2,-1),(1,2),(1,1),(2,-1),(1,-2),(0,1),(1,2),(2,1),(1,-1))


def rid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'pocket-putt/pelican-bay/'+name))


def read(path):
    return json.loads(path.read_text())




# Share ivory and outline inks between the ramps so that a crossing from
# turquoise water to a coral sail doesn't leave a dark seam every eight pixels.
TURF = ('D4EE91 ADDB6C 7CC258 65B354', 'D0EFA3 A8DB73 70C46A 5FB562',
        'DCF193 B4DA6E 8AC35A 76B357')
SEA = ('FFFADE 92ECDA 3BBCBD 215269', 'FFFADE 8BE1DB 3EADBC 214F69',
       'FFFADE 94EBD2 36B8AB 235368')
FRONDS = ('CCE876 85C354 389457 1D524C', 'C0E577 69BD61 308C5E 174E4A')
BRIGHT = ('FFFADE FC7451 3BB7B7 213C4C', 'FFFADE F8A64F 3BB7B7 213C4C',
          'FFFADE FF9380 3BB7B7 213C4C')
SAND = 'FFFADE F6D58D DBA362 453F3D'
PLANK = 'FFE1A0 BF8652 77B65A 253F3E'


def get_palettes(i):
    a,b,c,d = (i+i//5)%3, (i//3+i)%3, i%2, (0,0,1,0,2,0,0,1,2,1,2,0,2,0,1,1,0,0)[i]
    turf=TURF[a].split()
    rows=[HUD,PLANK.split(),turf,['FFF8DC','F9483F',turf[0],'1B4141'],
          FRONDS[c].split(), SAND.split(), BRIGHT[d].split(), SEA[b].split()]
    ids=[read(SCENES/'start/scene.gbsres')['paletteIds'][0]]
    keys=('plank', f'turf_{a}',f'pin_{a}',f'frond_{c}','sand',f'coral_{d}',f'lagoon_{b}')
    for key,row in zip(keys,rows[1:]):
        uid=rid('palette/'+key)
        write_json(PALETTES/('pelican_'+key+'.gbsres'),dict(
            _resourceType='palette', id=uid, name='Pelican Bay / '+key.replace('_',' ').title(),
            colors=row))
        ids.append(uid)
    return rows,ids


def fairway_feature(n, index, colors, kind, radius):
    """Individual small reliefs painted on a 21 px grid, then cut to the bank."""
    im=Image.new('RGBA',(21,21))
    d=ImageDraw.Draw(im)
    # Each relief has a different outline, materials and light direction.
    white,cream,gold,brown=colors[5]
    lime,green,leaf,shade=colors[4]
    _,foam,sea,navy=colors[7]
    _,red,_,ink=colors[6]
    L,P,R,O=d.line,d.polygon,d.rectangle,d.ellipse
    if n==1:
        # Four two-tone points, with a red needle pointing true north.
        R((0,0,20,20),navy)
        O((3,3,17,17),cream,ink)
        O((5,5,15,15),sea,white)
        for tip,left,right,c in [((10,0),(6,10),(14,10),red),
                                 ((10,20),(6,10),(14,10),foam),
                                 ((0,10),(10,7),(10,13),gold),
                                 ((20,10),(10,7),(10,13),gold)]:
            P([tip,left,right],c,ink)
            P([tip,left,(10,10)],white)
        O((8,8,12,12),ink)
        O((9,9,11,11),gold)
    elif n==2:
        # Opposite channel marks, one with a conical top, one with a can.
        signal=gold if index else red
        R((0,0,20,20),sea)
        O((1,12,19,19),navy,foam)
        P([(2,14),(5,10),(7,5),(13,5),(15,10),(18,14),(16,16),(4,16)],signal,ink)
        P([(6,7),(14,7),(15,10),(5,10)],white)
        L((4,13,16,13),white)
        L((5,14,14,14),signal)
        if index:R((6,1,14,5),signal,ink)
        else:P([(5,5),(10,0),(15,5)],signal,ink)
        L((8,3,9,3),white)
        L((4,18,11,18),white)
    elif n==3:
        R((0,0,20,20),sea)
        O((-1,11,22,23),cream,white)
        O((4,15,16,18),gold)
        P([(7,17),(8,11),(12,7),(13,8),(10,13),(10,17)],gold,brown)
        for pts,c in [([(11,7),(5,7),(2,11),(2,6),(5,4),(9,4)],green),
                      ([(11,7),(7,2),(11,1),(14,3),(14,6)],leaf),
                      ([(11,7),(15,3),(18,4),(20,9),(17,7)],green),
                      ([(11,7),(6,8),(5,13),(10,10)],leaf),
                      ([(11,7),(15,7),(17,11),(12,10)],green)]:
            P(pts,c,shade)
        L((4,6,7,5,10,6),lime)
        L((13,6,16,5,18,6),lime)
        O((10,6,12,8),shade)
        L((1,16,4,15),white)
    elif n==9:
        # An ivory anchor with spread flukes above the first marina slip.
        R((0,0,20,20),navy)
        O((8,3,12,7),None,white,2)
        L((10,7,10,16),white,2)
        L((6,8,14,8),white,2)
        L((4,10,6,14,10,16,14,14,16,10),white,2)
        P([(3,10),(7,10),(4,13)],white)
        P([(13,10),(17,10),(16,13)],white)
    elif n==5:
        # Scallop fan with alternating ivory ribs on a pink mantle.
        R((0,0,20,20),cream)
        P([(8,17),(1,10),(1,6),(4,3),(7,3),(10,1),(13,3),(16,3),(19,6),
           (19,10),(12,17),(13,19),(7,19)],red,brown)
        for j in range(-3,4):
            L((10+j//2,16,10+j*3,2+abs(j)*2),white)
        L((8,17,12,17),white)
    elif n==7:
        # Port and starboard claws face into the passing lane.
        R((0,0,20,20),foam)
        P([(5,17),(1,12),(2,5),(7,1),(11,2),(7,7),(9,10),(13,7),(14,4),
           (18,6),(19,11),(15,15),(11,16),(10,20)],red,ink)
        L((4,9,4,6,7,4),white,2)
        L((16,7,17,10,15,13),white)
        L((7,15,11,14,13,16),ink)
        L((4,17,7,18,9,17),white)
        if index:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    elif n==8:
        # Stilt roots continue right into the lagoon.
        R((0,0,20,20),sea)
        for root in (2,6,13,18):
            path=[(10,4),(10,10),(root,14+root%3),(root-1,20)]
            L(path,brown,4)
            L(path,gold,1)
        for x,y,r in ((5,6,6),(15,6,6),(9,3,6),(10,9,4)):
            O((x-r,y-r,x+r,y+r),leaf,shade)
            d.arc((x-r+1,y-r+1,x+r,y+r),180,315,green,2)
            L((x-2,y-2,x,y-3,x+2,y-2),lime)
    elif n==10:
        R((0,0,20,20),sea)
        P([(0,17),(4,12),(8,5),(13,2),(17,4),(20,10),(15,8),(12,10),
           (12,13),(16,17),(20,17),(19,20),(0,20)],navy)
        L((1,16,6,11,9,6,14,4,18,7),foam,3)
        L((0,14,5,10,8,5,13,3,17,4,19,8),white,2)
        L((6,19,9,16,12,16,17,18),foam,2)
        L((12,15,16,16,17,15,20,16),white,2)
        O((13,9,15,11),white)
    elif n==11:
        # Staghorn coral. Narrow branches sit inside the diagonal reef edge.
        R((0,0,20,20),navy)
        for pts in ((10,17,10,9,9,7,9,4),(10,12,6,10,6,7),
                    (10,13,14,11,14,7),(7,11,4,11,4,9),(10,9,12,7,12,5),
                    (13,12,16,10,16,9)):
            L(pts,red,2)
            x,y=pts[-2:]
            L((x,y,x+1,y),white)
        L((9,15,8,13,6,13),red,2)
        L((8,16,10,15,13,16),foam,2)
        L((9,17,11,17),white)
    elif n==13:
        # A five-armed starfish alternates with the sand dollar's petal pores.
        R((0,0,20,20),gold)
        O((0,0,20,20),cream,white)
        if index%2:
            O((2,2,18,18),white,gold)
            for x,y in [(10,4),(16,8),(14,15),(6,15),(4,8)]:
                L((10,10,x,y),cream,3)
                L(((10+x)//2,(10+y)//2,x,y),brown)
        else:
            P([(10,0),(13,7),(20,8),(14,12),(16,19),(10,15),(4,19),(6,12),
               (0,8),(7,7)],red,brown)
            for x,y in ((10,4),(15,9),(13,15),(7,15),(5,9)):L((10,10,x,y),white)
            O((9,9,11,11),gold)
    elif n==14:
        # The stern's brass-rimmed ship's wheel.
        R((0,0,20,20),navy)
        for dx,dy in ((0,9),(9,0),(6,6),(6,-6)):
            L((10-dx,10-dy,10+dx,10+dy),gold,2)
        O((4,4,16,16),None,cream,2)
        O((8,8,12,12),white,brown)
    elif n==17:
        # A white gull banks overhead, or protects three eggs in a twig nest.
        R((0,0,20,20),sea)
        if index==0:
            O((1,4,19,17),gold,brown)
            O((3,6,17,14),brown,cream)
            for x,y in ((7,9),(12,9),(10,12)):O((x-2,y-3,x+2,y+2),white,brown)
            L((4,14,9,16,16,14),cream)
        else:
            P([(1,10),(5,7),(9,9),(12,7),(19,10),(14,10),(10,14),(6,10)],white,ink)
            L((6,8,10,10,14,8),white,2)
            L((10,10,10,14),white)
    elif n==18:
        # A gold loving cup in a deep blue pool. A separate crown guards the pin.
        R((0,0,20,20),navy)
        if kind=='diamond':
            P([(4,7),(8,10),(10,4),(12,10),(16,7),(14,14),(6,14)],cream,brown)
            L((7,13,13,13),white)
            O((9,9,11,11),gold)
        else:
            for x in (1,12):O((x,5,x+7,11),None,cream,2)
            P([(4,3),(16,3),(15,10),(12,13),(11,13),(11,16),(15,17),(15,18),
               (5,18),(5,17),(9,16),(9,13),(5,10)],gold,brown)
            P([(5,4),(11,4),(10,12),(6,10)],cream)
            L((4,3,16,3),white)
            L((6,5,7,9),white)
            L((6,17,13,17),cream)
            L((7,19,13,19),brown)
    else:
        raise ValueError(f'Missing relief for hole {n}')
    # Keep the full rebound face visible, even where the painted silhouette
    # dips into the water. Use the exact octagon/diamond from the rail bank.
    r=radius
    k=min(7,r-1)
    outline=([(0,r),(r,0),(2*r,r),(r,2*r)] if kind=='diamond' else
             [(r-k,0),(r+k,0),(2*r,r-k),(2*r,r+k),(r+k,2*r),(r-k,2*r),(0,r+k),(0,r-k)])
    im=im.resize((2*r+1,2*r+1),Image.Resampling.NEAREST)
    mask=Image.new('L',im.size)
    ImageDraw.Draw(mask).polygon(outline,255)
    im.putalpha(mask)
    ImageDraw.Draw(im).line(outline+[outline[0]],ink)
    return im


def jetty(n,index,colors,w,h,reverse):
    """Crosswise, upright and one-ended structures occupy the exact gate."""
    im=Image.new('RGBA',(w,h))
    d=ImageDraw.Draw(im)
    white,cream,gold,brown=colors[5]
    lime,green,leaf,shade=colors[4]
    _,foam,sea,navy=colors[7]
    _,red,_,ink=colors[6]
    L,P,R,O=d.line,d.polygon,d.rectangle,d.ellipse
    r,b=w-1,h-1
    m=w//2
    if n==2:
        # Pointing channel booms. Segmented rope and alternating port and
        # starboard floats lead the eye to the lit buoy on the free end.
        signal=gold if index else red
        R((0,0,r,b),sea,navy)
        L((1,2,r-6,2),foam)
        L((1,b-2,r-6,b-2),navy)
        for x in range(r-11,0,-8):
            R((x-5,3,x,b-3),signal if x%16<8 else white,ink)
            L((x-4,4,x-2,4),white)
        x=r-5
        P([(x-4,b-2),(x-2,3),(x-2,1),(x+2,1),(x+4,b-2)],signal,ink)
        L((x-2,4,x+2,4),white,2)
        L((x-3,b-1,x+3,b-1),ink)
    elif n==4:
        R((0,0,r,b),gold,brown)
        for x in range(r-3,-1,-5):
            L((x,1,x,b-1),brown)
            L((x-1,1,x-1,b-2),cream)
        for x in range(r-2,0,-14):
            for y in (2,b-2):
                O((x-2,y-2,x+2,y+2),brown,ink)
                L((x-1,y-1,x+1,y-1),white)
        L((0,b-1,r-5,b-1),brown)
    elif n==6:
        # Narrow white hulls with racing stripes, recessed seats, cleats
        # and a crossbeam socket. The bows point up the fairway.
        R((0,0,r,b),sea,navy)
        P([(m,0),(r-1,7),(r-1,b-6),(r-3,b-1),(3,b-1),(1,b-6),(1,7)],white,ink)
        P([(m,2),(r-2,10),(2,10)],red)
        R((3,15,r-3,b-13),navy,ink)
        for y in range(18,b-13,7):
            L((4,y,r-4,y),foam,2)
        for y in (12,b-10):
            R((1,y,r-1,y+2),red)
            L((3,y,r-3,y),ink)
        L((3,b-6,r-3,b-6),ink)
        L((m,b-4,m,b-3),red)
    elif n==7:
        R((0,0,r,b),navy,ink)
        for x in range(r-13,-6,-6):
            P([(x,b-1),(x+3,1),(x+8,1),(x+4,b-1)],red,ink)
            L((x+3,2,x+6,2),white)
        P([(r-16,6),(r-10,1),(r-3,1),(r,4),(r-7,4),(r-9,6),(r-6,8),(r,7),
           (r-4,b-1),(r-11,b-1)],red,ink)
        L((r-12,4,r-9,2,r-5,2),white)
        L((r-8,b-2,r-4,b-3),white)
    elif n==8:
        R((0,0,r,b),sea,shade)
        for x in range(r-4,-3,-8):
            L((x-5,b-1,x-1,4,x+3,b-1),brown,3)
            L((x-5,b-1,x-1,4,x+3,b-1),gold)
            O((x-5,0,x+4,5),leaf,shade)
            L((x-4,3,x-2,1,x+1,1),lime)
    elif n==9:
        # Tall marina slips. Each cleat is tied to its opposite number.
        R((0,0,r,b),gold,brown)
        for y in range(0,b,5):
            L((1,y,r-1,y),brown)
            L((2,y+1,r-1,y+1),cream)
        L((m,2,m,b-2),white,2)
        for y in (4,b//2,b-4):
            O((1,y-4,r-1,y+4),navy,ink)
            L((3,y-2,r-2,y-2),foam)
            L((m-1,y-1,m+1,y+2),white)
            L((m+1,y-1,m-1,y+2),white)
    elif n==10:
        R((0,0,r,b),navy,ink)
        for x in range(-5,r,14):
            P([(x,b-1),(x+4,3),(x+9,1),(x+12,3),(x+6,5),(x+11,b-1)],sea)
            L((x,6,x+3,3,x+8,1,x+11,2,x+12,5),white,2)
            L((x+7,6,x+9,7,x+13,7),foam)
    elif n==12:
        # Alternating merlons, arrow slits and a rounded end tower.
        R((0,0,r,b),gold,brown)
        for x in range(r-11,-6,-6):
            R((x,0,x+3,3),cream,brown)
            L((x+1,1,x+2,1),white)
            L((x+1,6,x+1,8),brown)
        L((0,b-2,r-7,b-2),cream)
        R((r-10,2,r,b),cream,brown)
        for x in (r-10,r-6,r-2):R((x,0,x+2,3),cream,brown)
        O((r-7,5,r-3,9),brown)
        R((r-7,7,r-3,b-1),brown)
        L((r-9,4,r-9,b-2),white)
    elif n==14:
        R((0,0,r,b),sea,navy)
        P([(0,0),(m-7,2),(m-3,7),(m+1,2),(r-11,2),(r,0),(r-7,b-1),
           (m+5,b-1),(m,8),(m-10,b-1),(6,b-1)],gold,brown)
        L((3,2,m-8,3),cream)
        L((m+4,3,r-5,2),cream)
        for x in range(8,r-5,8):
            if abs(m-x)>5:O((x-2,4,x+2,8),navy,brown)
        L((3,b-1,14,b-1),white)
        L((m+8,b-1,r-7,b-1),white)
    elif n==15:
        R((0,0,r,b),sea,navy)
        for x,y,a,k in ((m,18,m-2,17),(m-6,b-4,7,12),(m+6,b-3,6,9)):
            P([(x-a,y),(x-a+1,y-k//2),(x-a//2,y-k+1),(x+2,y-k),
               (x+a-2,y-k//2),(x+a,y),(x+2,y+2)],navy,ink)
            P([(x-a+2,y-1),(x-a+3,y-k//2),(x-a//2,y-k+2),(x+1,y-k+1),
               (x-1,y-k//2),(x+1,y-3)],sea)
            L((x-a+2,y-4,x-a+3,y-k//2,x-a//2,y-k+2,x+1,y-k+1),foam)
            L((x-a,y,x-a+5,y+1),white)
        L((4,b-1,9,b-1,11,b-2,14,b-2),foam)
        if index:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    elif n==16:
        R((0,0,r,b),leaf,shade)
        for y in range(b-1,0,-7):
            for x in range(2,r,5):
                L((x-2,y-4,x,y,x+2,y-5),shade,2)
                L((x,y-1,x-1,y-6),lime)
                L((x+1,y,x+3,y-5),green)
                if (x+y)%3==0:L((x-1,y-7,x-1,y-5),gold,2)
    elif n==17:
        # White gulls on dark enamel between the timber lip and the piling.
        R((0,0,r,b),navy,ink)
        L((1,1,r-1,1),cream)
        for x in range(r-11,0,-11):
            L((x-8,3,x-6,3,x-4,5,x-2,3,x,3),white)
            L((x-5,5,x-4,6,x-3,5),white)
        R((r-9,0,r,b),gold,brown)
        O((r-8,1,r-2,b-1),cream,brown)
        L((r-6,3,r-5,3),white)
    elif n==18:
        # Dark iron underneath gold and cream pennants on either side of
        # the clubhouse entry. Tall corner posts keep both bank faces clear.
        R((0,0,r,b),ink)
        L((1,1,r-1,1),cream)
        L((1,b-1,r-1,b-1),gold)
        for x in range(r-9,0,-7):
            P([(x-5,2),(x,2),(x-3,b-3)],white if x%2 else gold)
        R((r-7,0,r,b),gold,ink)
        R((r-6,2,r-2,b-2),brown)
        L((r-5,2,r-5,b-2),white)
    else:
        raise ValueError(f'Missing gate for hole {n}')
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if reverse else im


def paint_islands(image,hole,colors,surface):
    """Paint independent collision reliefs. Attached gates stop at the rail."""
    n=int(hole.slug[-2:])
    inset=surface.filter(ImageFilter.MinFilter(3))
    for index,(kind,*coords) in enumerate(hole.obstacles):
        if kind=='gate':
            l,t,r,b=coords
            box=inset.crop((l,t,r+1,b+1)).getbbox()
            if not box:raise ValueError(f'{hole.slug} gate misses the fairway')
            x,y=l+box[0],t+box[1]
            art=jetty(n,index,colors,box[2]-box[0],box[3]-box[1],r==159)
        else:
            cx,cy,r=coords
            x,y=cx-r,cy-r
            art=fairway_feature(n,index,colors,kind,r)
        mask=ImageChops.darker(art.getchannel('A'),inset.crop((x,y,x+art.width,y+art.height)))
        image.paste(art,(x,y),mask)


# The miniatures use absolute square pixels. A small paint vocabulary lets
# related landmarks share their hulls, thatch, windows, foliage and highlights.
class Miniature:
    def __init__(self,colors):
        self.im=Image.new('RGBA',(64,68))
        self.d=ImageDraw.Draw(self.im)
        self.colors=dict(zip('wryksatbfgvlhiqn',sum((colors[k] for k in (6,5,4,7)),[])))
        self.colors['y']='#C7473B'

    def line(self,c,*points,width=1):
        self.d.line(points,fill=self.colors[c],width=width)

    def poly(self,c,*points,edge='k'):
        self.d.polygon(points,fill=self.colors[c],outline=self.colors[edge] if edge else None)

    def box(self,c,x,y,x2,y2,edge=None):
        self.d.rectangle((x,y,x2,y2),fill=self.colors[c],outline=self.colors[edge] if edge else None)

    def oval(self,c,x,y,rx,ry,edge=None):
        self.d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=self.colors[c],outline=self.colors[edge] if edge else None)

    def palm(self,x,y,direction=1,h=24):
        # A leaning, ringed trunk and seven drooping, notched coconut fronds.
        a,b=x+direction*7,y-h
        self.oval('t',x+2,y,8,2)
        self.poly('t',x-3,y,x-1,y-12,a-1,b,a+1,b,x+2,y-9,x+3,y)
        self.line('a',x-1,y-2,x,y-10,a,b+1)
        for u in range(4,h-2,5):
            xx=x+round(7*direction*(u/h)**1.5)
            self.line('b',xx-1,y-u,xx+1,y-u+1)
        for sign in [-1,1]:
            def frond(c,*pts):
                self.poly(c,*[n+(a if j%2==0 else b) for j,n in enumerate(
                    [v if k%2 else v*sign for k,v in enumerate(pts)])],edge='l')
            frond('v',0,0,3,-7,9,-10,12,-9,8,-7,8,-5,6,-6,5,-3,1,1)
            frond('g',0,0,6,-4,12,-3,16,0,17,4,13,1,11,2,9,0,7,1,3,0)
            frond('v',0,0,7,1,10,4,11,10,8,7,6,7,6,5,4,5,4,3,1,3)
            self.line('f',a+sign,b,a+5*sign,b-2,a+10*sign,b-2)
            self.line('g',a+2*sign,b+1,a+7*sign,b+4,a+9*sign,b+7)
        self.oval('l',a,b+2,3,2)
        self.line('f',a-2,b+1,a-1,b+1)
        self.line('g',a+1,b+3,a+2,b+2)

    def piles(self,x,y,h=14):
        self.oval('n',x+1,y+1,5,1)
        self.box('t',x-3,y-h,x+3,y,edge='b')
        self.line('a',x-2,y-h+2,x-2,y-2)
        self.line('b',x+1,y-h+4,x+1,y-1)
        self.oval('a',x,y-h,3,2,'b')
        self.line('b',x-3,y-h+4,x+3,y-h+4)
        self.line('w',x-2,y-h+3,x+2,y-h+3)

    def bird(self,x,y):
        self.poly('w',x-10,y-6,x-3,y-4,x+2,y-5,x+5,y-10,x+8,y-10,
                  x+9,y-7,x+6,y-5,x+5,y-1,x+2,y+1,x-4,y,x-7,y-3)
        self.poly('q',x-8,y-5,x-2,y-4,x+2,y-3,x-1,y-1,x-4,y-2,edge=None)
        self.line('k',x+6,y-8,x+6,y-8)
        self.line('a',x+8,y-7,x+12,y-7)
        self.line('k',x+8,y-6,x+10,y-6)

    def buoy(self,x,y):
        self.oval('i',x,y+1,11,3)
        self.oval('n',x,y+1,8,2)
        self.poly('y',x-8,y-3,x-4,y-7,x-2,y-15,x+2,y-15,x+4,y-7,x+8,y-3,x+6,y,x-6,y)
        self.box('w',x-3,y-10,x+3,y-7)
        self.line('r',x-6,y-3,x+6,y-3,width=2)
        self.line('w',x-5,y-4,x-3,y-4)
        self.box('k',x-1,y-20,x+1,y-15)
        self.oval('r',x,y-20,3,3,'k')
        self.line('w',x-1,y-21,x,y-21)

    def sail(self,x,y):
        self.oval('n',x,y+1,20,2)
        self.line('i',x-18,y+3,x-5,y+3)
        self.line('k',x,y-39,x,y-3,width=2)
        self.poly('r',x+1,y-39,x+11,y-37,x+1,y-34,edge='y')
        self.poly('w',x-2,y-36,x-2,y-9,x-19,y-9,x-16,y-18,x-9,y-29)
        self.line('i',x-4,y-28,x-4,y-11)
        self.poly('r',x-11,y-25,x-3,y-29,x-3,y-23,x-14,y-20,edge=None)
        self.poly('w',x+3,y-31,x+19,y-9,x+3,y-9)
        self.poly('i',x+5,y-24,x+16,y-10,x+12,y-10,edge=None)
        self.poly('w',x-22,y-6,x+23,y-6,x+15,y+1,x-15,y+1)
        self.line('y',x-17,y-2,x+17,y-2,width=2)
        for dx in range(-13,14,5):
            self.line('k',x+dx,y-5,x+dx+1,y-5)

    def roof(self,x,y,w):
        self.poly('y',x-w,y,x-w+9,y-11,x+w-9,y-11,x+w,y)
        self.line('r',x-w+3,y-3,x-w+10,y-10,x+w-10,y-10,x+w-3,y-3)
        for dx in range(-w+10,w-8,4):
            self.line('r',x+dx,y-9,x+dx*4//3,y-3)
        self.line('k',x-w,y+1,x+w,y+1)
        self.line('w',x-w+9,y-11,x+w-9,y-11)

    def windows(self,x,y,n):
        for j in range(n):
            a=x+j*7
            self.box('n',a,y,a+4,y+6,edge='k')
            self.line('i',a+1,y+1,a+2,y+1)
            self.line('t',a-1,y+7,a+5,y+7)

    def rock(self,x,y,w=10,h=11):
        self.poly('q',x-w,y,x-w+2,y-h//2,x-w//3,y-h,x+w//3,y-h+1,
                  x+w,y-h//3,x+w,y,x+1,y+2)
        self.poly('n',x,y-h+3,x+w//3,y-h+2,x+w-1,y-3,x+w-1,y-1,x,y+1,edge=None)
        self.line('i',x-w+2,y-3,x-w//3,y-h+1,x+w//3,y-h+2)
        self.line('w',x-w,y+1,x-w+5,y+1)

    def shell(self,x,y):
        self.oval('t',x,y-1,15,4)
        self.poly('r',x-5,y,x-17,y-13,x-17,y-19,x-14,y-22,x-11,y-22,x-8,y-26,
                  x-4,y-26,x,y-28,x+4,y-26,x+8,y-26,x+11,y-22,x+14,y-22,
                  x+17,y-19,x+17,y-13,x+5,y,x+6,y+2,x-6,y+2,edge='y')
        for k in range(-3,4):
            self.line('y',x+k,y,x+k*5,y-25+abs(k)*3,width=2)
            self.line('w',x+k,y-3,x+k*5,y-27+abs(k)*3)
        self.line('w',x-5,y,x+5,y)

    def umbrella(self,x,y):
        self.oval('t',x+2,y,11,3)
        self.line('k',x,y-14,x,y)
        self.line('w',x-1,y-14,x-1,y-1)
        self.poly('w',x-13,y-10,x-10,y-16,x-6,y-19,x,y-21,x+6,y-19,x+10,y-16,
                  x+13,y-10,x+10,y-8,x+7,y-10,x+4,y-8,x,y-10,x-3,y-8,x-7,y-10,x-10,y-8)
        self.poly('r',x,y-20,x-5,y-18,x-9,y-15,x-12,y-10,x-10,y-9,x-7,y-11,x-5,y-15,edge=None)
        self.poly('r',x,y-20,x+4,y-16,x+6,y-11,x+4,y-9,x,y-11,edge=None)
        self.line('y',x,y-22,x,y-20)

    def crab(self,x,y):
        for sign in [-1,1]:
            for j in range(3):
                xx=x+sign*(16-j)
                self.line('y',x+sign*6,y-4+j*2,xx,y-4+j*3,xx+sign*2,y-1+j*3,width=2)
            xx=x+sign*15
            self.line('y',x+sign*6,y-4,xx,y-6,xx,y-11,width=3)
            self.poly('r',xx-4,y-9,xx-6,y-15,xx-4,y-19,xx,y-14,xx+3,y-19,
                      xx+5,y-13,xx+3,y-9,edge='y')
            self.line('w',xx-4,y-15,xx-3,y-13)
        self.oval('r',x,y-4,11,7,'k')
        self.line('y',x-6,y,x+6,y,width=2)
        for dx in [-4,4]:
            self.oval('w',x+dx,y-11,3,4,'k')
            self.oval('k',x+dx+1,y-11,1,2)
        self.line('k',x-2,y-5,x,y-4,x+2,y-5)

    def reef(self,x,y):
        for s in [-1,1]:
            for j in range(3):
                xx=x+s*(1+6*j)
                h=25-5*j+(4 if s==1 else 0)
                self.line('y',x,y,xx,y-8,xx,y-h,width=4)
                self.line('r',xx-1,y-8,xx-1,y-h,width=2)
                self.line('r',xx,y-h+8,xx+s*4,y-h+6,xx+s*4,y-h+2,width=3)
                self.line('w',xx-1,y-h,xx,y-h)
                self.line('w',xx+s*4,y-h+2,xx+s*4,y-h+2)
        self.rock(x-6,y,9,7)
        self.rock(x+5,y+2,8,6)

    def draw(self,name):
        L,P,R,O=self.line,self.poly,self.box,self.oval
        if name=='light':
            self.rock(42,58,10,9)
            P('w',16,56,21,19,34,19,39,56)
            P('r',19,39,20,31,35,26,36,34,edge=None)
            P('r',18,52,19,44,36,39,37,46,edge=None)
            L('y',33,22,37,54,width=2)
            R('k',24,49,30,56)
            R('a',25,50,28,56)
            for y in (25,35,43):
                R('k',26,y,28,y+3)
            R('k',16,18,39,21)
            L('w',17,19,37,19)
            R('a',20,10,35,17,'k')
            for xx in (22,26,31):
                R('w',xx,11,xx+2,15)
                L('k',xx+3,11,xx+3,16)
            P('r',17,10,26,4,29,4,38,10)
            L('w',22,8,26,6)
            L('k',27,2,27,4)
            O('r',27,2,1,1)
            self.rock(16,59,8,6)
        elif name=='twins':
            self.buoy(18,32)
            self.buoy(42,53)
            L('w',9,37,14,37)
            L('w',42,57,50,57)
        elif name=='key':
            self.palm(38,55,1,18)
            self.palm(25,57,-1,32)
        elif name in ('pier','club'):
            if name=='pier':
                for xx in (14,24,40,50):
                    self.piles(xx,56,14)
                R('t',7,38,56,44,'k')
                for xx in range(9,55,6):
                    L('a',xx,39,xx,43)
                R('a',14,25,49,39,'b')
                self.windows(17,29,2)
                R('b',35,29,43,39)
                L('s',37,33,37,35)
                self.roof(32,25,22)
                O('r',19,42,5,5,'y')
                O('k',19,42,2,2)
                L('w',19,37,19,39,width=2)
                L('w',19,45,19,47,width=2)
                L('k',48,19,48,8)
                P('r',48,8,57,10,48,12,edge=None)
            else:
                R('s',6,31,57,53,'b')
                self.roof(32,31,29)
                R('s',20,19,43,52,'b')
                self.roof(32,19,16)
                self.windows(23,23,3)
                self.windows(8,37,7)
                R('t',3,51,60,54,'b')
                R('b',27,39,36,50)
                L('s',32,40,32,50)
                for xx in (8,19,24,39,44,55):
                    R('s',xx-1,36,xx+1,50)
                    L('t',xx+1,36,xx+1,50)
                P('r',15,36,32,27,49,36)
                L('w',18,35,32,28,45,35)
                L('k',32,8,32,1)
                P('r',32,1,42,3,32,5,edge=None)
                for jj in range(3):
                    L('s',24-jj*2,54+jj*2,39+jj*2,54+jj*2,width=1)
        elif name=='mangrove':
            for x,y in ((20,45),(39,50)):
                for dx in [-9,-4,4,9]:
                    L('b',x,y-19,x,y-10,x+dx,y-5,x+dx+1,y,width=4)
                    L('t',x-1,y-19,x-1,y-10,x+dx-1,y-5,x+dx,y)
                for dx,dy in ((-8,-22),(8,-22),(-3,-30),(0,-20)):
                    O('v',x+dx,y+dy,10,8,'l')
                    O('g',x+dx-1,y+dy-3,8,5)
                    L('f',x+dx-7,y+dy-4,x+dx-4,y+dy-6,x+dx+1,y+dy-6)
                    L('l',x+dx-2,y+dy+2,x+dx+1,y+dy+3,x+dx+5,y+dy+1)
        elif name=='marina':
            self.sail(32,47)
            R('t',4,56,59,61,'k')
            for x in range(6,59,4):
                L('s',x,57,x,60)
            for x in (8,31,55):
                self.piles(x,63,11)
        elif name=='surf':
            P('n',4,44,15,38,23,28,27,18,34,12,43,10,53,14,57,23,52,20,
              44,20,40,26,41,32,47,37,55,41,52,44,edge=None)
            P('i',4,42,16,36,25,23,30,14,41,9,49,11,53,14,43,14,35,19,31,29,28,36,18,42,edge=None)
            L('w',5,40,15,35,24,22,27,16,32,12,40,9,47,10,54,14,57,21,width=3)
            for x,y,r in [(30,12,3),(39,10,3),(45,10,2),(54,18,3),(56,22,2),(49,7,1),(25,11,1),(45,36,3),(50,39,4),(37,40,2)]:
                O('w',x,y,r,r)
            P('r',9,48,14,45,46,42,50,44,44,47,15,50,edge='y')
            L('w',15,47,41,44)
        elif name=='fort':
            R('t',7,31,56,50,'b')
            for x in range(9,55,7):
                R('a',x,27,x+4,34,'b')
            for x in (5,43):
                R('a',x,20,x+15,52,'b')
                R('t',x+11,20,x+14,51)
                for dx in (0,6,12):
                    R('a',x+dx,16,x+dx+3,21,'b')
                for dy in (26,37):
                    R('b',x+5,dy,x+7,dy+5)
                L('s',x+1,23,x+13,23)
            O('b',32,44,6,7)
            R('b',26,44,38,51)
            L('k',49,19,49,6)
            P('r',49,6,59,9,49,12,edge=None)
            self.rock(17,55,9,6)
            self.rock(48,54,11,6)
        elif name=='dollar':
            O('t',32,36,19,16)
            O('s',31,33,19,16,'t')
            for dx,dy in ((0,-13),(13,-4),(8,11),(-8,11),(-13,-4)):
                x,y=31+dx,33+dy
                L('a',31,33,x,y,width=4)
                L('t',31+dx//3,33+dy//3,x,y)
                O('t',x,y,1,1)
            O('s',31,33,2,2)
        elif name=='wreck':
            L('b',22,50,39,7,width=4)
            L('a',21,50,38,7)
            L('b',14,13,49,26,width=3)
            P('w',16,16,45,27,39,36,36,31,32,34,33,27,23,31,23,25,16,26)
            P('y',39,6,53,12,42,12,38,10,edge=None)
            P('t',4,32,15,39,31,44,34,49,38,42,57,42,50,53,17,54,9,44)
            L('a',6,35,17,41,30,45)
            L('b',12,44,24,49,52,49)
            for xx,yy in ((15,42),(22,45),(44,46),(50,46)):
                O('k',xx,yy,2,2)
            self.rock(47,53,9,7)
            L('w',10,54,25,54)
        elif name=='arch':
            P('n',4,51,7,31,14,19,19,12,32,10,48,16,56,24,59,50,46,53,42,33,37,27,26,26,21,34,19,49)
            P('q',5,48,8,31,18,13,33,11,46,16,54,25,55,40,48,31,43,27,
              42,21,26,19,17,28,12,43,edge=None)
            L('i',8,35,13,24,20,15,30,13,37,15,width=2)
            L('n',30,13,26,17,26,20)
            L('i',45,18,53,27,54,34)
            self.rock(11,50,9,10)
            self.rock(52,53,9,8)
        elif name=='marsh':
            for xx in (12,15,20,40,46,49):
                L('l',xx,54,xx-1,35-xx%6,width=2)
                L('g',xx,51,xx+5,41,width=2)
                L('t',xx-1,36-xx%6,xx-1,30-xx%6,width=3)
            L('b',27,52,30,37,34,51,width=2)
            P('w',12,26,26,29,34,25,31,18,32,12,36,8,41,9,43,13,39,15,38,19,43,28,
              40,36,33,39,21,36)
            P('i',16,29,31,30,37,34,28,35,21,33,edge=None)
            P('a',41,11,55,15,42,16,edge='t')
            O('k',39,11,1,1)
            L('w',26,53,36,53)
        elif name=='gull':
            for x,y in ((16,40),(41,52)):
                self.piles(x,y,19)
                self.bird(x,y-21)
        else:
            getattr(self,name)(31,49)
        return self.im.crop(self.im.getbbox())

# Keep each vignette inside a free part of the shoreline and away from the
# timber cushion, favouring the tee for the main landmark.
VIEWS = ('light','twins','key','pier','shell','sail','crab','mangrove','marina',
         'surf','reef','fort','dollar','wreck','arch','marsh','gull','club')
DRY = {'light','key','shell','crab','fort','dollar','club','palm','umbrella'}
SECOND = ('palm','sail','umbrella','palm','umbrella','palm','shell','marsh','palm',
          'umbrella','sail','palm','umbrella','reef','palm','mangrove','palm','sail')


def berth(stamp,blocked,goal):
    best=None
    sums=np.pad(np.asarray(blocked,dtype=np.int32).cumsum(0).cumsum(1),((1,0),(1,0)))
    for scale in (1,.91,.82,.73,.64,.55):
        w,h=map(lambda n:round(n*scale),stamp.size)
        scaled=stamp if scale==1 else stamp.resize((w,h),Image.Resampling.NEAREST)
        # Integral sums keep the search independent of the map height.
        spots=sums[h:,w:]-sums[:-h,w:]-sums[h:,:-w]+sums[:-h,:-w]
        valid=np.zeros_like(spots,dtype=bool)
        valid[21:-6,3:-3]=True
        yy,xx=np.nonzero((spots==0)&valid)
        if not len(xx): continue
        edges=np.minimum(xx,160-xx-w)
        cost=abs(yy+h/2-goal)*.36+abs(edges-10)*.6+(1-scale)*100
        n=cost.argmin()
        if best is None or cost[n]<best[0]:
            best=(cost[n],int(xx[n]),int(yy[n]),scaled)
        if cost[n] < (1-scale)*100+9: break
    return best


def lagoon(size,colors,seed):
    sea=colors[7]
    im=texture(size,sea,'water')
    d=ImageDraw.Draw(im)
    # Alternate deeper, still patches with long gleaming streaks, using the
    # same eight-pixel tide cells on every hole for the ripple animator.
    for y in range(0,size[1],16):
        for x in range(0,160,16):
            phase=(x//16*13+y//16*7+seed)%11
            if phase in (0,1,3,6,7,8,10):
                d.rectangle((x+8,y+8,x+15,y+15),fill=sea[2])
            if phase in (4,5,9):
                d.rectangle((x,y,x+7,y+7),fill=sea[2])
            if phase==3:
                d.line((x+9,y+3,x+14,y+3),fill=sea[1])
                d.line((x+4,y+5,x+9,y+5),fill=sea[0])
            if phase==6:
                d.line((x+10,y+10,x+12,y+10),fill=sea[1])
                d.line((x+11,y+9,x+11,y+11),fill=sea[0])
    # Offshore swells with gaps between the caps follow the prevailing wind.
    for row in range(29+seed%4*4,size[1],41+seed%3):
        for xx in range(-9+(row%13),160,16):
            yy=row+round(4*np.sin(xx/18+seed))
            d.line((xx,yy,xx+4,yy,xx+6,yy-1,xx+13,yy-1),fill=sea[1])
            if (xx+row)%3==1:
                d.line((xx+6,yy-1,xx+10,yy-1),fill=sea[0])
    return im


def dunes(ground,colors,tide,seed):
    d=ImageDraw.Draw(ground)
    leaf,sand=colors[4:6]
    for y in range(27,ground.height-2,12):
        for x in range((y//5+seed)*13%19,158,22):
            if tide[y,x]>-4:continue
            phase=(x//5+y+seed)%4
            if phase==0:
                # Five-point starfish half buried in the beach.
                d.line((x-3,y-1,x+3,y-1),fill=sand[2])
                d.line((x,y-3,x,y+1),fill=sand[2])
                d.line((x-2,y+2,x,y,x+2,y+2),fill=sand[2])
                d.point((x,y),fill=sand[0])
            if phase in (1,3):
                for dx,dy in ((-4,-3),(-1,-5),(1,-3),(4,-5),(6,-2)):
                    d.line((x,y,x+dx,y+dy),fill=leaf[2],width=2)
                    d.line((x,y-1,x+dx,y+dy-1),fill=leaf[1])
                d.line((x-2,y,x+4,y),fill=leaf[3])
                d.point((x+2,y-3),fill=leaf[0])
    # A short warm shelf of broken wavelets runs along the beach.
    for yy in range(24,ground.height,3):
        for xx in range(1,158):
            if 6<tide[yy,xx]<8 and (xx+yy)%11<6:
                d.point((xx,yy),fill=colors[7][1])


def shore(ground,colors,patches,seed):
    # Continuous sand spits, scalloped foam at the tide line and shallow
    # aquamarine shelves. The channel itself keeps the native ripple tiles.
    size=ground.size
    y,x=np.indices((size[1],size[0]))
    tide=np.full(x.shape,500.)
    for cx,cy,w,h in patches:
        tide=np.minimum(tide,(np.hypot((x-cx)/w,(y-cy)/h)-1)*h)
    tide+=1.2*np.sin((x+seed*15)/6)+1.45*np.cos((y+x*.32)/5)+.45*np.sin((x-y)/2)
    water,sand=colors[7],colors[5]
    for cutoff,ink in ((6,water[1]),(3,water[0]),(1.5,sand[2]),(0,sand[1])):
        ground.paste(ink,(0,0,*size),Image.fromarray((tide<cutoff).astype('uint8')*255))
    d=ImageDraw.Draw(ground)
    for yy in range(20,size[1],5):
        for xx in range((yy*23+seed)%13,158,13):
            if tide[yy,xx]<-2:
                d.line((xx,yy,xx+2,yy),fill=sand[0])
                d.point((xx-1,yy+1),fill=sand[2])
            elif 3<tide[yy,xx]<7:
                d.line((xx,yy,xx+3,yy),fill=water[0])


    dunes(ground,colors,tide,seed)


def tide_window(ground,blocked,colors,goal):
    """Reserve two distinct wave cells for birds and night sparkle."""
    water=colors[7]
    sea=np.array(ground)
    deep=np.all(sea==tuple(bytes.fromhex(water[2][1:])),axis=-1)
    best=None
    for y in range(24,ground.height-15,8):
        for x in range(0,152,8):
            if blocked.crop((x,y,x+16,y+8)).getbbox():continue
            count=deep[y:y+8,x:x+16].sum()
            if count<82:continue
            cost=abs(y-goal)+abs(x-72)*.12+(128-count)*.15
            if best is None or cost<best[0]:best=cost,x,y
    if not best:
        raise ValueError('no flight window')
    _,x,y=best
    d=ImageDraw.Draw(ground)
    d.rectangle((x,y,x+15,y+7),fill=water[2])
    d.line((x+1,y+4,x+4,y+4,x+5,y+3,x+9,y+3),fill=water[1])
    d.line((x+11,y+3,x+14,y+3),fill=water[1])
    d.line((x+4,y+5,x+5,y+5),fill=water[0])
    d.point((x+13,y+5),fill=water[0])
    d.point((x+10,y+1),fill=water[1])
    d.line((x+11,y+5,x+14,y+5),fill=water[0])
    d.line((x+12,y+4,x+12,y+6),fill=water[0])
    d.line((x+2,y+1,x+2,y+3),fill=water[0])
    d.line((x+1,y+2,x+3,y+2),fill=water[0])
    return dict(x=x,y=y,w=16,h=8)


def check_window(painted,window):
    def canonical(tile):
        return min(tile[::v,::h].tobytes() for v in (1,-1) for h in (1,-1))
    ts=np.asarray(painted).reshape(-1,8,20,8,3).transpose(0,2,1,3,4).reshape(-1,8,8,3)
    keys=[canonical(tile) for tile in ts]
    k=window['y']//8*20+window['x']//8
    for index in (k,k+1):
        assert keys.count(keys[index])==1,('Gleam pattern reused',index)


def landscape(i,hole,colors):
    size=160,hole.height
    ground=lagoon(size,colors,i)
    blocked=Image.new('L',size)
    ImageDraw.Draw(blocked).polygon(hole.left+hole.right[::-1],fill=255)
    blocked=blocked.filter(ImageFilter.MaxFilter(15))
    protected=Image.new('L',size)
    views={}
    pieces=[]
    isles=[]
    primary=VIEWS[i]
    high=hole.tee[1]<hole.height/2
    targets=(50,hole.height-43) if high else (hole.height-43,50)
    # Some keys carry a forested shore, others an open ocean with a tiny cay.
    if i in (2,4,6,7,10,12,15,17):
        isles.append(((i%2)*160,hole.height//2,27,39))
    used=set()
    for j,(name,goal) in enumerate(((primary,targets[0]),(SECOND[i],targets[1]),
                                    (('buoy','rock','reef','palm','gull','bird')[i%6],hole.height//2),
                                    (('rock','palm','bird','buoy','rock','umbrella')[i%6],targets[1]))):
        if name in used:name='rock'
        used.add(name)
        spot=berth(Miniature(colors).draw(name),blocked,goal)
        if not spot:continue
        _,x,y,patch=spot
        w,h=patch.size
        if j>1 and w<13:continue
        if name in DRY:
            isles.append((x+w//2,y+h-4,w*.78+6,12+h*.17))
        if name=='marsh':isles.append((x+w//2,y+h-2,w*.66,7))
        if j<2:
            views[('primary','secondary')[j]]=dict(key=name,x=x,y=y,w=w,h=h)
        pieces.append((x,y,patch))
        ImageDraw.Draw(blocked).rectangle((x-6,y-6,x+w+6,y+h+6),fill=255)
        if j==0:
            protected.paste(patch.getchannel('A'),(x,y))
    shore(ground,colors,isles,i)
    for x,y,patch in pieces:
        ground.paste(patch,(x,y),patch)
    window=tide_window(ground,blocked,colors,targets[0])
    views['gleam']=window
    x,y=window['x'],window['y']
    ImageDraw.Draw(protected).rectangle((x,y,x+15,y+7),fill=255)
    return ground,protected,views


def trigger_template(template,slug,key):
    trigger=read(template)
    trigger['id']=rid(slug+'/trigger/'+key)
    trigger['symbol']='trigger_'+slug+'_'+key.replace('-','_')
    trigger['script'][0]['id']=rid(slug+'/event/'+key)
    return trigger


def resources(i,hole,attrs,ids):
    slug=hole.slug
    scene_path=SCENES/slug
    actor_path=scene_path/'actors'
    trigger_path=scene_path/'triggers'
    actor_path.mkdir(parents=True,exist_ok=True)
    trigger_path.mkdir(exist_ok=True)
    scene=read(SCENES/'bandstand/scene.gbsres')
    height=hole.height//8
    bg_id=rid('background/'+slug)
    scene.update(id=rid('scene/'+slug), _index=37+i, name=f'Pelican Bay {i+1:02} / {hole.name.title()}',
                 symbol='scene_'+slug, x=256*(i%9), y=1440+360*(i//9), width=20,height=height,
                 backgroundId=bg_id,paletteIds=ids,collisions=f'00{20*height:x}+')
    write_json(scene_path/'scene.gbsres',scene)
    for n in range(1,7):
        actor=read(SCENES/f'bandstand/actors/sight_{n}.gbsres')
        actor.update(id=rid(slug+f'/sight/{n}'),symbol=f'actor_{slug}_sight_{n}')
        write_json(actor_path/f'sight_{n}.gbsres',actor)
    cup=trigger_template(SCENES/'bandstand/triggers/cup.gbsres',slug,'cup')
    cup.update(name='Next hole' if i<17 else 'Replay Pelican Bay',x=hole.cup[0]//8,y=hole.cup[1]//8)
    nxt=HOLES[(i+1)%18]
    set_link(cup,rid('scene/'+nxt.slug),nxt.tee)
    write_json(trigger_path/'cup.gbsres',cup)
    if i in (8,17):
        for file,dest in (('replay-front',HOLES[0]),('replay-back',HOLES[9]),('round-menu',None)):
            action=trigger_template(SCENES/'clubhouse/triggers'/(file+'.gbsres'),slug,file)
            if dest:
                set_link(action,rid('scene/'+dest.slug),dest.tee)
            write_json(trigger_path/(file+'.gbsres'),action)
    bg=read(BACKGROUNDS/'bandstand.png.gbsres')
    bg.update(id=bg_id,name=scene['name'],symbol='bg_'+slug,filename=slug+'.png',
              width=20,height=height,imageWidth=160,imageHeight=hole.height,tileColors=attrs)
    write_json(BACKGROUNDS/(slug+'.png.gbsres'),bg)


def rail_colors(art,attrs,ramps,window):
    # The coral ramp intentionally shares turquoise with the ocean. On a
    # timber boundary its coral would tint the rail red, so retain wood there.
    indices=[]
    for value,count in re.findall(r'([0-9a-f]{2})(!|[0-9a-f]+\+)',attrs):
        indices.extend([int(value,16)]*(1 if count=='!' else int(count[:-1],16)))
    wood=tuple(bytes.fromhex(ramps[1][1]))
    tiles=np.asarray(art).reshape(-1,8,20,8,3).transpose(0,2,1,3,4).reshape(-1,8,8,3)
    for tile in np.where((tiles==wood).all(axis=3).any(axis=(1,2)))[0]:
        if indices[tile]==6:indices[tile]=1
    k=window['y']//8*20+window['x']//8
    assert indices[k:k+2]==[7,7]
    result=[]
    for p,run in groupby(indices):
        size=len(list(run))
        result.append(f'{p:02x}'+('!' if size==1 else f'{size:x}+'))
    return ''.join(result)


def build():
    anchors={}
    for i,hole in enumerate(HOLES):
        ramps,ids=get_palettes(i)
        colors=[['#'+c for c in row] for row in ramps]
        ground,landmark,views=landscape(i,hole,colors)
        anchors[hole.slug]=views
        art,protected=paint_surface(ground,landmark,hole,ramps,STRIPES[i],paint_islands)
        if hole.slug=='pelican08':
            # A second stitch keeps the pennant's upper edge distinct from
            # the mirrored rail pattern beside the bend, freeing all poses.
            x,y=hole.cup
            ImageDraw.Draw(art).point((x+2,y-9),fill=colors[3][0])
        painted,attrs=encode(art,ramps,full_scene_palette=True,pin_location=hole.cup)
        attrs=rail_colors(art,attrs,ramps,views['gleam'])
        paint_hole_id(painted,i,SHORT_NAMES[i])
        painted=fit_tiles(painted,protected)
        check_window(painted,views['gleam'])
        count=check_tile_budget(painted)
        painted.save(BACKGROUNDS/(hole.slug+'.png'),optimize=True)
        resources(i,hole,attrs,ids)
        print(f'{i+1:02} {hole.name} / {count} unique tiles',flush=True)


    write_json(Path(__file__).with_name('pelican_landmarks.json'),anchors)


if __name__=='__main__':
    build()
