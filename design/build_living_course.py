"""Bake small native animation loops into the existing hand-painted scenery.

Only change tiles whose uses are known. This keeps the original map, the HUD,
the collision geometry and every hardware sprite available to the game.
"""
from collections import defaultdict
from pathlib import Path
import json
import re
from math import cos, pi, sin

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "plugins/putting/engine/src/states"
BG = ROOT / "assets/backgrounds"
PALETTES = {p["id"]: p["colors"] for p in (
    json.loads(f.read_text()) for f in (ROOT / "project/palettes").glob("*.gbsres")
)}
PHASES = 8
BAY = json.loads((ROOT / "design/pelican_landmarks.json").read_text())


def holes():
    for part in ("championship", "back_nine", "magnolia_front", "magnolia_back", "pelican_front", "pelican_back"):
        for line in (DEST / (part + "_info.inc")).read_text().splitlines():
            data = re.search(r"{(.*), (\w+)_rows}", line)
            if data:
                _, _, x, y, *_ = map(int, data[1].split(", "))
                yield data[2], x, y


def read_hole(slug):
    scene = "start" if slug == "sideboard" else slug
    meta = json.loads((ROOT / "project/scenes" / scene / "scene.gbsres").read_text())
    colors = [PALETTES[i] for i in meta["paletteIds"]]
    source = BG / (slug + ".png")
    img = Image.open(source).convert("RGB")
    shades = sorted((rgb for _, rgb in img.getcolors()), reverse=True)
    art = Image.new("L", img.size)
    art.putdata([shades.index(v) for v in img.get_flattened_data()])
    attrs = []
    for value, count in re.findall(r"([0-9a-f]{2})(!|[0-9a-f]+\+)",
                                   json.loads(source.with_suffix(".png.gbsres").read_text())["tileColors"]):
        attrs.extend([int(value, 16)] * (1 if count == "!" else int(count[:-1], 16)))
    assert len(attrs) == img.height * 20 // 8
    return art, attrs, colors


