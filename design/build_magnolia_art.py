"""Paint Magnolia National from its eighteen world outlines and botanical atlas."""
import json
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from build_back_four import set_link
from build_championship_art import fit_tiles, paint_surface, stamp, texture
from build_course_art import HUD, check_tile_budget, encode, write_json
from build_hud import paint_hole_id
from magnolia import HOLES, SHORT_NAMES

ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / 'project/scenes'
BACKGROUNDS = ROOT / 'assets/backgrounds'
PALETTES = ROOT / 'project/palettes'
ATLAS = Path(__file__).parent/'course-art/magnolia-landmarks.png'

# Four tints of turf and foliage suggest the different exposures of the property.
GREENS = (
    'CFDF93 A6C474 76AB65 609A59', 'C6DC89 9DC16C 69A05A 538D4F',
    'CEE3AC A3C88A 6EAA77 5A976D', 'DEDC91 ACC473 80A260 6C9356',
)
LEAVES = (
    'C3DA88 91B963 5E8C53 365F45', 'D2D489 9BB56B 698F58 395E44',
    'AFCB83 83AD6B 578A65 355D50', 'CEE1A0 99BB73 729967 415F4C',
)
FLOWERS = {
    'pink':'FFE2CE EEA5AD B56886 3E6050', 'rose':'FFE2D6 F7ADC2 C45483 425E4A',
    'gold':'FFF0AC ECCC70 A9944B 52724B', 'white':'FFF5D6 D2DFB5 90B48A 446853',
    'coral':'FFE4BE F1A78B BC736D 486A50', 'red':'FFE5B7 ECAB86 B75E63 4C6749',
    'sage':'F0E7BD C9CB96 96A775 48654E',
}
TIMBER = 'D7BE89 A58F65 72A36A 445E47'
SAND = 'FFF4CF E2D3AD A1B284 4B7258'
WATER = 'BFE6D6 89C6B6 529D9C 34777D'
RIDGE = (1,4,5,6,8,9,14,17,18)

# Atlas cell, native width, vertical anchor, side and floral color. The pin
# vista gets a second distinct feature on several of the longer holes.
VISTAS = (
    ((9,59,.73,'right'), 'white',0), ((2,61,.22,'right'), 'pink',1),
    ((10,62,.72,'right'), 'coral',3), ((2,55,.61,'right'), 'white',0),
    ((7,66,.72,'left'), 'white',1), ((11,55,.27,'right'), 'sage',2),
    ((8,52,.75,'left'), 'gold',0), ((5,56,.81,'left'), 'gold',3),
    ((9,58,.46,'right'), 'rose',0), ((6,54,.28,'right'), 'rose',1),
    ((7,61,.76,'left'), 'white',2), ((3,62,.54,'left'), 'gold',2),
    ((6,64,.79,'left'), 'rose',1), ((11,63,.72,'right'), 'sage',2),
    ((3,59,.40,'right'), 'red',2), ((2,54,.66,'left'), 'pink',2),
    ((4,56,.75,'left'), 'red',0), ((0,72,.26,'left'), 'white',1),
)
STRIPES = ((1,2),(2,-1),(0,1),(1,-1),(2,1),(0,1),(1,2),(1,-2),(2,1),
           (2,-1),(1,2),(1,1),(2,-1),(1,-2),(0,1),(1,2),(2,1),(1,-1))
CROSSINGS = {12:(82,4), 13:(70,-5), 15:(84,5)}


def rid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'pocket-putt/magnolia-national/'+name))


def read(path):
    return json.loads(path.read_text())


def get_palettes(i):
    _,flower,hue = VISTAS[i]
    turf=GREENS[hue].split()
    rows = [HUD,TIMBER.split(),turf,['FFF2C5','E9BB4D',turf[0],'284E3B'],
            LEAVES[hue].split(),SAND.split(),FLOWERS[flower].split(),WATER.split()]
    ids = [read(SCENES/'start/scene.gbsres')['paletteIds'][0]]
    keys = ('timber', f'turf_{hue}', f'pin_{hue}', f'canopy_{hue}', 'sand', flower, 'water')
    for key, row in zip(keys,rows[1:]):
        palette_id=rid('palette/'+key)
        write_json(PALETTES/('magnolia_'+key+'.gbsres'), dict(
            _resourceType='palette', id=palette_id, name='Magnolia / '+key.replace('_',' ').title(),
            colors=row))
        ids.append(palette_id)
    return rows,ids


