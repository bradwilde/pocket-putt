"""Compose the return nine with the same native turf, cushions and park materials."""
import json
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from back_nine import HOLES
from build_back_four import COLORS, set_link
from build_championship_art import (
    bed_stamp, fit_tiles, garden_sprig, paint_diamond, paint_surface, stamp,
    stone_stamp, texture, tree_stamp,
)
from build_course_art import HUD, check_tile_budget, encode, write_json
from build_hud import paint_hole_id

ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / 'project/scenes'
PALETTES = ROOT / 'project/palettes'
BACKGROUNDS = ROOT / 'assets/backgrounds'
ATLAS = Path(__file__).parent/'course-art/back-nine-landmarks.png'

# Borrow the same wood/green/pin materials as the front nine. New ramps give
# the buildings their brick, honey, furnace, glass and lantern colors.
BASE_COURSES = ('tidepool','pinball','pinball','tidepool','lockgate',
                'tidepool','lockgate','eclipse','pinball')
BASE_INDEX = {'tidepool':0,'pinball':1,'lockgate':2,'eclipse':3}
ACCENTS = (
    'FFE2BA D38864 A35F49 573F43', 'FFEAAC E7B552 B5793F 604C36',
    'FFCE78 EB903D AC5F47 423E46', 'ECD49A B99E72 7E7870 424E54',
    'FFEBBB BDD6AF 76AF9F 3B6161', 'F6F0D0 AFE0D1 61ADAD 386675',
    'F4D198 D1975E 976A46 4C4243', 'FFDE94 D4935F AD6D54 524253',
    'FFE5B3 D08C65 B56854 584748',
)
# Place the landmark toward the opening view for each routing. Handheld pixels
# are the upper size bounds; the actual crop keeps its illustrated aspect.
BUILDINGS = (
    (66, .73, 'right'), (60, .64, 'right'), (65, .23, 'left'),
    (64, .80, 'left'), (66, .80, 'left'), (68, .36, 'right'),
    (64, .74, 'right'), (59, .24, 'right'), (72, .76, 'left'),
)
STRIPES = [(1,-1),(1,2),(1,1),(2,-1),(1,2),(1,-2),(0,1),(2,1),(1,-1)]


def rid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'pocket-putt/back-nine/'+name))


def load(path):
    return json.loads(path.read_text())


def palettes(i):
    slug=BASE_COURSES[i]
    rows=[HUD]+[r.split() for r in COLORS[BASE_INDEX[slug]]]
    rows[6]=ACCENTS[i].split()
    ids=load(SCENES/slug/'scene.gbsres')['paletteIds']
    name=HOLES[i].slug+'_landmark'
    ids[6]=rid('palette/'+name)
    write_json(PALETTES/(name+'.gbsres'),dict(_resourceType='palette',
               id=ids[6],name=HOLES[i].name.title()+' / Landmark',colors=rows[6]))
    return rows,ids


