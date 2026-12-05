"""Fit the four painted park landscapes to their playable greens and encode them for GBC."""
import json
import math
import uuid
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from back_four import BUMPERS, GATES, INLET, OUTLET, LAYOUTS, write_collision
from build_course_art import HUD, check_tile_budget, encode, write_json
from build_hud import paint_hole_id
from front_greens import paint_apron

ROOT = Path(__file__).resolve().parents[1]
BACKGROUND = ROOT / 'assets/backgrounds'
SCENES = ROOT / 'project/scenes'
MASTERS = ROOT / 'design/course-art'
SURROUNDS = MASTERS / 'surrounds'

# Timber, turf and pin carry the shared park colors. Four local material
# palettes cover tree canopies, stone, building accents and water or shade.
COLORS = [
    ['E8BC88 B37C55 499E79 57443E', 'A8D79C 68B994 499E79 39886F',
     'FFEDBD ED8768 A8D79C 2D5148', 'CBD07E 91AF70 4E7A61 244B53',
     'F2DCA6 B7A67F 75816E 36535B', 'FAE6AF D1936F 80685C 314352',
     'CAE5C7 6FBEB5 308D98 24596B'],
    ['EDC18F AB7550 7AA55E 604B42', 'C1D98F 97BF75 7AA55E 678F53',
     'FFEBC2 E28260 C1D98F 3B5140', 'E6D994 A5B16B 5A8059 294D4F',
     'EDC18C CB7A61 788864 385B53', 'FFE0A6 DB9469 A65E55 583E42',
     'DAD0B2 9DB497 668E7B 31605D'],
    ['E7BB88 AF7E59 599E76 5C4944', 'AFD7A0 7CBA91 599E76 488966',
     'FFF1C8 E78A65 AFD7A0 305345', 'D8D686 99B06E 5B805E 2B5053',
     'EDDDAC BDAA82 848A70 4F625C', 'F7D39C BE8D69 826A5B 3A444E',
     'C7DFCD 84B7A8 38939A 2F6172'],
    ['DAAF88 9D7460 618C79 544653', 'B0CAA0 85AC91 618C79 527D6C',
     'FFE8C1 E58A70 B0CAA0 374D4C', 'B6B68B 7B9181 4B6575 253F62',
     'E6C992 A79A80 667B7A 344F69', 'F3D39A C09872 AE8CB7 444357',
     'BDD7C4 85A6A8 48788E 2A4D71'],
]

MOWING_LINES = (
    (((78, 57), (85, 50), (91, 46)), ((123, 34), (131, 37), (135, 40))),
    (((58, 47), (64, 40), (71, 37)), ((103, 55), (111, 52), (114, 49))),
    (((28, 49), (32, 43), (37, 39)), ((59, 36), (65, 36), (70, 38))),
    (((92, 44), (99, 38), (105, 36)), ((128, 60), (134, 55), (135, 51))),
)


def resource_id(path):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'crazy-shot/front-nine/{path}'))


def paint_timber(image, outline, mask, wood):
    """Draw planks directly outside the collision line, including their raised face."""
    highlight, grain, _, dark = wood
    outer = mask.filter(ImageFilter.MaxFilter(9))
    image.paste(dark, (1, 3), outer)
    image.paste(dark, (0, 0), outer)
    cap = mask.filter(ImageFilter.MaxFilter(7))
    image.paste(grain, (0, 0), cap)

    # A slanted joint or peg is visible on each actual piece of timber. Clip
    # the highlights to the rim so they can never move the grass contact edge.
    painted = image.copy()
    d = ImageDraw.Draw(painted)
    for i, ((x, y), (nx, ny)) in enumerate(zip(outline, outline[1:] + outline[:1])):
        dx, dy = nx - x, ny - y
        length = math.hypot(dx, dy)
        along = dx / length, dy / length
        normal = -along[1], along[0]

        def plank(distance, offset):
            return (round(x + along[0]*distance + normal[0]*offset),
                    round(y + along[1]*distance + normal[1]*offset))

        if normal[0] + normal[1] < 0.55:
            d.line([plank(1, 2.6), plank(length-1, 2.6)], fill=highlight)
        for seam in range(5 + (i*3)%9, int(length)-1, 17):
            d.line([plank(seam, 0.6), plank(seam+1, 3.5)], fill=dark)
            d.point(plank(seam+2, 2.6), fill=highlight)
        if length > 21:
            d.line([plank(length*.6, 1.2), plank(length*.6+3, 1.2)], fill=highlight)
    image.paste(painted, (0, 0), ImageChops.subtract(outer, mask))


def paint_bumpers(image, wood, accent):
    draw = ImageDraw.Draw(image)
    # Brass rim, varnished timber fascia and an enamel insert, with the four
    # playable diamond faces running along the colored outer rim.
    for x, y, r in BUMPERS:
        def diamond(radius, lift=0):
            return [(x, y-radius+lift), (x+radius, y+lift),
                    (x, y+radius+lift), (x-radius, y+lift)]
        draw.polygon(diamond(r, 2), fill=wood[3])
        draw.polygon(diamond(r), fill=wood[1], outline=wood[3])
        draw.line(diamond(r)[3:] + diamond(r)[:2], fill=accent[0], width=1)
        draw.polygon(diamond(r-3), fill=accent[2], outline=wood[3])
        draw.line(diamond(r-4)[3:] + diamond(r-4)[:2], fill=accent[1])
        draw.ellipse((x-3, y-3, x+3, y+3), fill=accent[1], outline=accent[3])
        draw.line((x-1, y-2, x+1, y-2), fill=accent[0])
        draw.point((x-2, y-1), fill=accent[0])