def source_plant(index, width):
    x,y=(index%3)*96,(index//3)*80
    with Image.open(ATLAS) as image:
        cell=image.convert('RGBA').crop((x,y,x+96,y+80))
    cell=cell.crop(cell.getbbox())
    return cell.resize((width, max(1,round(cell.height*width/cell.width))),Image.Resampling.LANCZOS)


def place_vista(image,hole,spec,water):
    index,width,anchor,side=spec
    turf=Image.new('L',image.size)
    ImageDraw.Draw(turf).polygon(hole.left+hole.right[::-1],fill=255)
    forbidden=np.asarray(turf.filter(ImageFilter.MaxFilter(15)))>0
    wet=np.asarray(water)>0
    best=None
    for w in range(width,27,-3):
        patch=source_plant(index,w)
        alpha=patch.getchannel('A').point(lambda v:255 if v>=130 else 0)
        occupied=np.asarray(alpha)>0
        for x in range(1,160-w,4):
            for y in range(20,image.height-patch.height,4):
                if (occupied & forbidden[y:y+patch.height,x:x+w]).any():
                    continue
                # Keep a tree's roots or a building's foundation on land;
                # the arch bridges sit directly over the creek.
                base_y=y+patch.height-3
                at_water=wet[base_y,x+w//3:x+2*w//3].mean()
                if index!=3 and at_water>.1:
                    continue
                wrong_edge=x if side=='left' else 160-x-w
                creek=15*at_water if index==3 else 0
                score=2*w-.5*abs(y+patch.height/2-anchor*hole.height)-.23*wrong_edge+creek
                if best is None or score>best[0]:
                    best=(score,x,y,patch,alpha)
    if best is None:
        raise ValueError('No room in the landscape at '+hole.name)
    _,x,y,patch,alpha=best
    image.paste(patch,(x,y),alpha)
    lock=Image.new('L',image.size)
    lock.paste(alpha,(x,y))
    return lock


def grass_clump(leaf,flower,reeds=False):
    im=Image.new('RGBA',(20,16))
    d=ImageDraw.Draw(im)
    d.ellipse((1,8,18,14),fill=leaf[3])
    for x,y in ((2,11),(5,7),(9,9),(13,4),(16,8),(12,12)):
        d.line((8,13,x,y,x+1,y-2),fill=leaf[1])
        if reeds:
            d.line((x,y,x+1,y-3),fill=flower[1])
            d.point((x+2,y-4),fill=flower[0])
        else:
            d.line((x-1,y,x+1,y-1),fill=flower[1])
            d.point((x,y-1),fill=flower[0])
            d.point((x+1,y+1),fill=flower[2])
    return im


def water_shape(number,size):
    """Draw the actual northern approaches at Amen Corner and the Redbud pond."""
    water=Image.new('L',size)
    d=ImageDraw.Draw(water)
    if number==11:
        d.polygon([(0,28),(18,32),(30,40),(30,50),(42,62),(61,70),(65,79),
                   (59,91),(43,99),(19,103),(0,96)],fill=255)
    elif number==12:
        d.line([(-15,101),(19,94),(42,85),(67,84),(95,77),(129,69),
                (145,73),(174,68)],width=30,fill=255,joint='curve')
    elif number==13:
        d.line([(-6,64),(23,58),(46,62),(67,72),(97,72),(124,86),
                (141,101),(129,124),(118,135),(115,153),(139,178),(153,201),
                (159,224),(175,242)],width=21,fill=255,joint='curve')
    elif number==15:
        d.polygon([(-1,70),(20,75),(31,64),(50,58),(73,62),(88,70),(112,71),
                   (134,66),(159,71),(159,87),(140,94),(131,105),(114,109),(92,105),
                   (67,101),(44,107),(20,105),(-1,91)],fill=255)
    elif number==16:
        d.polygon([(-1,41),(12,34),(21,42),(32,57),(49,69),(65,82),(83,99),
                   (86,121),(77,137),(61,145),(39,147),(20,142),(11,128),(-1,116)],fill=255)
    return water


def landscape(i,h,col):
    num=i+1
    vista,flower,hue=VISTAS[i]
    leaf,sand,accent,water=col[4:8]
    ground=texture((160,h.height),leaf,'meadow')
    water_mask=water_shape(num,ground.size)
    d=ImageDraw.Draw(ground)
    if num in RIDGE:
        # Long, soft contour lines in the rough model the sloping pine banks.
        side=-1 if i%2 else 1
        for k in range(2):
            pts=[(int(78+side*x),y+k*7) for x,y in
                 ((-110,16),(-78,29),(-51,32),(-33,47),(-21,71),(-21,92),(-8,108))]
            d.line(pts,fill=leaf[1],width=2-k)
    if num in (1,3,5,8,9,10,17,18):
        # Sand-colored spectator walk, with a mown edging rather than railroad timbers.
        centers={1:(133,146,91),3:(143,108,95),5:(8,40,27),8:(17,47,20),
                 9:(149,125,91),10:(143,132,111),17:(14,46,18),18:(17,57,23)}[num]
        line=[(centers[0],-8),(centers[0]-4,h.height//4),(centers[1],h.height//2),
              (centers[2],3*h.height//4),(centers[2]+6,h.height+6)]
        d.line(line,fill=leaf[3],width=8,joint='curve')
        d.line(line,fill=sand[2],width=5,joint='curve')
        d.line(line,fill=sand[1],width=2,joint='curve')
    if water_mask.getbbox():
        ground.paste(sand[2],(0,0,*ground.size),water_mask.filter(ImageFilter.MaxFilter(9)))
        ground.paste(water[3],(0,0,*ground.size),water_mask.filter(ImageFilter.MaxFilter(3)))
        ground.paste(texture(ground.size,water,'water'),(0,0),water_mask)
    pine=source_plant(11,27)
    canopy=source_plant(1 if num%3==0 else 7,24)
    bed=grass_clump(leaf,accent,flower in ('gold','sage'))
    for row,y in enumerate(range(8,h.height,24)):
        for column,x in enumerate(range(-8,160,24)):
            site=(row*7+column*5+i*3+(row//3)*3)%19
            if water_mask.getpixel((min(159,x+12),min(h.height-1,y+11))):
                continue
            if site in (0,4,7,12,16) or site==10 and num in (7,14,17,18):
                stamp(ground,pine,x,y-4,flip=bool(column%2))
            elif site in (2,6,13):
                stamp(ground,canopy,x,y-2)
            elif site in (1,3,9,15):
                stamp(ground,bed,x,y+6,flip=bool(row%2))
    if num in (11,12,13,15,16):
        # Drifts of flowers follow the accessible bank behind the pin.
        for x in range(-5,154,16):
            y=h.cup[1]-18+((x//16)%3)*3
            if not water_mask.getpixel((max(0,x),max(0,y+6))): stamp(ground,bed,x,y)
    return ground,place_vista(ground,hole=h,spec=vista,water=water_mask)


def paint_islands(image,hole,colors,surface):
    num=int(hole.slug[-2:])
    layer=Image.new('RGBA',image.size)
    d=ImageDraw.Draw(layer)
    turf,stone=colors[2],colors[5]
    if num in CROSSINGS:
        # Horizontal deck seams, clipped to the playable neck. Soft internal
        # contrasts let the continuous dark face of each bank stay legible.
        y,slant=CROSSINGS[num]
        l=round(float(np.interp(y,[p[1] for p in hole.left],[p[0] for p in hole.left])))
        r=round(float(np.interp(y,[p[1] for p in hole.right],[p[0] for p in hole.right])))
        d.polygon([(l-7,y-8+slant),(r+7,y-8-slant),(r+7,y+7-slant),(l-7,y+7+slant)],fill=stone[2])
        for n in (-7,-2,3,7):
            d.line([(l-7,y+n+slant),(r+7,y+n-slant)],fill=turf[1] if n in (-7,7) else turf[2])
        for dx in (4,13,22):
            d.line((l+dx,y-1,l+dx+1,y+2),fill=stone[1])
    for n,(kind,x,y,r) in enumerate(hole.obstacles):
        if kind=='planter':
            k=min(r-1,7)
            outline=[(-k,-r),(k,-r),(r,-k),(r,k),(k,r),(-k,r),(-r,k),(-r,-k)]
        elif kind=='diamond':
            outline=[(0,-r),(r,0),(0,r),(-r,0)]
        else:
            raise ValueError('Unknown Magnolia obstacle '+kind)
        pts=[(x+dx,y+dy) for dx,dy in outline]
        d.polygon(pts,fill=turf[3],outline=stone[3])
        # A scalloped sand face inside the collision rim. A staggered shadow
        # and sparse rake marks distinguish deep fairway traps at game scale.
        # Rounded, notched sand pans catch the morning sun on their upper
        # lips. Their kidney silhouettes sit inside the polygon the ball hits.
        profile = ((-8,-2),(-6,-5),(-2,-7),(2,-6),(5,-4),(8,-2),(8,1),
                   (6,3),(3,4),(1,6),(-2,7),(-5,6),(-6,4),(-4,2),(-5,0))
        direction = 1 if (n+num)%2 else -1
        stretch = r/(11 if kind=='diamond' else 9)
        pan=[(x+round(direction*dx*stretch),y+round(dy*stretch))
             for dx,dy in profile]
        d.polygon([(px,py+1) for px,py in pan],fill=stone[2])
        d.polygon(pan,fill=stone[1])
        if r>=7:
            d.polygon([(round(x+.86*(px-x)),round(y+.77*(py-y))-1)
                       for px,py in pan],fill=stone[0])
            d.line((x-1,y-2,x+2,y-3),fill=stone[1])
            d.line((x+1,y+1,x+3,y),fill=stone[1])
    inset=surface.filter(ImageFilter.MinFilter(3))
    image.paste(layer,(0,0),ImageChops.darker(layer.getchannel('A'),inset))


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
    scene.update(id=rid('scene/'+slug), _index=19+i, name=f'Magnolia {i+1:02} / {hole.name.title()}',
                 symbol='scene_'+slug, x=256*(i%9), y=720+360*(i//9), width=20,height=height,
                 backgroundId=bg_id,paletteIds=ids,collisions=f'00{20*height:x}+')
    write_json(scene_path/'scene.gbsres',scene)
    for n in range(1,7):
        actor=read(SCENES/f'bandstand/actors/sight_{n}.gbsres')
        actor.update(id=rid(slug+f'/sight/{n}'),symbol=f'actor_{slug}_sight_{n}')
        write_json(actor_path/f'sight_{n}.gbsres',actor)
    cup=trigger_template(SCENES/'bandstand/triggers/cup.gbsres',slug,'cup')
    cup.update(name='Next hole' if i<17 else 'Replay Magnolia',x=hole.cup[0]//8,y=hole.cup[1]//8)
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


def build():
    for i,hole in enumerate(HOLES):
        ramps,ids=get_palettes(i)
        colors=[['#'+c for c in row] for row in ramps]
        ground,landmark=landscape(i,hole,colors)
        art,protected=paint_surface(ground,landmark,hole,ramps,STRIPES[i],paint_islands)
        painted,attrs=encode(art,ramps,full_scene_palette=True,pin_location=hole.cup)
        paint_hole_id(painted,i,SHORT_NAMES[i])
        painted=fit_tiles(painted,protected)
        count=check_tile_budget(painted)
        painted.save(BACKGROUNDS/(hole.slug+'.png'),optimize=True)
        resources(i,hole,attrs,ids)
        print(f'{i+1:02} {hole.name} / {count} unique tiles',flush=True)


if __name__=='__main__':
    build()
