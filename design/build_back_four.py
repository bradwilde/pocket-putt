"""Paint the tidal, arcade, canal and astronomical greens as native pixel art.

Physical outlines and both interactive pads are read from back_four. Rebuild
the native paintings, static HUDs, palette maps and rail tables together.
"""
import json
import math
import random
import uuid
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from back_four import BUMPERS, GATES, INLET, OUTLET, LAYOUTS, write_collision
from build_course_art import HUD, check_tile_budget, encode, write_json
from build_hud import paint_hole_id, word

ROOT = Path(__file__).resolve().parents[1]
BACKGROUND = ROOT / 'assets/backgrounds'
SCENES = ROOT / 'project/scenes'
MASTERS = ROOT / 'design/course-art'

# Rail, grass, flag, outer landscape, accent landscape, landmark. Grass shares
# one value in the rail and flag families to give turf a continuous contact edge.
COLORS = [
    ['F5C891 B38269 529F88 564F55', 'CBDE99 90CAA0 529F88 368875',
     'FFF4CF EF805C 90CAA0 274F52', 'C8ECE0 7FD2C3 438FA4 345D78',
     'ECDAB0 B7BD99 748F7D 3F705F', 'FFF3CB DD7957 947465 414F5D'],
    ['FFCF78 BD6C59 539876 51364D', 'D9ECA0 91C38B 539876 3B7965',
     'FFF4CD F78788 91C38B 374254', 'D6A6B1 986B90 624D76 3C3858',
     'FFDB8D EF8B64 B45672 66455D', 'FFF0B5 E9AD6D B85D82 4F3B61'],
    ['EDCE9D AC9C82 669755 4A5662', 'DAE8A2 A5BB69 669755 527B45',
     'FFF0C2 ED8D54 A5BB69 394D4A', 'CADDD3 95B8B4 608F9D 476D83',
     'CBC29E 989F82 687E76 435F5D', 'F4CD94 C89062 8C6D60 4B5861'],
    ['E0CCA1 A0989E 548D91 474C64', 'C4E2C9 8BB9AC 548D91 3C727E',
     'FFF0AE EAA574 8BB9AC 35415B', 'D5CCDD 9A91AF 685F85 3A405F',
     'D8E4D7 9AAEC0 707D9D 425674', 'F5DFA4 CBAC85 A67DA9 484663'],
]


def resource_id(path):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'crazy-shot/front-nine/{path}'))


def ramp_colors(index):
    return [['#' + s for s in colors.split()] for colors in COLORS[index]]