def render(art, attrs, colors):
    rgb = [[tuple(bytes.fromhex(c)) for c in ramp] for ramp in colors]
    image = Image.new("RGB", art.size)
    image.putdata([rgb[attrs[i//1280*20 + i%160//8]][v] for i,v in enumerate(art.get_flattened_data())])
    return image


def cell(art, idx):
    x, y = idx%20*8, idx//20*8
    return art.crop((x,y,x+8,y+8)).tobytes()


def breeze(frame, a, attrs, cx, cy, first, p):
    # Fixed pole, traveling fold, small lift at the free edge. Recover ink 2
    # (the green) behind the cloth, but never paint over a rail or the collar.
    tip, top = (9, cy - 11) if first else (8, cy - 10)
    for dx in range(1, tip+1):
        x = cx + dx
        offset = round((.30 + dx / 10) * sin(2*pi*p/PHASES - dx*.51))
        strip = []
        for y in range(top, top+5):
            if attrs[y//8*20+x//8] == 3 and a.getpixel((x,y)) <= 1:
                strip.append((y, a.getpixel((x,y))))
                frame.putpixel((x,y), 2)
        for y, shade in strip:
            yy = y + offset
            if attrs[yy//8*20+x//8] != 3 or a.getpixel((x,yy)) == 3:
                yy = y
            frame.putpixel((x,yy), shade)
    # Light catches the folded fabric under the cream piping.
    tx = cx + (2,3,4,5,5,4,3,2)[p]
    for ty in range(top+1, top+4):
        if frame.getpixel((tx,ty)) == 1 and frame.getpixel((tx,ty+1)) == 1:
            frame.putpixel((tx,ty), 0)
            break


def ripple(frame, a, attrs, patterns, slug, p):
    ink = 6 if slug in ("sideboard", "switchback") else 7
    if slug not in ("sideboard", "switchback", "tidepool", "lockgate", "eclipse",
                    "viaduct", "cascade", "sawmill", "lantern") and not slug.startswith(("magnolia", "pelican")):
        return
    if slug == "sideboard":
        d = ImageDraw.Draw(frame)
        for x,y,w in ((6,84,3),(10,86,4),(3,90,4),(40,83,6)):
            d.line((x,y,x+w-1,y), fill=2)
            u = (p+y//2)%8
            l = x + (-1,0,1,1,1,0,-1,-1)[u]
            d.line((l,y,l+w-2+(u%3==0),y),fill=1)
            if u==3: d.point((l,y), fill=0)
        return
    for dat, addresses in patterns.items():
        if not all(attrs[k] == ink for k in addresses) or dat.count(2)<53:
            continue
        # The original 16x16 texture contains a crest and a trough. Animate
        # their highlights in opposite phases without sliding the shoreline.
        if dat[20:28] == bytes([1]*7+[2]):
            wave = 1
        elif dat[35:40] == bytes([3]*5):
            wave = 3
        else:
            continue
        for k in addresses:
            x,y = k%20*8,k//20*8
            d = ImageDraw.Draw(frame)
            if wave==1:
                d.line((x,y+3,x+3,y+3),fill=2)
                d.line((x+4,y+2,x+6,y+2),fill=2)
                left = (0,1,2,3,2,1,0,0)[p]
                split = (3,4,5,5,4,3,2,2)[p]
                right = (6,6,7,7,6,5,4,5)[p]
                d.line((x+left,y+3,x+split,y+3),fill=1)
                d.line((x+split+1,y+2,x+right,y+2),fill=1)
                if p==2: d.point((x+5,y+3),fill=0)
            else:
                d.line((x+3,y+4,x+7,y+4),fill=2)
                l=(3,3,4,5,4,3,2,2)[p]
                d.line((x+l,y+4,x+(7,6,6,7,7,7,6,6)[p],y+4),fill=3)


def windmill(frame,p):
    # Restore the wall and roof hidden behind the four painted blades, then
    # rasterize the tapered slatted sails against the original tile palettes.
    d = ImageDraw.Draw(frame)
    d.polygon([(8,31),(11,21),(24,22),(32,24),(36,20),(39,21),(43,25),(40,31),
               (31,36),(31,41),(39,44),(42,47),(42,51),(38,55),(30,52),(21,58),
               (12,56),(6,51)], fill=1)
    # Restore the meadow beyond the lower sail. Palette 1 carries grass on
    # shade 2, while the adjacent canopy tiles carry it on shade 1.
    d.rectangle((32,40,39,55),fill=2)
    d.rectangle((40,48,42,53),fill=2)
    d.polygon([(8,24),(14,24),(8,31)],fill=2)
    d.rectangle((8,21,18,23),fill=1)
    d.line((11,24,13,24),fill=3)
    d.line((9,25,9,27),fill=3)
    d.polygon([(18,24),(31,22),(35,20),(39,20),(41,23),(43,26),(40,30),(33,32),
               (30,35),(29,40),(24,40)],fill=2)
    d.polygon([(8,40),(21,35),(29,40),(33,55),(31,57),(8,57),(5,56)],fill=3)
    d.polygon([(9,40),(21,38),(28,41),(32,56),(7,56)],fill=0)
    d.polygon([(9,40),(20,39),(11,55),(7,54)],fill=1)
    d.rectangle((7,53,12,57),fill=0)
    d.line((8,57,31,57),fill=0)
    d.polygon([(5,55),(7,54),(9,56),(10,57),(9,59),(5,60)],fill=2)
    d.line((11,56,13,56),fill=0)
    d.line((9,57,11,57),fill=0)
    d.line((8,58,8,59),fill=1)
    d.line((6,57,7,58),fill=3)
    d.line((6,55,9,54,10,55),fill=1)
    d.line((8,56,9,56),fill=1)
    d.line((31,53,33,55,33,57),fill=3)
    d.line((28,24,30,24,32,26),fill=2)
    d.line((20,22,22,22),fill=3)
    d.line((14,24,16,24),fill=2)
    d.line((8,28,10,26),fill=3)
    d.line((13,34,14,33),fill=1)
    d.point((15,37),fill=1)
    d.line((9,39,13,39),fill=3)
    d.point((8,38),fill=1)
    d.line((35,40,37,40),fill=3)
    d.line((37,41,39,41),fill=3)
    d.polygon([(5,39),(7,34),(13,28),(18,23),(22,23),(29,30),(32,35),(33,40),
               (31,42),(21,39),(13,43),(6,41)],fill=3)
    d.polygon([(6,39),(9,33),(18,24),(22,24),(29,32),(32,39),(23,37),
               (16,40),(10,41)],fill=2)
    d.line((10,34,19,25,22,25),fill=1)
    d.line((12,34,19,28),fill=1)
    d.rectangle((26,49,27,53),fill=3)
    d.line((25,49,25,53),fill=1)
    for blade in range(4):
        ang = pi * (blade/2 + .25 + p/(PHASES*2))
        def point(r,s):
            return round(24+r*cos(ang)-s*sin(ang)), round(39+r*sin(ang)+s*cos(ang))
        d.polygon([point(1,-1),point(17,-3),point(18,3),point(4,2)],fill=3)
        d.polygon([point(3,0),point(16,-2),point(17,2),point(6,1)],fill=0)
        d.line([point(3,0),point(17,0)], fill=1)
        for r in (7,11,15): d.line((point(r,-1),point(r,1)),fill=1)
    d.ellipse((22,37,26,41),fill=3)
    d.rectangle((23,38,25,40),fill=1)
    d.point((23,38), fill=0)


def harbor(frame, slug, p):
    # All details travel with the landmark if a new routing shifts the shore.
    stamp = BAY[slug]["primary"]
    key,x,y = stamp["key"],stamp["x"],stamp["y"]
    d = ImageDraw.Draw(frame)
    if key == "crab":
        for dx in (17,25):
            # The crab looks both ways before blinking.
            d.ellipse((x+dx-2,y+5,x+dx+2,y+11),0)
            if p == 6:
                d.line((x+dx-2,y+8,x+dx+2,y+8),3)
            else:
                u=x+dx+(-1,-1,-1,0,1,1,0,0)[p]
                d.ellipse((u-1,y+6,u+1,y+10),3)
                d.point((u,y+7),0)
    elif key == "surf":
        # Foam pulls away from the lip, then collapses into the barrel.
        for dx,dy in ((23,5),(30,3),(39,4),(43,8)):
            phase=(p+dx)%8
            d.point((x+dx+phase//2,y+dy-3+phase*phase//8),0)
        for j in range(3):
            u=(p+j*3)%8
            d.line((x+35+u,y+9+u+j,x+37+u,y+10+u+j),1)
    elif key in ("fort","pier","club","wreck"):
        # Red pennants attached to the flagpole, above the roof line.
        left,top,width,height={"fort":(36,0,9,6),"pier":(41,0,10,5),
                              "club":(19,0,7,3),"wreck":(37,2,12,6)}[key]
        for dx in range(1,width):
            xx=x+left+dx
            ys=[yy for yy in range(y+top,y+top+height) if frame.getpixel((xx,yy))==1]
            lift=round(sin(p*pi/4-dx*.54)*dx/width)
            for yy in ys: d.point((xx,yy),2)
            for yy in ys: d.point((xx,max(y,yy+lift)),1)
    elif key in ("reef","arch","mangrove"):
        # Pearl bubbles rise clear of the reef in staggered pairs.
        for j in range(3):
            u=(p+3*j)%8
            xx=x+4+j*6+(u//2)%2
            yy=y+10-u
            if frame.getpixel((xx,yy))==2:
                d.point((xx,yy),0 if u<6 else 1)
                if u==4: d.point((xx+1,yy),1)


def landmark(frame,slug,p):
    d = ImageDraw.Draw(frame)
    if slug in BAY: harbor(frame,slug,p)
    if slug == "sideboard":
        windmill(frame,p)
    if slug == "sawmill":
        # The wheel is foreshortened on the timber mill's east wall.
        d.ellipse((137,201,151,222),fill=3,outline=1)
        d.ellipse((138,202,150,221),outline=2)
        for n in range(6):
            a=pi*(n/3+p/24)
            x,y=round(144+6*cos(a)),round(212+9*sin(a))
            d.line((144,212,x,y),fill=2)
            d.line((x-1,y,x+1,y),fill=1)
            d.point((x,y-1),fill=0)
        d.ellipse((143,210,145,213),fill=1)
        d.point((144,212),fill=3)
    if slug == "magnolia12":
        # Two arcs of spray in the creek beside the bridge.
        d.ellipse((120,77,133,79),outline=1)
        for side in (-1,1):
            for i in range(6):
                y=round(77 - i*(5-i)*.73)
                d.point((126+side*i,y),fill=1 if (i-p)%4 else 0)
            d.point((126+side*(p%4+2),72+p%3),fill=0)
        d.line((126,77,126,74),fill=0)
    if slug in ("lockgate","cascade"):
        curtains = ([(133,82,149,95)] if slug=="lockgate" else
                    [(134,28,141,38),(125,42,134,53)])
        for x0,y0,x1,y1 in curtains:
            for col in range(x0,x1,3):
                for y in range(y0+1,y1):
                    u=(y-y0+col*3-2*p)%8
                    x=col-(y-y0)//5
                    if frame.getpixel((x,y))<3:
                        if u in (0,1): d.point((x,y),fill=0)
                        if u in (3,4): d.point((x,y),fill=2)
                d.point((col-2,y1-(p+col)%3),fill=0)
    if slug in ("lantern","tidepool","foundry","station","quarry"):
        # Beacon, lantern glazing, foundry hearth, ticket window and the
        # little brass glint at the head of the quarry crane.
        points = {"lantern":(30,92),"tidepool":(15,63),"foundry":(24,52),
                  "station":(21,109),"quarry":(25,195)}
        x,y = points[slug]
        if slug=="foundry":
            for j,h in enumerate((1,3,4,3,2)):
                h += (p*3+j*5)%3 - 1
                d.line((x+j-2,y+1,x+j-2,y+1-h),fill=1)
                if h>1: d.line((x+j-2,y+1,x+j-2,y+2-h),fill=0)
        elif p in (1,2,3,4):
            x += p - 2
            r = (0,1,2,1,0)[p]
            d.line((x-r,y,x+r,y),fill=0)
            d.line((x,y-r,x,y+r),fill=0)
        elif p==6 and slug in ("tidepool","lantern"):
            d.line((x-1,y,x+1,y),fill=1)


def canonical(data):
    # GB Studio folds horizontal, vertical and double flips into one tile.
    mirror = b"".join(data[k:k+8][::-1] for k in range(0,64,8))
    return min(data, data[::-1], mirror, mirror[::-1])


def flutter_site(a,attrs,patterns,slug,x,y):
    # A pair of adjacent, unshared foliage tiles at the tee end. Favor dark
    # leaves with open space so the wings will still read on a small display.
    if slug in BAY:
        patch = BAY[slug]["gleam"]
        return patch["y"]//8*20 + patch["x"]//8
    candidates = []
    for k in range(2*20,len(attrs)-1):
        if k%20 >=19 or k//20<3 or k//20>=a.height//8-1: continue
        if abs(k%20*8-x)<24 and abs(k//20*8-y)<32: continue
        if slug == "sideboard" and k//20 < 9: continue
        inks = (5,7) if slug in ("foundry","quarry") else (4,)
        if attrs[k] not in inks or attrs[k+1]!=attrs[k]: continue
        tiles = cell(a,k), cell(a,k+1)
        if any(len(patterns[canonical(t)])!=1 for t in tiles): continue
        light = sum(t.count(1)+t.count(0)*3 for t in tiles)
        dist = abs(k//20*8-(a.height-60 if y<100 else 69))
        candidates.append((light + dist, k))
    return min(candidates)[1] if candidates else None


def flutter(frame,k,p,slug,night):
    if k is None: return
    x0,y0 = k%20*8,k//20*8
    d = ImageDraw.Draw(frame)
    if night:
        # Asynchronous points of light with a one-pixel bloom at peak.
        for i in range(3):
            q = (p+3*i)%8
            if q>=6: continue
            x=x0+2+i*5+(0,1,1,1,0,-1)[q]
            y=y0+2+(i%2)*3+(1,0,-1,0,1,1)[q]
            if q==2:
                d.line((x-1,y,x+1,y),1)
                d.line((x,y-1,x,y+1),1)
            d.point((x,y),0 if q in (1,2,3,4) else 1)
        return
    x = x0+(3,4,6,8,10,11,9,6)[p]
    y = y0+(4,3,2,3,4,5,5,4)[p]
    if slug in BAY and int(slug[-2:])%3 == 0:
        # A turtle paddles past, leaving a two-point wake.
        x=x0+4+p
        y=y0+4-int(p in (1,2,5,6))
        d.ellipse((x-2,y-1,x+1,y+1),3)
        d.line((x-1,y-1,x,y-1),1)
        for side in (-1,1):
            d.point((x+(0,1,0,-1)[p%4],y+side*2),3)
            d.point((x-4,y+side),1)
        d.point((x+2,y),3)
        return
    if slug in BAY and int(slug[-2:])%3 == 2:
        # Flying fish breaks the surface and splashes back in.
        x=x0+2+round(p*11/7)
        y=y0+(5,4,3,2,2,3,4,5)[p]
        d.line((x-2,y0+6,x+2,y0+6),1)
        if 0<p<7:
            d.line((x-1,y,x+1,y),0)
            d.line((x-1,y+1,x+1,y+1),3)
            d.point((x-2,y-1),0)
            d.point((x-2,y+1),0)
        else:
            d.line((x-2,y-2,x,y,x+2,y-2),0)
        return
    if slug in BAY or slug in ("tidepool","viaduct","cascade","magnolia04","magnolia13","magnolia16"):
        # A gull banks just above its reflection, then glides off.
        x=x0+3+round(p*9/7)
        y=y0+(3,3,3,3,4,4,3,3)[p]
        wing=(-2,-1,0,1,0,-1,-2,-2)[p]
        d.line((x-2,y0+6,x+1,y0+6),3)
        d.line((x-3,y+wing,x-2,y+wing,x,y+1,x+2,y+wing,x+3,y+wing),0)
        d.line((x-1,y+1,x+1,y+1),0)
        d.point((x+1,y+2),3)
        return
    if slug in ("orchard","apiary","magnolia02","magnolia07","magnolia14","magnolia17"):
        # A cottontail pauses, flicks an ear and hops through the grass.
        x=x0+3+(0,0,0,1,3,6,8,8)[p]
        y=y0+(6,6,6,5,4,5,6,6)[p]
        d.line((x-2,y0+7,x+2,y0+7),3)
        d.ellipse((x-2,y-2,x+1,y),0)
        d.rectangle((x,y-3,x+2,y-1),0)
        d.point((x+2,y-2),3)
        d.line((x,y-3,x-int(p in (1,2,3)),max(y0,y-5)),0)
        d.point((x-3,y-1),0)
        return
    for side in (-1,1):
        w=1 if p%2 else 3
        d.line((x+side,y,x+w*side,y-2),0,1)
        d.line((x+side,y,x+w*side,y-1),0)
        d.line((x+side,y+1,x+min(2,w)*side,y+2),1)
    d.line((x,y-1,x,y+1),3)


def dusk(frame,slug,p):
    d=ImageDraw.Draw(frame)
    # Architecture coordinates in the original paintings, in world pixels.
    windows={
        "station":[(14,107),(18,107),(22,107)],
        "clubhouse":[(10,231),(14,231),(25,231),(31,231)],
        "magnolia01":[(108,167),(118,167),(121,167),(130,167)],
        "magnolia18":[(x,y) for y in (45,55) for x in (12,15,22,25,49,52,59,62)],
        "pelican04":[(115,213),(122,213)],
        "pelican18":[(17,193),(22,193),(26,193),(24,202),(28,202),(37,202)]
    }
    for i,(x,y) in enumerate(windows.get(slug,())):
        if slug in BAY:
            stamp=BAY[slug]["primary"]
            x+=stamp["x"]-(104 if slug=="pelican04" else 4)
            y+=stamp["y"]-(191 if slug=="pelican04" else 178)
        d.rectangle((x,y,x+1,y+2),0)
        d.point((x,y+2), 1 if (p+i*3)%8 in (0,1) else 0)
    lamps={"lantern":[(30,92),(68,100),(140,147),(20,195)],
           "tidepool":[(15,63)],"pelican02":[(19,24),(43,45)]}
    for i,(x,y) in enumerate(lamps.get(slug,())):
        if slug=="pelican02":
            x+=BAY[slug]["primary"]["x"]-8
            y+=BAY[slug]["primary"]["y"]-21
        r=1+int((p+i*2)%8 in (2,3,4))
        d.ellipse((x-r,y-r,x+r,y+r),1)
        d.line((x,y-1,x,y+1),0)
        d.line((x-1,y,x+1,y),0)
    if slug=="pelican01":
        # The Fresnel lens rotates past three separated panes.
        x0,y=BAY[slug]["primary"]["x"],BAY[slug]["primary"]["y"]+10
        for i,x in enumerate((x0+13,x0+18,x0+23)):
            d.rectangle((x,y,x+2,y+4), 0 if abs(i*2+1-p)<2 else 1)
        x=x0+12+p*2
        d.line((x,y+1,x,y+3),0)
        d.line((x-1,y+2,x+1,y+2),0)


def shade_strip(a,attrs,shared,site,slug,cx,cy):
    # Keep moving shade off the putting line and away from the cup.
    if slug == "sideboard": return []
    choices=[]
    for k in range(60,len(attrs)-3):
        if k%20>17 or (site is not None and abs(k-site)<4): continue
        if abs(k%20*8-cx)<32 and abs(k//20*8-cy)<25: continue
        if attrs[k] not in ((7,) if slug in BAY else (4,)): continue
        cells = [k,k+1,k+2]
        if any(attrs[i]!=attrs[k] or len(shared[canonical(cell(a,i))])!=1 for i in cells): continue
        # Prefer leaf banks. At the coast avoid shading white-painted ships.
        glint=sum(cell(a,i).count(0) for i in cells)
        choices.append((glint + abs(k//20*8-a.height//2)//4,k))
    if not choices: return []
    first=min(choices)[1]
    return list(range(first,first+3))


def shadow(frame,cells,p):
    if not cells: return
    left,top=cells[0]%20*8,cells[0]//20*8
    # Scalloped cloud shadow crossing the trees. The first and last
    # silhouettes sit just beyond the patch for a seamless return.
    for y in range(1,7):
        for x in range(24):
            dx=x+7-p*5
            if dx*dx+(y-4)**2*3>32 and (dx-4)**2+(y-3)**2*3>10: continue
            pt=left+x,top+y
            v=frame.getpixel(pt)
            if v in (1,2) and ((x+y)%3 or abs(dx)<3): frame.putpixel(pt,v+1)


def animate(slug,x,y,night=False):
    a,attrs,colors = read_hole(slug)
    patterns = defaultdict(list)
    for i in range(len(attrs)): patterns[cell(a,i)].append(i)
    shared = defaultdict(list)
    for dat,indices in patterns.items(): shared[canonical(dat)].extend(indices)
    site = flutter_site(a,attrs,shared,slug,x,y)
    shade = shade_strip(a,attrs,shared,site,slug,x,y)
    frames = []
    for p in range(PHASES):
        frame = a.copy()
        breeze(frame,a,attrs,x,y,slug=="sideboard",p)
        ripple(frame,a,attrs,patterns,slug,p)
        landmark(frame,slug,p)
        if night: dusk(frame,slug,p)
        else: shadow(frame,shade,p)
        flutter(frame,site,p,slug,night)
        frames.append(frame)
    # GB Studio can reuse one tile in many locations. A reused tile is only
    # safe when every occurrence has exactly the same motion (e.g. water).
    changes = {}
    for original,indices in patterns.items():
        variations = [tuple(cell(f,k) for f in frames) for k in indices]
        if len(set(variations))!=1 or shared[canonical(original)] != indices:
            for f in frames:
                for k in indices: f.paste(Image.frombytes("L",(8,8),original),(k%20*8,k//20*8))
            continue
        if set(variations[0]) != {original}: changes[indices[0]] = variations[0]
    flags = [i for i in changes if attrs[i]==3 and abs(i%20*8-x)<14 and abs(i//20*8-y)<22]
    assert any(len(set(changes[i]))>=3 for i in flags), slug
    assert all(k>=40 for k in changes)
    ordered = sorted(changes,key=lambda k:(k not in flags,k))
    return frames,attrs,colors,{k:changes[k] for k in ordered}


def pack(data):
    return bytes(sum(((data[y*8+i]>>bit)&1)<<(7-i) for i in range(8))
                 for y in range(8) for bit in range(2))


def generate():
    banks = [bytearray()]
    entries = []
    coords = []
    limit = 0
    for slug,x,y in holes():
        frames,attrs,colors,changes = animate(slug,x,y)
        evening,_,_,after_dark = animate(slug,x,y,True)
        a,_,_=read_hole(slug)
        shared=defaultdict(list)
        for i in range(len(attrs)): shared[canonical(cell(a,i))].append(i)
        site=flutter_site(a,attrs,shared,slug,x,y)
        visitors=[] if site is None else [site,site+1]
        if site is None: print(slug,"no visitor")
        if slug == "sideboard":
            # The non-scrolling opener can page-flip its whole 6x6 mill,
            # keeping all blades in sync even if a putt interrupts staging.
            mill = [row*20+col for row in range(2,8) for col in range(6)]
            mill_attrs = [8+attrs[k] for k in mill]
            mill_pixels = b"".join(pack(cell(f,k)) for f in frames for k in mill)
            changes = {k:seq for k,seq in changes.items() if k not in mill}
            banks[0].extend(mill_pixels)
        # Both lighting states use the same cell order. Wildlife comes last
        # so its two tiles can be restored between occasional visits.
        keys=list(dict.fromkeys([*changes,*after_dark]))
        if slug=="sideboard": keys=[k for k in keys if k not in mill]
        keys=[k for k in keys if k not in visitors]+visitors
        assert all(len(shared[canonical(cell(a,k))])==1 for k in visitors)
        pixels=b"".join(pack(cell(f,k)) for f in frames+evening for k in keys)
        pixels+=b"".join(pack(cell(a,k)) for k in visitors)
        assert len(pixels)<=15700
        if len(banks[-1])+len(pixels)>15700: banks.append(bytearray())
        name = f"living_frames_{len(banks)-1}"
        entries.append(f"    {{ {name} + {len(banks[-1])}, living_cells + {len(coords)}, "
                       f"BANK({name}), {len(keys)}, {len(visitors)} }}, // {slug}")
        coords.extend(keys)
        banks[-1].extend(pixels)
        limit = max(limit,len(keys))
        print(f"{slug:14} {len(keys):2} tiles  {len(pixels):5} bytes")
    header = "// Generated by design/build_living_course.py.\n"
    inc = header + f"enum {{ LIVING_CAPACITY = {limit}, LIVING_PHASES = {PHASES} }};\n"
    for n,bank in enumerate(banks):
        name = f"living_frames_{n}"
        inc += f"BANKREF_EXTERN({name})\nextern const uint8_t {name}[];\n"
        data = header + f"#pragma bank 255\n#include <gb/gb.h>\nBANKREF({name})\nconst uint8_t {name}[] = {{\n"
        data += "".join("    "+", ".join(map(str,bank[i:i+16]))+",\n" for i in range(0,len(bank),16))
        (DEST / (name+".c")).write_text(data+"};\n")
    inc += "static const uint8_t mill_attrs[] = {" + ", ".join(map(str,mill_attrs)) + "};\n"
    pages = list(range(152,164))+list(range(192,252))
    inc += "static const uint8_t mill_maps[] = {" + ", ".join(map(str,pages)) + "};\n"
    inc += "static const uint16_t living_cells[] = {\n"
    inc += "".join("    "+", ".join(map(str,coords[i:i+12]))+",\n" for i in range(0,len(coords),12))
    inc += "};\nstatic const living_scene_t living_scenes[] = {\n"+"\n".join(entries)+"\n};\n"
    (DEST / "living_frames.inc").write_text(inc)
    print(f"{sum(map(len,banks))} bytes, {len(banks)} banks, {limit} slots")


if __name__ == "__main__":
    generate()