def paint_gates(image, mask, wood, iron):
    gates = Image.new('RGBA', image.size)
    draw = ImageDraw.Draw(gates)
    for xl, yt, xr, yb in GATES:
        draw.rectangle((xl+1, yt+2, xr+1, yb+2), fill=wood[3])
        draw.rectangle((xl, yt, xr, yb), fill=wood[1], outline=wood[3])
        draw.line((xl+1, yt+1, xr-1, yt+1), fill=wood[0])
        for brace in range(xl + 4, xr - 4, 9):
            draw.line((brace, yt+2, brace+4, yb-1), fill=wood[3])
            draw.point((brace+1, yt+2), fill=wood[0])
        tip = xr if xl == 0 else xl
        draw.line((tip, yt+1, tip, yb-1), fill=iron[0])
    image.paste(gates, (0, 0), ImageChops.darker(mask, gates.getchannel('A')))
    draw = ImageDraw.Draw(image)
    for x, y in [(36, 97), (126, 72)]:
        draw.ellipse((x-4,y-4,x+4,y+4), fill=iron[2], outline=iron[3])
        draw.arc((x-4,y-4,x+4,y+4), 155, 308, fill=iron[0])
        draw.line((x-2,y,x+2,y), fill=iron[1])
        draw.line((x,y-2,x,y+2), fill=iron[1])
        draw.point((x,y), fill=iron[0])


def paint_wells(image, accent):
    draw = ImageDraw.Draw(image)
    # The two iron rings share a sunken lip. Inward/outward chevrons keep
    # the direction readable even on a dim display.
    for (x, y), color, step in [(INLET, accent[2], 1), (OUTLET, accent[0], -1)]:
        draw.ellipse((x-6,y-4,x+6,y+6), fill=accent[3])
        draw.ellipse((x-6,y-5,x+6,y+4), fill=accent[3], outline=color)
        draw.arc((x-4,y-3,x+4,y+3), 182, 339, fill=color)
        draw.line([(x-2,y-step),(x,y+step),(x+2,y-step)], fill=color)


def paint(index, surrounding):
    hole = LAYOUTS[index]
    if surrounding.size != (160, 144):
        raise ValueError(f'{hole.slug} needs a native 160 × 144 surroundings painting')
    image = surrounding.convert('RGB')
    strings = [HUD] + [material.split() for material in COLORS[index]]
    wood, turf, _, _, stone, accent, _ = [
        ['#' + color for color in ramp] for ramp in strings[1:]]
    outline = hole.left + hole.right[::-1]
    mask = Image.new('L', image.size)
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    paint_timber(image, outline, mask, wood)

    fairway = Image.new('RGB', image.size, turf[2])
    draw = ImageDraw.Draw(fairway)
    # Like the opening holes, broad, low-contrast cuts lead across the
    # playing surface. Integer slopes keep the turf repeatable in VRAM.
    run, rise, width = [(1, 2, 27), (1, -1, 20), (1, 3, 39), (2, 1, 26)][index]
    for y in range(18, 140):
        for x in range(160):
            if (x*run + y*rise) // width % 2:
                draw.point((x, y), fill=turf[3])
    image.paste(fairway, (0, 0), mask)
    draw = ImageDraw.Draw(image)
    draw.line(outline+[outline[0]], fill=wood[3])
    tx, ty = hole.tee
    draw.rounded_rectangle((tx-9,ty-4,tx+9,ty+4), radius=2, fill=turf[3])
    draw.line((tx-6,ty+3,tx+6,ty+3), fill=turf[1])
    for x in (tx-10,tx+9):
        draw.rectangle((x,ty-3,x+1,ty+3), fill=wood[1])
        draw.point((x,ty-3), fill=wood[0])

    paint_apron(image, hole.apron, outline, MOWING_LINES[index], hole.cup,
                (10, 10, 9, 10)[index], 8, strings)
    if hole.slug == 'pinball':
        paint_bumpers(image, wood, accent)
    elif hole.slug == 'lockgate':
        paint_gates(image, mask, wood, stone)
    elif hole.slug == 'eclipse':
        paint_wells(image, accent)
    draw.rectangle((0,0,159,15), fill='#' + HUD[3])
    draw.line((0,16,159,16), fill=wood[3])
    draw.line((0,17,159,17), fill=wood[0])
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
        with Image.open(SURROUNDS / (hole.slug + '.png')) as surrounding:
            master = paint(i, surrounding)
        master.save(MASTERS/(hole.slug+'.png'),optimize=True)
        strings=[HUD]+[s.split() for s in COLORS[i]]
        native,attributes=encode(master, strings, full_scene_palette=True)
        paint_hole_id(native,i+5)
        count=check_tile_budget(native)
        native.save(BACKGROUND/(hole.slug+'.png'),optimize=True)
        ids=[]
        for k,material in enumerate(['rail','green','pin','landscape','detail','landmark','atmosphere'],1):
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