def rock(d, x, y, w, h, ramp):
    hi, mid, shade, dark = ramp
    body = [(x, y-2), (x+2, y-h+2), (x+w//2, y-h), (x+w-2, y-h+1),
            (x+w, y-2), (x+w-2, y), (x+2, y)]
    d.polygon(body, fill=shade, outline=dark)
    d.line(body[1:4], fill=hi)
    d.line((x+3, y-h+3, x+w//2, y-h+2), fill=mid)
    d.line((x+w-3, y-3, x+w-5, y-1), fill=dark)


def wave(d, x, y, width, c):
    d.line([(x,y), (x+width//2,y), (x+width//2+1,y-1), (x+width,y-1)], fill=c)


def lighthouse(im, ramps, rng):
    water, sand, tower = ramps[3:]
    d = ImageDraw.Draw(im)
    d.rectangle((0,17,159,143), fill=water[2])
    for y in range(18,144,6):
        for j in range(5):
            x = (j*36+(y//6%5)*11)%165-4
            wave(d,x,y,7+(j*3)%8,water[1 if j%3 else 3])
    for x,y,w,h in [(26,59,30,15),(130,111,22,8),(12,86,12,6),(72,24,8,4),
                      (116,132,15,6),(8,37,11,4)]:
        d.ellipse((x-w//2-5,y-3,x+w//2+4,y+4),fill=water[1])
        d.line((x-w//2-5,y+1,x-w//2,y+2),fill=water[0])
        d.line((x+w//2-3,y+2,x+w//2+4,y),fill=water[0])
        rock(d,x-w//2,y,w,h,sand)
        for k in range(w//4):
            xx=x+rng.randrange(-w//3,w//3+1)
            d.line((xx,y-4,xx+1,y-7),fill=sand[3])
    x,y=27,54
    d.polygon([(x-8,y),(x-5,y-23),(x+4,y-23),(x+8,y)], fill=tower[0],outline=tower[3])
    d.polygon([(x+3,y-22),(x+5,y-21),(x+7,y-1),(x+3,y-1)],fill=tower[2])
    d.polygon([(x-5,y-13),(x+5,y-14),(x+6,y-8),(x-6,y-7)],fill=tower[1])
    d.rectangle((x-7,y-25,x+6,y-23),fill=tower[3])
    d.rectangle((x-4,y-30,x+3,y-26),fill=tower[0],outline=tower[3])
    d.line((x,y-29,x,y-26),fill=tower[2])
    d.polygon([(x-7,y-30),(x-1,y-34),(x+6,y-30)],fill=tower[1],outline=tower[3])
    d.rectangle((x-1,y-5,x+2,y),fill=tower[3])
    d.point((x-1,y-18),fill=tower[3])
    for cx,cy in [(137,90),(15,71)]:
        d.polygon([(cx-3,cy+1),(cx+4,cy+1),(cx+2,cy+3),(cx-1,cy+3)],fill=tower[3])
        d.line((cx,cy-6,cx,cy),fill=tower[0])
        d.polygon([(cx+1,cy-5),(cx+4,cy),(cx+1,cy)],fill=tower[1])
    # Small seagulls above the exposed shoals.
    for x,y in [(55,26),(63,31),(121,108),(9,61)]:
        d.line([(x-3,y-1),(x-1,y),(x,y+1),(x+1,y-1),(x+3,y-2)],fill=water[0])


def star(d, x, y, size, c):
    d.line((x-size,y,x+size,y),fill=c)
    d.line((x,y-size,x,y+size),fill=c)
    if size>2:
        d.rectangle((x-1,y-1,x+1,y+1),fill=c)


def arcade(im, ramps, rng):
    wood, brass, badge = ramps[3:]
    d=ImageDraw.Draw(im)
    d.rectangle((0,17,159,143),fill=wood[3])
    for y in range(18,145,8):
        d.line((3,y,156,y+1),fill=wood[2])
    for x in [1,154]:
        d.rectangle((x,18,x+5,143),fill=brass[2],outline=wood[1])
        for y in range(23,143,10):
            d.rectangle((x+2,y,x+3,y+2),fill=brass[0])
    # Backbox with enamel cabinet surround, a tilt annunciator and a row of bulbs.
    d.polygon([(8,25),(13,20),(49,20),(55,25),(51,46),(12,49),(6,44)],fill=wood[1],outline=wood[3])
    d.polygon([(10,26),(15,22),(47,22),(51,26),(47,42),(12,45)],fill=brass[2],outline=brass[1])
    d.rectangle((14,26,45,36),fill=badge[3],outline=brass[0])
    word(d,20,29,"TILT",brass[0])
    for x in [16,23,30,37,44]:
        d.ellipse((x,38,x+2,40),fill=brass[0])
    for x,y in [(17,63),(136,37),(13,126),(148,127)]:
        star(d,x,y,4,brass[1])
        star(d,x,y,2,brass[0])
    for x,y in [(24,82),(137,54),(9,102),(151,82),(40,134),(120,131)]:
        star(d,x,y,2,wood[0])
    # Inlaid arrows point up the two side alleys of the cabinet.
    for x,y in [(19,70),(13,89),(138,49),(145,65)]:
        d.polygon([(x,y-4),(x+4,y),(x+2,y),(x+2,y+6),(x-2,y+6),(x-2,y),(x-4,y)],fill=brass[1])
        d.point((x,y-2),fill=brass[0])
    for x,y,mirror in [(19,132,1),(142,132,-1)]:
        tip=(x+mirror*18,y+4)
        d.line((x,y,*tip),fill=wood[1],width=5)
        d.line((x,y-1,tip[0],tip[1]-1),fill=brass[1],width=3)
        d.ellipse((x-3,y-3,x+3,y+3),fill=brass[0],outline=wood[1])
        d.point((x,y),fill=brass[3])


def masonry(d, box, ramp, pitch=8):
    x0,y0,x1,y1=box
    hi,mid,shade,dark=ramp
    d.rectangle(box,fill=mid,outline=dark)
    for i,y in enumerate(range(y0+1,y1,4)):
        d.line((x0+1,y,x1-1,y),fill=shade)
        for x in range(x0+2+(i%2)*3,x1-1,pitch):
            d.line((x,y,x,y+2),fill=shade)
            d.point((x+1,y+1),fill=hi)


def canal(im, ramps, rng):
    water, stone, brick=ramps[3:]
    d=ImageDraw.Draw(im)
    d.rectangle((0,17,159,143),fill=water[2])
    for i in range(160):
        x,y=rng.randrange(160),rng.randrange(18,144)
        wave(d,x,y,rng.randrange(2,8),water[1 if i%5 else 3])
    masonry(d,(0,80,22,143),stone)
    masonry(d,(0,113,39,143),stone)
    masonry(d,(127,18,159,65),stone)
    for x in range(129,160,9):
        d.line((x,60,x-1,74),fill=water[0])
        d.line((x+2,61,x+2,70),fill=water[1])
        wave(d,x-2,74,7,water[1])
    # A working lock keeper's cabin, pitched slate roof, glazed windows and chimney.
    masonry(d,(2,96,25,116),brick)
    d.polygon([(0,96),(7,86),(22,86),(30,96)],fill=brick[3],outline=stone[3])
    d.line((7,87,21,87),fill=brick[0])
    d.line((4,93,26,93),fill=brick[2])
    d.rectangle((18,82,21,88),fill=brick[2])
    d.line((17,82,22,82),fill=brick[0])
    for x in (5,16):
        d.rectangle((x,100,x+5,105),fill=water[3],outline=brick[0])
        d.point((x+1,101),fill=water[0])
    d.rectangle((10,108,14,115),fill=brick[3])
    for x,y in [(8,126),(34,135),(139,32),(149,48)]:
        d.ellipse((x-3,y+1,x+4,y+3),fill=stone[3])
        d.rectangle((x-2,y-3,x+2,y+1),fill=brick[3])
        d.ellipse((x-3,y-4,x+3,y-2),fill=brick[1],outline=brick[3])
    for x,y in [(3,46),(14,61),(151,95),(156,86),(43,19)]:
        for j in (0,2,4):
            d.line((x+j,y,x+j-1,y-5-j),fill=stone[3])
            d.point((x+j-1,y-6-j),fill=brick[0])


def observatory(im, ramps, rng):
    dust, sky, dome=ramps[3:]
    d=ImageDraw.Draw(im)
    d.rectangle((0,17,159,143),fill=dust[3])
    # Distant ringed planet and the foreground observatory share a diagonal.
    d.ellipse((-14,18,40,56),fill=dust[2],outline=dust[1])
    d.arc((-18,23,42,41),8,166,fill=dust[1],width=2)
    d.ellipse((7,29,14,32),fill=dust[1])
    d.ellipse((18,38,27,42),fill=dust[1])
    d.arc((-24,23,52,49),0,192,fill=dome[0],width=2)
    for i in range(85):
        x,y=rng.randrange(160),rng.randrange(18,144)
        if (x-13)**2+(y-37)**2<29**2:continue
        if i%11==0:
            star(d,x,y,2,sky[0])
        else:
            d.point((x,y),fill=sky[1 if i%3 else 0])
    # Raised stone plinth and copper slit dome on the south-east headland.
    d.polygon([(85,142),(97,124),(108,121),(120,114),(138,116),(153,108),(159,110),(159,143)],fill=dust[2])
    d.line([(85,142),(97,124),(108,121),(120,114),(138,116),(153,108),(159,110)],fill=sky[1])
    masonry(d,(107,111,149,135),dome)
    d.ellipse((103,91,152,128),fill=sky[1],outline=sky[3])
    d.rectangle((102,111,153,123),fill=sky[3])
    d.rectangle((106,113,149,122),fill=dome[2],outline=dome[3])
    d.arc((112,91,145,129),180,357,fill=sky[2],width=2)
    d.arc((120,91,136,129),180,357,fill=dome[0],width=2)
    d.line((105,110,151,110),fill=sky[0])
    d.line((105,113,151,113),fill=dome[0])
    d.line((114,108,131,94),fill=dome[3],width=5)
    d.line((115,106,129,94),fill=dome[0],width=2)
    for x in [110,119,137,146]:
        d.rectangle((x,116,x+2,119),fill=sky[3])
    d.rectangle((124,124,132,134),fill=dome[3],outline=dome[1])
    d.line((104,135,152,135),fill=sky[2])
    for i in range(5):
        d.line((118-i,136+i,136+i,136+i),fill=dust[1 if i%2 else 2])


def fairway(im, hole, index, ramps):
    rail,turf,flag=ramps[:3]
    perimeter = hole.left + hole.right[::-1]
    d = ImageDraw.Draw(im)
    # Thicker shadow on the bottom right gives the timber or masonry fascia depth.
    shadow=[(x+2,y+3) for x,y in perimeter]
    d.line(shadow+[shadow[0]],fill=rail[3],width=7,joint='curve')
    d.line(perimeter+[perimeter[0]],fill=rail[3],width=9,joint='curve')
    d.line(perimeter+[perimeter[0]],fill=rail[1],width=6,joint='curve')
    d.line(perimeter+[perimeter[0]],fill=rail[0],width=3,joint='curve')
    d.polygon(perimeter,fill=turf[2])
    mask=Image.new('1',im.size)
    ImageDraw.Draw(mask).polygon(perimeter,fill=1)
    stripes=Image.new('RGB',im.size,turf[2])
    ink=ImageDraw.Draw(stripes)
    for y in range(20,143):
        for x in range(160):
            if index==0: phase=(x+2*y)//21
            elif index==1: phase=(abs(x-84)+y)//17
            elif index==2: phase=(y+(x//30))//11
            else: phase=(x+int(6*math.sin(y/12)))//16
            if phase%2==0:
                ink.point((x,y),fill=turf[3])
    im.paste(stripes,mask=mask)
    d=ImageDraw.Draw(im)
    # A dark collar, two values of apron grass and a fine lip make each greening
    # footprint legible even when the flag shares a tile with the course rail.
    outline=hole.apron
    d.polygon([(x,y+2) for x,y in outline],fill=turf[3])
    d.polygon(outline,fill=turf[1])
    d.line(outline+[outline[0]],fill=turf[0],width=1)
    for x,y in outline[1:-1:3]:
        d.point((x+1,y+1),fill=turf[0])
    tx,ty=hole.tee
    d.rounded_rectangle((tx-9,ty-4,tx+9,ty+4),radius=2,fill=turf[3])
    for x in (tx-10,tx+9):
        d.rectangle((x,ty-3,x+1,ty+3),fill=rail[1])
        d.point((x,ty-3),fill=rail[0])
    for x in range(tx-6,tx+8,4):
        d.point((x,ty+2),fill=turf[1])
    cx,cy=hole.cup
    d.ellipse((cx-3,cy-1,cx+3,cy+2),fill=flag[3])
    d.line((cx-2,cy+2,cx+1,cy+2),fill=turf[0])
    d.line((cx,cy-10,cx,cy),fill=flag[0])
    d.polygon([(cx+1,cy-10),(cx+9,cy-8),(cx+6,cy-6),(cx+1,cy-6)],fill=flag[1])
    d.point((cx+2,cy-9),fill=flag[0])
    if index==1:
        flash=ramps[5]
        for x,y,r in BUMPERS:
            pts=[(x,y-r),(x+r,y),(x,y+r),(x-r,y)]
            d.polygon(pts,fill=flash[2],outline=flash[3])
            d.line(pts[3:]+pts[:2],fill=flash[0],width=2)
            inner=[(x,y-r+3),(x+r-3,y),(x,y+r-3),(x-r+3,y)]
            d.polygon(inner,fill=flash[1],outline=flash[3])
            d.polygon([(x,y-3),(x+3,y),(x,y+3),(x-3,y)],fill=flash[0])
    if index==2:
        mechanism=Image.new('RGB',im.size)
        active=Image.new('1',im.size)
        g=ImageDraw.Draw(mechanism)
        a=ImageDraw.Draw(active)
        brick=ramps[5]
        for xl,yt,xr,yb in GATES:
            a.rectangle((xl,yt,xr,yb),fill=1)
            g.rectangle((xl,yt,xr,yb),fill=brick[2],outline=brick[3])
            g.line((xl+1,yt+1,xr-1,yt+1),fill=brick[0])
            for x in range(xl+2,xr-2,7):
                g.line((x,yt+2,x+4,yb-1),fill=brick[1])
                g.point((x,yt+2),fill=brick[3])
            tip=xr if xl==0 else xl
            g.rectangle((tip-1,yt,tip+1,yb),fill=brick[0])
        im.paste(mechanism,mask=ImageChops.logical_and(mask,active))
        for x,y in [(36,97),(126,72)]:
            d.ellipse((x-4,y-4,x+4,y+4),fill=brick[1],outline=brick[3])
            d.line((x-3,y,x+3,y),fill=brick[0])
            d.line((x,y-3,x,y+3),fill=brick[0])
            d.point((x,y),fill=brick[3])
    if index==3:
        for (x,y),color in [(INLET,ramps[5][2]),(OUTLET,ramps[5][0])]:
            d.ellipse((x-6,y-5,x+6,y+5),fill=ramps[5][3],outline=color)
            d.arc((x-4,y-3,x+4,y+3),185,345,fill=color)
            if (x,y)==OUTLET:
                d.line([(x-2,y+1),(x,y-1),(x+2,y+1)],fill=color)
            else:
                d.line([(x-2,y-1),(x,y+1),(x+2,y-1)],fill=color)
    d.rectangle((0,16,159,17),fill=rail[3])
    d.line((0,17,159,17),fill=rail[0])


def paint(index):
    ramps=ramp_colors(index)
    image=Image.new('RGB',(160,144),'#08464A')
    scenery=[lighthouse,arcade,canal,observatory][index]
    scenery(image,ramps,random.Random(0xF90+index))
    fairway(image,LAYOUTS[index],index,ramps)
    return image


def plug_scene(h, i, attributes, palettes):
    def model(rel):
        return json.loads((SCENES/'bandstand'/rel).read_text())
    scene_id=resource_id(f'scene/{h.slug}')
    bg_id=resource_id(f'background/{h.slug}')
    path=SCENES/h.slug
    for sub in ['actors','triggers']:
        (path/sub).mkdir(parents=True,exist_ok=True)
    scene=model('scene.gbsres')
    scene.update(id=scene_id,_index=6+i,name=f'Hole 0{6+i}',symbol='scene_'+h.slug,
                 x=1280+i*256,backgroundId=bg_id,paletteIds=[scene['paletteIds'][0],*palettes])
    write_json(path/'scene.gbsres',scene)
    for k in range(1,7):
        actor=model(f'actors/sight_{k}.gbsres')
        actor.update(id=resource_id(f'{h.slug}/sight/{k}'),symbol=f'actor_sight_{k}_h{6+i}')
        write_json(path/'actors'/f'sight_{k}.gbsres',actor)
    return_to_tee=i==3
    trigger=model('triggers/cup.gbsres')
    trigger.update(id=resource_id(f'{h.slug}/cup'),symbol=f'trigger_{h.slug}_cup',
                   x=h.cup[0]//8,y=h.cup[1]//8,name='Replay course' if return_to_tee else 'Next hole')
    next_id=json.loads((SCENES/'start/scene.gbsres').read_text())['id'] if return_to_tee else resource_id('scene/'+LAYOUTS[i+1].slug)
    landing=(69,129) if return_to_tee else LAYOUTS[i+1].tee
    set_link(trigger,next_id,landing)
    trigger['script'][0]['id']=resource_id(f'{h.slug}/advance')
    write_json(path/'triggers/cup.gbsres',trigger)
    bg=json.loads((BACKGROUND/'bandstand.png.gbsres').read_text())
    bg.update(id=bg_id,name=f'Hole 0{6+i}',symbol='bg_'+h.slug,filename=h.slug+'.png',tileColors=attributes)
    write_json(BACKGROUND/(h.slug+'.png.gbsres'),bg)


def set_link(trigger,scene,tee):
    args=trigger['script'][0]['args']
    args['sceneId']=scene
    args['x']['value']=tee[0]//8
    args['y']['value']=tee[1]//8


def main():
    write_collision()
    for i,hole in enumerate(LAYOUTS):
        master=paint(i)
        master.save(MASTERS/(hole.slug+'.png'),optimize=True)
        strings=[HUD]+[s.split() for s in COLORS[i]]
        native,attributes=encode(master,strings)
        paint_hole_id(native,i+5)
        count=check_tile_budget(native)
        native.save(BACKGROUND/(hole.slug+'.png'),optimize=True)
        ids=[]
        for k,material in enumerate(['rail','green','pin','landscape','detail','landmark'],1):
            name=hole.slug+'_'+material
            pid=resource_id('palette/'+name)
            palette=dict(_resourceType='palette',id=pid,name=hole.slug.title()+' / '+material.title(),colors=strings[k])
            write_json(ROOT/'project/palettes'/(name+'.gbsres'),palette)
            ids.append(pid)
        plug_scene(hole,i,attributes,ids)
        print(f'{hole.slug}: {count} background tiles')
    p=SCENES/'bandstand/triggers/cup.gbsres'
    gate=json.loads(p.read_text());gate['name']='Next hole'
    set_link(gate,resource_id('scene/tidepool'),LAYOUTS[0].tee)
    write_json(p,gate)


if __name__=='__main__':
    main()
