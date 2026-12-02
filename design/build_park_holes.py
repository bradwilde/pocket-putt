"""Fit the approved second-row artwork to the collision rails and encode native GBC backgrounds."""
from itertools import groupby
from pathlib import Path
import json
import uuid

import numpy as np
from PIL import Image, ImageDraw

from build_mill_rails import (ORCHARD_LEFT, ORCHARD_RIGHT, STATION_LEFT, STATION_RIGHT,
                              BANDSTAND_LEFT, BANDSTAND_RIGHT)

ROOT = Path(__file__).resolve().parents[1]
BACKGROUND = ROOT / "assets/backgrounds"
PALETTES = ROOT / "project/palettes"
REVIEW = ROOT / "design/reviews"
SHEET = Image.open(REVIEW / "Holes-03-05-art-study-v2.png").convert("RGB")
LAYOUT = Image.open(REVIEW / "Holes-03-05-layout-v2.png").convert("RGB")
DMG = np.array([[224, 248, 207], [134, 192, 108], [48, 104, 80], [7, 24, 33]], dtype=np.uint8)
# Artwork coordinates are measured on a 300 x 300 drawing of each panel.
HOLES = [
    ("orchard", ORCHARD_LEFT, ORCHARD_RIGHT, (49,119), (84,47),
     [(75,55),(44,89),(44,136),(61,166),(45,198),(46,238),(71,264)],
     [(194,55),(231,94),(231,213),(207,241),(176,264)]),
    ("station", STATION_LEFT, STATION_RIGHT, (93,119), (76,46),
     [(101,55),(73,86),(73,119),(68,143),(68,174),(85,196),(89,210),(99,264)],
     [(192,55),(229,94),(229,122),(247,143),(247,175),(259,208),(259,239),(235,264)]),
    ("bandstand", BANDSTAND_LEFT, BANDSTAND_RIGHT, (64,36), (75,123),
     [(66,54),(141,125),(98,168),(144,215),(92,269)],
     [(137,54),(203,125),(159,168),(219,229),(182,269)]),
]
# Slot zero is also the live HUD palette. The other ramps share colours at
# grass/wood boundaries so adjacent tiles keep a continuous contact stripe.
RAMPS = [
    ("FFEDB5", "F2C341", "376E39", "08464A"),
    ("EABB63", "A86539", "639D42", "653E29"),    # timber against turf
    ("FBD463", "B3D766", "639D42", "174E41"),    # cup, pin and apron
    ("ECAD63", "639D42", "418473", "A74C34"),    # tee and markers
    ("C5C25B", "829F40", "43753C", "20482F"),    # foliage
    ("E9BC74", "B47A46", "697C3B", "413D30"),    # grass and park structures
    ("E3D09A", "A85436", "4D8051", "283F39"),    # apples, train and gazebo
]
TURF = (99,157,66)
# This eighth background palette belongs only to the station. Its exact turf
# colour lets grass show through the wheel gaps and both carriage doors.
TRAIN_RAMP = ("F6D29B", "BC6644", "639D42", "203D3B")
TRAIN = Image.open(ROOT / "design/station-train.png").convert("RGBA")
TRAIN_ORIGIN = (35,64)

def stable_id(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "crazy-shot/course/" + name))

def save_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")

