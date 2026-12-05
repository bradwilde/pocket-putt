"""Fit the park paintings to the championship routing and pack the native backgrounds."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from build_back_four import COLORS, paint_timber
from build_course_art import COURSES, DMG, HUD, check_tile_budget, encode, write_json
from build_hud import paint_hole_id
from championship import HOLES
from front_greens import paint_apron, paint_pin_green

ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / 'project/scenes'
BACKGROUNDS = ROOT / 'assets/backgrounds'
MASTERS = ROOT / 'design/course-art'

# Each building is lifted from its original illustration at native scale.
# The polygon crops avoid transplanting an old rail with a landmark.
LANDMARKS = {
    'switchback': [('right',.66,[(159,29),(145,30),(130,33),(118,36),(97,39),(81,41),(77,45),(77,61),(83,64),(87,58),(94,54),(102,53),(107,56),(111,64),(111,70),(116,71),(117,53),(121,48),(129,46),(137,48),(143,52),(145,59),(145,68),(151,73),(159,73)])],
    'orchard': [('right',.58,[(128,72),(140,69),(151,73),(156,79),(152,90),(155,101),(155,108),(143,113),(132,109),(130,103),(135,96),(128,96)])],
    'station': [('left',.52,[(0,72),(13,64),(19,63),(20,57),(24,57),(27,63),(30,67),(32,72),(30,77),(30,93),(33,94),(32,101),(17,103),(0,101)])],
    'bandstand': [('left',.40,[(5,71),(10,67),(20,61),(23,55),(27,53),(30,56),(31,60),(43,68),(45,72),(42,76),(37,79),(37,92),(41,98),(38,103),(29,106),(23,111),(13,109),(7,105),(5,99),(9,94),(9,78)])],
    'tidepool': [('left',.39,[(19,80),(20,70),(24,62),(24,46),(23,43),(26,36),(27,31),(30,27),(31,22),(32,28),(35,31),(40,34),(41,38),(39,42),(39,46),(37,49),(42,67),(44,76),(48,82),(42,86),(23,85)])],
    'pinball': [('left',.36,[(3,50),(5,34),(12,28),(17,25),(18,22),(21,27),(35,32),(34,36),(31,39),(31,52),(34,56),(28,59),(3,58)])],
    'lockgate': [('left',.65,[(1,102),(5,97),(7,90),(11,89),(13,94),(27,92),(32,98),(35,102),(33,104),(34,119),(25,126),(10,125),(3,121)]),
                ('right',.34,[(126,37),(132,37),(134,39),(145,42),(150,41),(151,44),(149,58),(145,70),(146,75),(141,78),(126,76),(120,70),(121,64),(125,61)])],
    'eclipse': [('right',.66,[(99,119),(102,115),(102,108),(107,101),(114,96),(122,94),(126,90),(129,91),(129,95),(140,99),(146,104),(148,110),(149,116),(146,119),(146,131),(140,135),(111,135),(105,132),(105,122)])],
}

# Broad mowing stripes stay consistent as the camera moves from tee to pin.
STRIPES = [(1,2),(2,-1),(0,1),(1,2),(2,-1),(1,2),(1,-1),(1,3),(2,1)]


def texture(size, palette, material):
    """Sixteen-pixel repeat of ground, ballast, water or gravel drawn at LCD scale."""
    im = Image.new('RGB',(16,16),palette[2] if material in ('meadow','water') else palette[1])
    d = ImageDraw.Draw(im)
    if material=='meadow':
        for x,y in ((2,3),(11,12)):
            d.line((x,y+1,x+2,y+2,x+3,y),fill=palette[1])
            d.point((x+1,y+2),fill=palette[2])
        d.point((7,8),fill=palette[3])
    elif material=='water':
        d.line((0,3,3,3,4,2,6,2),fill=palette[1])
        d.line((11,12,15,12),fill=palette[3])
        d.point((7,9),fill=palette[1])
    else:
        for x,y in ((2,4),(11,12),(8,2)):
            d.point((x,y),fill=palette[2])
            d.line((x-1,y-1,x,y-1),fill=palette[0])
    data=np.asarray(im)
    return Image.fromarray(np.tile(data,(size[1]//16+1,11,1))[:size[1],:size[0]])


def tree_stamp(leaf, trunk, orchard):
    img=Image.new('RGBA',(32,32))
    d=ImageDraw.Draw(img)
    d.ellipse((5,23,29,29),fill=leaf[3])
    d.polygon([(14,17),(19,16),(20,26),(23,27),(22,29),(12,29),(15,26)],fill=trunk[3])
    d.line((16,23,17,26,15,27),fill=trunk[1])
    canopy=[(2,17),(2,13),(5,10),(5,7),(9,7),(10,4),(14,4),(16,2),
            (20,3),(21,5),(25,6),(26,9),(29,11),(29,15),(31,17),(29,20),
            (25,21),(23,24),(18,23),(15,25),(12,22),(7,23),(6,20),(3,20)]
    d.polygon(canopy,fill=leaf[3])
    d.polygon([(x-1,y-2) for x,y in canopy],fill=leaf[2])
    for x,y,sz in [(5,10,4),(9,5,5),(16,3,6),(21,8,4),(11,12,5),(3,15,4),(17,15,4)]:
        d.polygon([(x,y+2),(x+2,y),(x+sz,y),(x+sz+1,y+2),(x+4,y+3),(x+1,y+3)],fill=leaf[1])
        d.line((x+1,y+1,x+3,y),fill=leaf[0])
    if orchard:
        for x,y in ((8,14),(18,7),(21,16),(12,19)):
            d.rectangle((x,y,x+2,y+2),fill=trunk[1])
            d.point((x,y),fill=trunk[0])
    return img


def bed_stamp(leaf, flowers):
    im=Image.new('RGBA',(16,16))
    d=ImageDraw.Draw(im)
    d.ellipse((0,8,15,14),fill=leaf[3])
    for x,y in ((2,8),(9,5),(7,11),(13,9),(6,6)):
        d.line((x,y+2,x+1,y+3,x+3,y),fill=leaf[1])
        d.line((x,y+1,x,y-1),fill=flowers[0])
        d.line((x-1,y,x+1,y),fill=flowers[0])
        d.point((x,y),fill=flowers[1])
    return im


def stone_stamp(bank,water):
    im=Image.new('RGBA',(24,16))
    d=ImageDraw.Draw(im)
    for x,y,r in ((5,8,4),(13,7,5),(20,11,3)):
        d.line((x-r-1,y+4,x+r+1,y+4),fill=water[1])
        d.polygon([(x-r,y),(x-2,y-3),(x+2,y-3),(x+r,y),(x+r,y+2),(x+1,y+4),(x-r,y+2)],fill=bank[3])
        d.polygon([(x-r,y),(x-2,y-3),(x+2,y-3),(x+r,y),(x+1,y+2),(x-3,y+2)],fill=bank[2])
        d.line((x-r,y,x-2,y-3,x+1,y-3),fill=bank[0])
    return im


def stamp(image,patch,x,y,flip=False):
    if flip:
        patch=patch.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    image.paste(patch,(x,y),patch.getchannel('A'))


def garden_sprig(hole):
    # Sample the hand-painted flower borders and wooded banks of the park.
    # Cut each cluster on its own silhouette so it can nestle beside a path.
    if hole.slug=='eclipse':
        source='eclipse'
        shape=[(0,75),(8,70),(17,71),(21,77),(25,76),(28,83),(25,88),
               (19,91),(11,89),(5,94),(0,92)]
    elif hole.slug in ('orchard','pinball','bandstand'):
        source='pinball'
        shape=[(0,84),(3,80),(10,80),(14,74),(20,74),(24,77),(24,82),
               (28,85),(27,91),(20,91),(16,94),(9,93),(7,98),(0,98)]
    else:
        source='tidepool'
        shape=[(117,88),(121,84),(123,78),(130,75),(136,76),(139,81),(142,81),
               (144,86),(139,90),(133,92),(127,94),(120,93)]
    im=Image.open(MASTERS/'surrounds'/(source+'.png')).convert('RGBA')
    mask=Image.new('L',im.size)
    ImageDraw.Draw(mask).polygon(shape,fill=255)
    im.putalpha(mask)
    return im.crop(mask.getbbox())


def foothold(ground, box, wet, side, colors):
    """Tie the building to the near bank with a terraced rock ledge or forecourt."""
    x,y,w,h=box
    stone,leaf=colors[5],colors[4]
    edge=0 if side=='left' else 159
    floor=y+h
    left=max(0,x-5)
    right=min(159,x+w+4)
    pts=[(left+3,floor-13),(right-8,floor-11),(right-2,floor-8),
         (right,floor-3),(right-2,floor+1),(right-7,floor+5),
         (left+6,floor+7),(left,floor+3),(left-2,floor-3)]
    d=ImageDraw.Draw(ground)
    d.polygon([(px,py+3) for px,py in pts],fill=stone[3])
    d.polygon(pts,fill=stone[1],outline=stone[2])
    d.line([(left+2,floor+3),(left+9,floor+5),(right-10,floor+3)],fill=stone[0])
    if wet:
        d.line([(right-6,floor+7),(right+1,floor+6),(right+3,floor+4)],fill=colors[-1][1])
        for off in (3,10,19):
            d.line((left+off,floor+3,left+off+3,floor+1),fill=stone[2])
    else:
        for col in range(left+4,right-2,8):
            d.line((col,floor+2,col+1,floor+4),fill=stone[2])
    d.line((edge,floor-4,x+w//2,floor-4),fill=leaf[2],width=4)


def landscape(index,hole,colors):
    """Compose a native-scale park. Ground types, trees, shore and masonry
    reuse tile-aligned motifs; the original landmark gets a full-size opening."""
    width,height=160,hole.height
    leaf,stone,accent=colors[4:7]
    water=colors[7] if len(colors)==8 and index!=3 else colors[6]
    wood=colors[1]
    ground=texture((width,height),leaf,'meadow')
    # Gently winding park walks, or a watercourse with outlined shallow banks.
    wet=index in (1,5,7,8)
    walk=texture((width,height),water if wet else stone,'water' if wet else 'gravel')
    pathmask=Image.new('L',ground.size)
    pd=ImageDraw.Draw(pathmask)
    for side in ((0,1) if wet or index==4 else (index%2,)):
        centres=([12,27,19,5,20,28,10,16], [135,143,128,150,141,128,136,148])[side]
        if wet:
            centres=([0,7,29,40,31,9,18,29],[130,108,126,151,122,123,137,130])[side]
        knots=[(int(xx),int(yy)) for xx,yy in zip(centres,np.linspace(-25,height+25,len(centres)))]
        pd.line(knots,fill=255,width=(47 if wet else 12),joint='curve')
    bank=pathmask.filter(ImageFilter.MaxFilter(7 if wet else 5))
    ground.paste(stone[2],(0,0,width,height),bank)
    ground.paste(stone[0],(0,0,width,height),pathmask.filter(ImageFilter.MaxFilter(3)))
    ground.paste(walk,(0,0),pathmask)
    # Each grove has a planted rhythm and a clear trunk shadow. Tile alignment
    # lets a complete tree, flower patch or rock be used many times for free.
    tree=tree_stamp(leaf,accent,index==2)
    bed=bed_stamp(leaf,accent)
    stonegroup=stone_stamp(stone,water)
    plants=garden_sprig(hole)
    for row,y in enumerate(range(16,height+8,24)):
        for col,x in enumerate(range(-16,160,24)):
            motif=(row*11+col*7+index*3)%13
            if wet and pathmask.getpixel((min(159,max(x+9,0)),min(height-1,y+6))):
                if motif%3==0:
                    stamp(ground,stonegroup,x,y,flip=bool(motif%2))
            elif motif in (0,3,9,11) or index==2 and motif in (5,7):
                stamp(ground,tree,x,y-8,flip=bool(col%2))
            elif motif in (1,6,8):
                stamp(ground,bed,x+8,y,flip=bool(col%2))
            if motif in (2,4,10) and not pathmask.getpixel((min(159,max(x+8,0)),min(height-1,y+5))):
                stamp(ground,plants,x,y-8,flip=bool(row%2))

    if index==3:
        d=ImageDraw.Draw(ground)
        car=next(o for o in hole.obstacles if o[0]=='carriage')
        y=car[-1]
        for x in range(0,width,8):
            d.rectangle((x+1,y-3,x+3,y+4),fill=wood[3])
            d.line((x+1,y-3,x+1,y+3),fill=wood[1])
        for yy in (y-2,y+2):
            d.line((0,yy,159,yy),fill=stone[3]);d.line((0,yy-1,159,yy-1),fill=stone[0])
    if index==4:
        d=ImageDraw.Draw(ground)
        for x in range(-2,168,8):
            y=32+int(8*np.sin((x+8)/44))
            d.line((x,y,x+8,32+int(8*np.sin((x+16)/44))),fill=accent[3])
            d.line((x+3,y,x+3,y+3),fill=accent[3])
            d.rectangle((x+2,y+3,x+4,y+4),fill=accent[0])
    if index==8:
        d=ImageDraw.Draw(ground)
        for x,y in [(15,36),(137,24),(104,68),(23,102),(125,174),(43,207),(147,216)]:
            d.line((x-2,y,x+2,y),fill=accent[0])
            d.line((x,y-2,x,y+2),fill=accent[0])
            d.point((x+1,y+1),fill=accent[2])

    edges=Image.new('L',ground.size)
    ImageDraw.Draw(edges).polygon(hole.left+hole.right[::-1],fill=255)
    exclusion=np.asarray(edges.filter(ImageFilter.MaxFilter(11)))!=0
    protect=Image.new('L',ground.size)
    source_dir=MASTERS/'surrounds' if index>=5 else MASTERS
    source=Image.open(source_dir/(hole.slug+'.png')).convert('RGB')
    for side,where,polygon in LANDMARKS[hole.slug]:
        mask=Image.new('L',source.size)
        ImageDraw.Draw(mask).polygon(polygon,fill=255)
        box=mask.getbbox()
        cropped=source.crop(box)
        alpha=mask.crop(box)
        # Keep the true silhouette and original aspect. Select a clear pocket,
        # favour the requested end of the hole and the landmark's natural side.
        best=None
        for scale in (1.,.92,.84):
            size=tuple(round(n*scale) for n in cropped.size)
            shape=alpha.resize(size,Image.Resampling.NEAREST)
            opaque=np.asarray(shape)>0
            for right in (side=='right',side!='right'):
                x=width-size[0]-2 if right else 2
                for y in range(20,height-size[1]-4,2):
                    overlap=np.count_nonzero(exclusion[y:y+size[1],x:x+size[0]] & opaque)
                    score=900*(1-scale)+overlap*1.2+abs(y+size[1]/2-where*height)*.45+10*(right!=(side=='right'))
                    if best is None or score<best[0]:
                        best=score,x,y,size,shape
            if best[0] < 28:
                break
        _,x,y,size,shape=best
        # A surrounding border of masonry, paving or gardens seats the
        # structure and makes it read at handheld resolution.
        foothold(ground,(x,y,*size),wet,'right' if x>40 else 'left',colors)
        shadow=shape.filter(ImageFilter.MaxFilter(3))
        ground.paste(stone[3],(x+1,y+2,x+size[0]+1,y+size[1]+2),shadow)
        ground.paste(cropped.resize(size,Image.Resampling.NEAREST),(x,y),shape)
        protect.paste(shape,(x,y),shape)
        exclusion[y:y+size[1],x:x+size[0]] |= np.array(shape)>0
    return ground,protect


def paint_diamond(d, x, y, r, wood, accent):
    def shape(size, yoff=0):
        return [(x,y-size+yoff),(x+size,y+yoff),(x,y+size+yoff),(x-size,y+yoff)]
    d.polygon(shape(r, 2), fill=wood[3])
    d.polygon(shape(r), fill=wood[1], outline=wood[3])
    d.line(shape(r)[3:]+shape(r)[:2], fill=accent[0])
    d.polygon(shape(r-3), fill=accent[2], outline=accent[3])
    d.line(shape(r-4)[3:]+shape(r-4)[:2], fill=accent[1])
    d.ellipse((x-3,y-3,x+3,y+3), fill=accent[1], outline=accent[3])
    d.line((x-1,y-2,x+1,y-2), fill=accent[0])


def paint_gate(d, box, wood, iron):
    xl, yt, xr, yb = box
    d.rectangle((xl+1,yt+2,xr+1,yb+2), fill=wood[3])
    d.rectangle(box, fill=wood[1], outline=wood[3])
    d.line((xl+1,yt+1,xr-1,yt+1), fill=wood[0])
    for brace in range(xl+3, xr-4, 9):
        d.line((brace,yt+2,brace+4,yb-1), fill=wood[3])
        d.point((brace+1,yt+2), fill=wood[0])
    for tip in (xl+1, xr-1):
        d.line((tip,yt+1,tip,yb-1), fill=iron[0])
    cx = (xl+xr)//2
    cy = (yt+yb)//2
    d.ellipse((cx-3,cy-3,cx+3,cy+3),fill=iron[2],outline=iron[3])
    d.line((cx-2,cy,cx+2,cy),fill=iron[0])
    d.line((cx,cy-2,cx,cy+2),fill=iron[1])


def paint_train(d, box, colors, engine):
    l,t,r,b = box
    cream,vermilion,_,ink = colors
    d.rectangle((l,t+1,r,b-3), fill=ink)
    d.rectangle((l+1,t+2,r-1,b-5), fill=vermilion)
    d.line((l+2,t+1,r-2,t+1), fill=cream)
    for axle in range(l+5,r-2,9):
        d.ellipse((axle-2,b-4,axle+2,b), fill=ink)
        d.point((axle,b-2), fill=cream)
    d.line((l+2,b-5,r-1,b-5), fill=cream)
    if engine:
        d.rectangle((l+2,t-4,l+12,b-5), fill=vermilion, outline=ink)
        d.line((l+1,t-4,l+13,t-4), fill=cream)
        d.rectangle((l+4,t-2,l+9,t+2), fill=ink)
        d.rectangle((r-8,t-4,r-5,t+2), fill=ink)
        d.line((r-9,t-4,r-4,t-4), fill=cream)
        d.rectangle((r-3,t+3,r-1,t+5), fill=cream)
    else:
        for wx in range(l+3,r-5,7):
            d.rectangle((wx,t+3,wx+4,t+6), fill=ink)
            d.point((wx,t+3), fill=cream)


def paint_obstacles(image, hole, colors, turf_mask):
    items = Image.new('RGBA', image.size)
    d = ImageDraw.Draw(items)
    wood, _, _, leaf, stone, accent = colors[1:7]
    for obstacle in hole.obstacles:
        kind, *values = obstacle
        if kind == 'diamond':
            paint_diamond(d, *values, wood, accent)
        elif kind == 'planter':
            x, y, r = values
            # The original orchard tree and its octagonal planter share the
            # same silhouette as the collision shape. Preserve its fruit and grain.
            patch = Image.open(MASTERS/'orchard.png').convert('RGBA').crop((52,67,83,98))
            tree_mask = Image.new('L', (31,31))
            ImageDraw.Draw(tree_mask).polygon([(8,0),(22,0),(30,8),(30,22),(22,30),(8,30),(0,22),(0,8)],fill=255)
            patch.putalpha(tree_mask)
            patch = patch.resize((2*r+1,2*r+1), Image.Resampling.NEAREST)
            items.alpha_composite(patch, (x-r,y-r))
        elif kind == 'gate':
            paint_gate(d, values, wood, stone)
        elif kind == 'carriage':
            paint_train(d, values, colors[7], values[0] < 100)
        elif kind in ('inlet','outlet'):
            x,y,_ = values
            edge = accent[2] if kind=='inlet' else accent[0]
            s = 1 if kind=='inlet' else -1
            d.ellipse((x-6,y-4,x+6,y+6), fill=accent[3])
            d.ellipse((x-6,y-5,x+6,y+4), fill=accent[3], outline=edge)
            d.arc((x-4,y-3,x+4,y+3),182,339,fill=edge)
            d.line([(x-2,y-s),(x,y+s),(x+2,y-s)],fill=edge)
        else:
            raise ValueError(f'Unknown {hole.name} obstacle {kind}')
    mask = ImageChops.darker(items.getchannel('A'), turf_mask)
    image.paste(items.convert('RGB'), (0,0), mask)
    return mask


def paint(index, hole, ramps):
    colors = [['#'+c for c in palette] for palette in ramps]
    if index == 0:
        # Preserve the hand-painted introduction at its original native scale.
        image = Image.open(MASTERS/'sideboard.png').convert('RGB')
        paint_pin_green(image, 0, ramps)
        return image, Image.new('L', image.size)
    image,landmarks = landscape(index, hole, colors)
    return paint_surface(image, landmarks, hole, ramps, STRIPES[index], paint_obstacles)


def paint_surface(image, landmarks, hole, ramps, stripe_direction, obstacle_painter):
    """Paint the same timber, tee and pin on both sides of the course."""
    colors = [['#'+c for c in palette] for palette in ramps]
    wood,turf = colors[1:3]
    outline = hole.left + hole.right[::-1]
    mask = Image.new('L', image.size)
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    paint_timber(image, outline, mask, wood)
    y,x = np.indices((image.height, image.width))
    run,rise = stripe_direction
    stripe = Image.fromarray((((x*run+y*rise)//32) % 2 * 255).astype(np.uint8))
    grass = Image.new('RGB',image.size,turf[2])
    grass.paste(turf[3], (0,0,*image.size), stripe)
    image.paste(grass, (0,0), mask)
    d = ImageDraw.Draw(image)
    d.line(outline+[outline[0]], fill=wood[3])
    tx,ty = hole.tee
    d.rounded_rectangle((tx-9,ty-4,tx+9,ty+4),radius=2,fill=turf[3])
    d.line((tx-6,ty+3,tx+6,ty+3),fill=turf[1])
    for bx in (tx-10,tx+9):
        d.rectangle((bx,ty-3,bx+1,ty+3),fill=wood[1])
        d.point((bx,ty-3),fill=wood[0])
    paint_apron(image,hole.apron,outline,[],hole.cup,10,8,ramps)
    obstacle_painter(image,hole,colors,mask)
    d.rectangle((0,0,159,15),fill=colors[0][3])
    d.line((0,16,159,16),fill=wood[3])
    d.line((0,17,159,17),fill=wood[0])
    # Reserve the exact artwork on the playing surface and its visible cushions.
    protected = mask.filter(ImageFilter.MaxFilter(9))
    protected = ImageChops.lighter(protected, landmarks)
    ImageDraw.Draw(protected).rectangle((0,0,159,17),fill=255)
    return image,protected


def fit_tiles(native, protected):
    """Reuse appropriate landscape patterns while retaining each tile's own palette.

    Keep every fairway, rail, obstacle and HUD tile verbatim. For the remaining
    scenery, choose actual painted 8x8 patterns, including horizontal and
    vertical mirrors supported by the CGB. Add the least well represented tile
    until the bank reservation fills.
    """
    rgb = np.array(native)
    levels = np.zeros((native.height, native.width), np.uint8)
    for i, color in enumerate(DMG):
        levels[(rgb==color).all(axis=2)] = i
    tiles = levels.reshape(native.height//8,8,20,8).transpose(0,2,1,3).reshape(-1,8,8)
    mask = np.array(protected).reshape(native.height//8,8,20,8).max(axis=(1,3)).ravel()
    def canonical(tile):
        return min(tile[::v,::h].tobytes() for v in (1,-1) for h in (1,-1))
    groups = {}
    for i,tile in enumerate(tiles):
        groups.setdefault(canonical(tile),[]).append(i)
    if len(groups) <= 336:
        return native
    patterns = list(groups)
    source = np.stack([np.frombuffer(p,np.uint8).reshape(8,8) for p in patterns]).astype(np.int16)
    variants = np.stack([source[:,::v,::h].copy() for v in (1,-1) for h in (1,-1)],axis=1)
    distances = np.full(len(patterns),100000,np.int32)
    nearest = np.zeros(len(patterns),np.int32)
    orientations = np.zeros(len(patterns),np.int32)
    chosen = {i for i,p in enumerate(patterns) if np.any(mask[groups[p]])}
    if len(chosen)>336:
        raise ValueError(f'{len(chosen)} unique playable patterns exceed cartridge limit')
    def consider(i):
        delta = source[:,None,:,:] - variants[i][None,:,:,:]
        costs = (delta*delta).sum(axis=(2,3))
        flips = np.argmin(costs,axis=1)
        current = costs[np.arange(len(source)),flips]
        better = current < distances
        np.copyto(distances,current.astype(np.int32),where=better)
        np.copyto(nearest,i,where=better)
        np.copyto(orientations,flips.astype(np.int32),where=better)
    for i in sorted(chosen):
        consider(i)
    occurrences = np.sqrt([len(groups[p]) for p in patterns])
    while len(chosen)<336:
        i = int((distances*occurrences).argmax())
        chosen.add(i)
        consider(i)
    out = tiles.copy()
    for i,p in enumerate(patterns):
        if distances[i] == 0:
            continue
        replacement = variants[nearest[i],orientations[i]]
        for tile_id in groups[p]:
            for v,h in ((1,1),(1,-1),(-1,1),(-1,-1)):
                if tiles[tile_id,::v,::h].tobytes() == p:
                    out[tile_id] = replacement[::v,::h]
                    break
    indices = out.reshape(-1,20,8,8).transpose(0,2,1,3).reshape(levels.shape)
    return Image.fromarray(DMG[indices])


def scene_name(h):
    return 'start' if h.slug=='sideboard' else h.slug


def update_resources(h, attrs):
    bg=BACKGROUNDS/(h.slug+'.png.gbsres')
    resource=json.loads(bg.read_text())
    resource.update(width=20,height=h.height//8,imageWidth=160,imageHeight=h.height,tileColors=attrs)
    write_json(bg,resource)
    path=SCENES/scene_name(h)/'scene.gbsres'
    scene=json.loads(path.read_text())
    scene.update(width=20,height=h.height//8,collisions=f'00{20*h.height//8:x}+')
    write_json(path,scene)


def connect_round():
    for i,h in enumerate(HOLES):
        path=SCENES/scene_name(h)/'triggers/cup.gbsres'
        trigger=json.loads(path.read_text())
        trigger.update(x=h.cup[0]//8,y=h.cup[1]//8)
        args=trigger['script'][0]['args']
        # The back-nine art builder owns the turn from Eclipse to Viaduct.
        if i + 1 < len(HOLES):
            tx,ty=HOLES[i+1].tee
            args['x']['value'],args['y']['value']=tx//8,ty//8
        write_json(path,trigger)
    path=SCENES/'title/triggers/start-round.gbsres'
    trigger=json.loads(path.read_text())
    x,y=HOLES[0].tee
    trigger['script'][0]['args']['x']['value']=x//8
    trigger['script'][0]['args']['y']['value']=y//8
    write_json(path,trigger)


def build():
    for i,h in enumerate(HOLES):
        materials=COURSES[i][4] if i < 5 else COLORS[i-5]
        ramps=[HUD]+[row.split() for row in materials]
        master,protected=paint(i,h,ramps)
        native,attrs=encode(master,ramps,full_scene_palette=True,pin_location=h.cup if i else None)
        paint_hole_id(native,i)
        native=fit_tiles(native,protected)
        count=check_tile_budget(native)
        native.save(BACKGROUNDS/(h.slug+'.png'),optimize=True)
        update_resources(h,attrs)
        print(f'{h.name}: {native.width}x{native.height}, {count} unique tiles')
    connect_round()


if __name__=='__main__':
    build()