def architect(i):
    atlas=Image.open(ATLAS).convert('RGBA')
    x,y=(i%3)*80,(i//3)*80
    cell=atlas.crop((x,y,x+80,y+80))
    return cell.crop(cell.getbbox())


def place_landmark(image, hole, i):
    width,where,side=BUILDINGS[i]
    obj=architect(i)
    edges=Image.new('L',image.size)
    ImageDraw.Draw(edges).polygon(hole.left+hole.right[::-1],fill=255)
    edges=np.asarray(edges.filter(ImageFilter.MaxFilter(15)),dtype=bool)
    best=None
    # Broad settings earn a large silhouette; keep every painted pixel outside
    # the timber so the route can always be read at the real 160-pixel width.
    for w in range(width,31,-3):
        size=(w,round(obj.height*w/obj.width))
        patch=obj.resize(size,Image.Resampling.LANCZOS)
        alpha=patch.getchannel('A').point(lambda a:255 if a>=128 else 0)
        occupied=np.asarray(alpha)>0
        for x in range(1,160-w,4):
            for y in range(22,image.height-size[1]-1,4):
                if np.any(occupied & edges[y:y+size[1],x:x+w]):
                    continue
                xoff=x if side=='left' else 159-x-w
                score=w*1.8-0.34*abs(y+size[1]/2-where*image.height)-.13*xoff
                if best is None or score>best[0]:
                    best=(score,x,y,patch,alpha)
    if best is None:
        raise ValueError('No clear landmark position on '+hole.name)
    _,x,y,patch,alpha=best
    image.paste(patch,(x,y),alpha)
    lock=Image.new('L',image.size)
    lock.paste(alpha,(x,y))
    return lock


def lantern(d,x,y,accent,stone):
    d.ellipse((x-5,y+4,x+5,y+7),fill=stone[3])
    d.polygon([(x-3,y+4),(x-1,y+2),(x-1,y),(x+1,y),
               (x+1,y+2),(x+4,y+4),(x+3,y+5),(x-3,y+5)],fill=stone[1])
    d.rectangle((x-3,y-5,x+3,y),fill=stone[3])
    d.rectangle((x-2,y-4,x+2,y-1),fill=accent[0])
    d.line((x,y-4,x,y-1),fill=accent[1])
    d.polygon([(x-6,y-5),(x-5,y-6),(x-2,y-7),(x,y-10),
               (x+2,y-7),(x+5,y-6),(x+6,y-5),(x,y-4)],fill=stone[3])
    d.line((x-5,y-6,x-2,y-7,x,y-9),fill=stone[0])
    d.point((x,y-10),fill=accent[0])


def obstacle_paint(image,hole,colors,mask):
    layer=Image.new('RGBA',image.size)
    d=ImageDraw.Draw(layer)
    wood,turf,pin,leaf,stone,accent=colors[1:7]
    for kind,*val in hole.obstacles:
        if kind=='planter':
            x,y,r=val
            bevel=max(1,r-6)
            box=[(x-r+bevel,y-r),(x+r-bevel,y-r),(x+r,y-r+bevel),(x+r,y+r-bevel),
                 (x+r-bevel,y+r),(x-r+bevel,y+r),(x-r,y+r-bevel),(x-r,y-r+bevel)]
            d.polygon(box,fill=wood[1],outline=wood[3])
            d.line(box[-2:]+box[:2],fill=wood[0])
            if hole.slug=='apiary':
                for row,half in enumerate((6,7,7,6,5,3)):
                    yy=y+6-row*2
                    d.rounded_rectangle((x-half,yy-2,x+half,yy),radius=1,
                                        fill=accent[row%2],outline=accent[2])
                d.rectangle((x-1,y+2,x+1,y+5),fill=accent[3])
            elif hole.slug=='quarry':
                d.polygon([(x-r+2,y-1),(x-5,y-6),(x+1,y-6),(x+4,y-1),
                           (x+6,y+3),(x+2,y+6),(x-5,y+5)],fill=stone[2],outline=stone[3])
                d.line((x-r+2,y-1,x-5,y-6,x-1,y-6),fill=stone[0])
                d.line((x-5,y+1,x-2,y-2,x+1,y),fill=stone[1])
            else:
                d.ellipse((x-r+2,y-r+2,x+r-2,y+r-2),fill=leaf[3],outline=stone[0])
                for dx,dy in ((-6,1),(4,4),(0,-5),(6,-3),(-3,6)):
                    d.polygon([(x,y+2),(x+dx-2,y+dy),(x+dx,y+dy-3),
                               (x+dx+2,y+dy)],fill=leaf[1])
                    d.line((x+dx,y+dy-3,x+dx+1,y+dy),fill=leaf[0])
                d.ellipse((x-1,y-1,x+1,y+1),fill=pin[1])
        elif kind=='diamond':
            x,y,r=val
            paint_diamond(d,x,y,r,stone,accent)
            lantern(d,x,y+1,accent,stone)
        elif kind in ('inlet','outlet'):
            x,y,_=val
            light=accent[1] if kind=='inlet' else pin[0]
            d.polygon([(x-7,y+4),(x-6,y-3),(x-3,y-6),(x+3,y-6),
                       (x+6,y-3),(x+7,y+4)],fill=stone[1],outline=stone[3])
            d.rectangle((x-4,y-2,x+4,y+4),fill=stone[3])
            d.line((x-5,y+2,x-5,y-2,x-2,y-5,x+2,y-5),fill=light)
            for offset in (-2,2):
                d.line((x+offset,y+2,x+2*offset,y+6),fill=light)
        else:
            l,t,r,b=val
            d.rectangle((l,t,r,b),fill=wood[1],outline=wood[3])
            if hole.slug=='viaduct':
                d.rectangle((l+1,t+1,r-1,b-1),fill=wood[1])
                for yy in range(t+3,b,4):
                    d.line((l+1,yy,r-1,yy),fill=wood[3])
                    d.line((l+2+(yy-t)%5,yy-2,l+2+(yy-t)%5,yy),fill=wood[3])
                d.rectangle((l,t,r,t+2),fill=wood[0],outline=wood[3])
            elif hole.slug=='foundry':
                if r-l < b-t:
                    d.rectangle((l+1,t+1,r-1,b-1),fill=stone[2],outline=stone[0])
                    d.rectangle((l+4,t+4,r-4,b-5),fill=accent[2],outline=stone[3])
                    for yy in range(t+7,b-7,6):
                        d.line((l+6,yy,r-6,yy+3),fill=accent[1])
                        d.point((l+6,yy),fill=accent[0])
                else:
                    d.rectangle((l+1,t+1,r-1,b-1),fill=wood[1])
                    d.line((l+1,t+1,r-1,t+1),fill=wood[0])
                    for xx in range(l+4,r-3,6):
                        d.line((xx,t+2,xx+2,b-1),fill=wood[3])
                        d.point((xx-1,t+2),fill=wood[0])
            elif hole.slug=='quarry':
                d.rectangle((l,t,r,b),fill=stone[2],outline=stone[3])
                d.line((l+1,t+1,r-1,t+1),fill=stone[0])
                for xx in range(l+4,r-3,7):
                    d.line((xx,t+1,xx-1,b-1),fill=stone[3])
            elif hole.slug=='sawmill':
                if r-l < b-t:
                    for xx in range(l+1,r,3):
                        d.line((xx,t+2,xx,b-2),fill=wood[0] if xx%2 else wood[3])
                    for yy in (t+3,b-4):
                        d.line((l,yy,r,yy),fill=wood[3])
                        d.line((l,yy+1,r-1,yy+1),fill=wood[1])
                else:
                    d.line((l+1,t+1,r-1,t+1),fill=wood[0])
                    d.line((l+3,t+3,r-3,t+3),fill=wood[3])
                    for xx in (l+3,r-4):
                        d.line((xx,t,xx,b),fill=wood[3])
                        d.point((xx,b-2),fill=wood[0])
            else:
                d.rectangle((l,t,r,t+2),fill=stone[0],outline=wood[3])
                for xx in range(l+2,r-2,5):
                    d.rectangle((xx,t+3,xx+1,b),fill=stone[0])
                d.line((l,b,r,b),fill=wood[3])
    image.paste(layer,(0,0),ImageChops.darker(layer.getchannel('A'),mask))


def small_motif(hole,colors):
    """Site-specific small repeatable motifs for the garden around the rails."""
    wood,_,pin,leaf,stone,accent=colors[1:7]
    slug=hole.slug
    p=Image.new('RGBA',(24,24))
    d=ImageDraw.Draw(p)
    if slug in ('apiary','conservatory'):
        d.ellipse((1,9,22,21),fill=leaf[3],outline=stone[1])
        if slug=='apiary':
            for x,y in ((5,12),(10,8),(16,11),(13,15),(19,14)):
                d.line((x,y,x-1,y+5),fill=leaf[1])
                d.rectangle((x-2,y-1,x+2,y+1),fill=accent[0])
                d.line((x,y-2,x,y+2),fill=accent[1])
                d.point((x,y),fill=accent[3])
        else:
            for x,y in ((6,14),(12,11),(18,14),(12,17)):
                d.polygon([(x,y+1),(x-3,y-1),(x-4,y-5),(x-1,y-3),
                           (x,y-7),(x+2,y-5),(x+3,y-4),(x+4,y-2)],fill=leaf[1])
                d.point((x,y-5),fill=leaf[0])
    elif slug=='sawmill':
        for x,y in ((3,14),(8,16),(6,11)):
            d.polygon([(x,y),(x+9,y-7),(x+12,y-5),(x+12,y-2),(x+2,y+5)],fill=wood[1],outline=wood[3])
            d.ellipse((x-1,y,x+5,y+6),fill=wood[0],outline=wood[3])
            d.point((x+2,y+3),fill=wood[1])
    elif slug=='lantern':
        lantern(d,12,13,accent,stone)
    elif slug in ('quarry','foundry','viaduct'):
        for x,y,w in ((2,12,9),(13,10,7),(8,7,8)):
            d.polygon([(x,y),(x+3,y-3),(x+w,y-3),(x+w+1,y),
                       (x+w-1,y+3),(x+1,y+3)],fill=stone[2],outline=stone[3])
            d.line((x+1,y,x+3,y-2,x+w-1,y-2),fill=stone[0])
            if slug=='foundry':
                d.line((x+3,y+1,x+w-2,y+1),fill=accent[1])
    elif slug=='cascade':
        for x,y in ((2,11),(7,8),(10,16)):
            d.line((x,y,x+3,y+1,x+7,y,x+10,y-2),fill=colors[7][0])
    else:
        d.line((2,11,21,6),fill=wood[3])
        for x,y in ((4,11),(10,9),(16,8)):
            d.polygon([(x,y),(x+4,y-1),(x+2,y+4)],fill=accent[1])
            d.line((x,y,x+2,y+2),fill=accent[0])
        d.line((1,10,1,19),fill=wood[1]);d.line((22,6,22,16),fill=wood[1])
    return p


def surroundings(i,hole,colors):
    leaf,stone,accent,water=colors[4:]
    height=hole.height
    size=(160,height)
    slug=hole.slug
    shale=slug in ('foundry','quarry')
    watery=slug in ('viaduct','cascade','sawmill','lantern')
    ground=texture(size,stone if shale else leaf,'gravel' if shale else 'meadow')
    path=Image.new('L',size)
    walk=ImageDraw.Draw(path)
    if slug=='conservatory':
        for x in (21,140):
            walk.line((x,-10,x,height+10),fill=255,width=11)
        for y in (65,height//2+25,height-15):
            walk.line((0,y,160,y),fill=255,width=10)
    elif shale:
        for y in (40,86,144,191,237):
            walk.polygon([(-1,y-7),(49,y+5),(93,y-8),(135,y-3),(161,y-16),
                          (161,y-9),(135,y+3),(93,y-2),(49,y+10),(-1,y-1)],fill=255)
    else:
        centers=[
            [22,58,82,52,27,32], [134,120,72,122,142,113],
            [], [], [], [23,112,133,71,26,31], [93,138,120,76,64,16],
            [134,109,131,72,67,14], [113,145,108,47,31,60],
        ][i]
        pts=[(x,round(-20+n*(height+40)/5)) for n,x in enumerate(centers)]
        walk.line(pts,fill=255,width=46 if watery else 12,joint='curve')
    ground.paste(stone[3],(0,0,*size),path.filter(ImageFilter.MaxFilter(9 if watery else 5)))
    ground.paste(stone[1],(0,0,*size),path.filter(ImageFilter.MaxFilter(5 if watery else 3)))
    ground.paste(texture(size,water if watery else stone,'water' if watery else 'gravel'),
                 (0,0),path)
    if shale:
        # Low walls catch the light along each excavated shelf or brick yard.
        d=ImageDraw.Draw(ground)
        boundary=np.asarray(path)
        for y in range(2,height-5):
            for x in range((y%3)-1,160,7):
                if x>=0 and boundary[y,x] and not boundary[y+1,x]:
                    d.line((x,y+1,x+2,y+4),fill=stone[2])
                    d.point((x,y+1),fill=stone[0])
    grove=tree_stamp(leaf,accent,False)
    flowers=bed_stamp(leaf,accent)
    rock=stone_stamp(stone,water)
    sprig=garden_sprig(hole)
    # The original seaside brush contains teal surf. Repaint by lightness so
    # a grass bank reads as leaves when transplanted to a different scene.
    lum=np.asarray(sprig.convert('L'))
    shade=np.digitize(lum,[83,133,177])
    pixels=np.array([list(bytes.fromhex(v[1:])) for v in leaf],np.uint8)
    leaf_sprig=Image.fromarray(pixels[3-shade])
    leaf_sprig.putalpha(sprig.getchannel('A'))
    sprig=leaf_sprig
    themed=small_motif(hole,colors)
    for row,y in enumerate(range(16,height,24)):
        for col,x in enumerate(range(-16,160,24)):
            k=(row*13+col*5+(row//3)*3+i*11)%19
            wet=path.getpixel((min(159,max(0,x+12)),min(height-1,y+10)))>0
            if watery and wet:
                if k in (1,6,13,17):
                    stamp(ground,themed if slug=='cascade' else rock,x,y)
                continue
            if k in (1,4,8,11,16):
                stamp(ground,themed,x,y)
            elif k in (0,5,9,13,17):
                stamp(ground,rock if shale else grove,x,y-8,flip=bool(col%2))
            elif k in (3,10,14) and not shale:
                stamp(ground,flowers if i%2 else sprig,x,y-8,flip=bool(row%2))
            elif k in (7,18) and not shale:
                stamp(ground,sprig,x,y-8,flip=bool(row%2))
    return ground,place_landmark(ground,hole,i)


def write_resources(i,h,attrs,ids):
    number=i+10
    path=SCENES/h.slug
    (path/'actors').mkdir(parents=True,exist_ok=True)
    (path/'triggers').mkdir(exist_ok=True)
    scene=load(SCENES/'bandstand/scene.gbsres')
    bg_id=rid('background/'+h.slug)
    scene.update(id=rid('scene/'+h.slug),_index=number,name=f'Hole {number}',
                 symbol='scene_'+h.slug,x=(i+1)*256,y=360,width=20,height=h.height//8,
                 backgroundId=bg_id,paletteIds=ids,collisions=f'00{20*h.height//8:x}+')
    write_json(path/'scene.gbsres',scene)
    for n in range(1,7):
        actor=load(SCENES/f'bandstand/actors/sight_{n}.gbsres')
        actor.update(id=rid(f'{h.slug}/sight/{n}'),symbol=f'actor_sight_{n}_h{number}')
        write_json(path/'actors'/f'sight_{n}.gbsres',actor)
    cup=load(SCENES/'bandstand/triggers/cup.gbsres')
    cup.update(id=rid(h.slug+'/cup'),symbol='trigger_'+h.slug+'_cup',
               name='Next hole' if i<8 else 'Replay course',x=h.cup[0]//8,y=h.cup[1]//8)
    cup['script'][0]['id']=rid(h.slug+'/advance')
    if i<8:
        set_link(cup,rid('scene/'+HOLES[i+1].slug),HOLES[i+1].tee)
    else:
        from championship import HOLES as front
        set_link(cup,load(SCENES/'start/scene.gbsres')['id'],front[0].tee)
    write_json(path/'triggers/cup.gbsres',cup)
    bg=load(BACKGROUNDS/'bandstand.png.gbsres')
    bg.update(id=bg_id,name=f'Hole {number}',symbol='bg_'+h.slug,filename=h.slug+'.png',
              width=20,height=h.height//8,imageWidth=160,imageHeight=h.height,tileColors=attrs)
    write_json(BACKGROUNDS/(h.slug+'.png.gbsres'),bg)


def build():
    for i,hole in enumerate(HOLES):
        ramps,ids=palettes(i)
        colors=[['#'+s for s in row] for row in ramps]
        ground,landmark=surroundings(i,hole,colors)
        master,protection=paint_surface(ground,landmark,hole,ramps,STRIPES[i],obstacle_paint)
        native,attrs=encode(master,ramps,full_scene_palette=True,pin_location=hole.cup)
        paint_hole_id(native,i+9)
        native=fit_tiles(native,protection)
        count=check_tile_budget(native)
        native.save(BACKGROUNDS/(hole.slug+'.png'),optimize=True)
        write_resources(i,hole,attrs,ids)
        print(f'Hole {i+10} {hole.name}: {count} unique tiles, {landmark.getbbox()} landmark',flush=True)
    # At the turn the native round state decides between scoring and this cup link.
    switch=SCENES/'eclipse/triggers/cup.gbsres'
    cup=load(switch)
    cup['name']='Next hole'
    set_link(cup,rid('scene/'+HOLES[0].slug),HOLES[0].tee)
    write_json(switch,cup)


if __name__=='__main__':
    build()