def render(index, left, right, tee, cup, src_left, src_right):
    # Source panels have narrow cream gutters. Fit scenic detail either side
    # independently so the station office and bandstand stay outside the rails.
    crops = [(0,0,716,724),(732,0,1445,724),(1461,0,2172,724)]
    art = SHEET.crop(crops[index]).resize((300,300), Image.Resampling.LANCZOS)
    pixels = np.asarray(art)
    ground = np.empty((144,160,3), np.uint8)
    for y in range(144):
        spans = []
        for edge, source in ((left,src_left),(right,src_right)):
            src_y = np.interp(y,[18]+[v for _,v in edge]+[144],
                                [36]+[v for _,v in source]+[300])
            dest_x = np.interp(y,[v for _,v in edge],[v for v,_ in edge])
            src_x = np.interp(src_y,[v for _,v in source],[v for v,_ in source])
            spans.append((dest_x,src_x,src_y))
        (l,a,yl),(r,b,yr) = spans
        for x in range(160):
            sx = np.interp(x,[0,l,r,159],[0,a,b,299])
            sy = np.interp(x,[l,r],[yl,yr])
            ground[y,x] = pixels[min(299,round(sy)),min(299,round(sx))]
    result = Image.fromarray(ground)
    offset = index * 486
    plan = LAYOUT.crop((offset,0,offset+480,432)).resize((160,144),Image.Resampling.NEAREST)
    # The review layout has a ball and an aim line. Retain the tee markers
    # and rebuild the clean playing surface underneath all dynamic sprites.
    clean = Image.new("RGB",(160,144),TURF)
    d = ImageDraw.Draw(clean)
    tx,ty = tee
    d.rectangle((tx-10,ty-6,tx+10,ty+6),fill="#498875")
    for xx in (tx-10,tx+9):
        d.rectangle((xx,ty-2,xx+1,ty+3),fill="#c96139")
        d.point((xx,ty-2),fill="#efbe55")
    cx,cy = cup
    clean.paste(plan.crop((cx-16,cy-14,cx+17,cy+10)),(cx-16,cy-14))
    # Clip the turf to the actual inner edge. Keep the blueprint's original
    # mitres and wood joins, but replace the schematic scenery outside them.
    outline = left + right[::-1]
    inner = Image.new("L",result.size)
    ImageDraw.Draw(inner).polygon(outline,fill=255)
    detail = np.asarray(plan)
    rail = np.zeros_like(np.asarray(inner), dtype=bool)
    for color in ((103,57,42),(158,77,46),(201,115,65),(243,190,85),(150,80,46)):
        rail |= (detail == color).all(axis=2)
    near = Image.new("L",result.size)
    ImageDraw.Draw(near).line(outline+[outline[0]],fill=255,width=13)
    rail &= np.asarray(near) > 0
    result.paste(clean,(0,0),inner)
    result.paste(plan,(0,0),Image.fromarray((rail*255).astype(np.uint8)))
    if index == 0:
        # The planter timber uses the exact eight collision faces. Keep the
        # high-detail fruit and branches inside that silhouette.
        planter = [(60,67),(74,67),(82,75),(82,89),(74,97),(60,97),(52,89),(52,75)]
        mask = Image.new("L",result.size)
        ImageDraw.Draw(mask).polygon(planter,fill=255)
        result.paste(plan,(0,0),mask)
        tree = art.crop((104,118,165,182)).resize((26,25),Image.Resampling.LANCZOS)
        mask = Image.new("L",tree.size)
        ImageDraw.Draw(mask).polygon([(0,12),(2,8),(5,7),(6,4),(10,2),(15,1),(18,2),(21,3),
                                      (23,7),(25,11),(24,15),(20,18),(16,19),(17,22),(20,24),
                                      (8,24),(10,21),(10,19),(5,18),(1,16)],fill=255)
        result.paste(tree,(54,68),mask)
    if index == 1:
        result.paste(TRAIN, TRAIN_ORIGIN, TRAIN)
    result.paste(plan.crop((0,0,160,19)),(0,0))
    ImageDraw.Draw(result).rectangle((64,0,159,15),fill="#08464a")
    return result

def encode(image, station=False):
    rgb = np.asarray(image, dtype=np.int32)
    palettes = RAMPS + [TRAIN_RAMP] if station else RAMPS
    ramps = np.array([[tuple(bytes.fromhex(c)) for c in ramp] for ramp in palettes],dtype=np.int32)
    if station:
        train_mask = Image.new("L", image.size)
        train_mask.paste(TRAIN.getchannel("A"), TRAIN_ORIGIN)
        train_mask = np.asarray(train_mask)
    indices = np.empty((144,160),np.uint8)
    attributes = []
    for y in range(0,144,8):
        for x in range(0,160,8):
            tile = rgb[y:y+8,x:x+8]
            differences = tile[None,:,:,None,:] - ramps[:,None,None,:,:]
            distance = ((differences ** 2) * [3,4,2]).sum(axis=4)
            errors = distance.min(axis=3)
            weights = np.ones((8,8))
            weights[(tile == [243,190,85]).all(axis=2)] = 4
            if station:
                train_pixels = train_mask[y:y+8,x:x+8] > 0
                if train_pixels.any():
                    weights[train_pixels] = 4
                else:
                    errors = errors[:len(RAMPS)]
            palette = int((errors * weights).sum(axis=(1,2)).argmin())
            # The end tiles straddle the timber rails. Keep their established
            # wood ramp so the engine and coach do not repaint the course edge.
            if station and train_pixels.any() and x in (32,136):
                palette = 1
            if y < 16 and x >= 24: palette = 0
            attributes.append(palette)
            indices[y:y+8,x:x+8] = distance[palette].argmin(axis=2)
    rle = ""
    for palette, same in groupby(attributes):
        length = len(list(same))
        rle += f"{palette:02x}" + ("!" if length == 1 else f"{length:x}+")
    return Image.fromarray(DMG[indices]), rle

def main():
    for i,ramp in enumerate(RAMPS[1:],1):
        save_json(PALETTES / f"park_{i}.gbsres",dict(_resourceType="palette",
                  id=stable_id(f"palette/{i}"),name=f"Park {i}",colors=list(ramp)))
    save_json(PALETTES / "station_train.gbsres",dict(_resourceType="palette",
              id=stable_id("station/train-palette"),name="Station train",colors=list(TRAIN_RAMP)))
    for index,(name,*geometry) in enumerate(HOLES):
        image, attrs = encode(render(index,*geometry), station=name == "station")
        image.save(BACKGROUND / f"{name}.png")
        save_json(BACKGROUND / f"{name}.png.gbsres",dict(_resourceType="background",
                  id=stable_id("bg/"+name),name=f"Hole 0{index+3}",symbol="bg_"+name,tileColors=attrs,
                  filename=f"{name}.png",width=20,height=18,imageWidth=160,imageHeight=144,autoColor=False))

if __name__ == "__main__":
    main()
