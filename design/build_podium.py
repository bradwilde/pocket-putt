"""Draw and pack the tournament awards and individual playing cards."""
from PIL import Image, ImageDraw
from build_hud import FONT, STATES, ROOT, word
from build_celebrations import array

RAMPS = [
    ("0B2936", "114351", "277265", "9EDEC0"),  # night sky, mountains, spruces
    ("0B2936", "A56032", "F3BA45", "FFF1A4"),  # gold cup
    ("103C39", "FFEDC3", "D6AD5B", "286054"),  # green enamel
    ("DFB55D", "103C39", "FFDA79", "B4763F"),  # engraved brass
    ("F7EDCD", "164740", "DDD3B4", "ADAA90"),  # cream card
    ("103C39", "FF7565", "AB4350", "FFF4C5"),  # red ball
    ("103C39", "F7C644", "B77F36", "FFF7C7"),  # yellow ball and scoring gold
    ("103C39", "65B8FF", "386CA3", "EEFFFF"),  # blue ball
]
PALETTE = [v for ramp in RAMPS for color in ramp for v in bytes.fromhex(color)]
GREEN, GOLD, PAPER = 8, 12, 16


def canvas():
    image = Image.new("P", (160,144), GREEN)
    image.putpalette(PALETTE)
    return image, ImageDraw.Draw(image)


def sky(d):
    d.rectangle((0,0,159,47),fill=0)
    # Layers of distant hills and near banks. Keep the middle navy so
    # the cup, laurels and steps can use their own four-colour ramp.
    for s in (1,-1):
        X = lambda u: u if s==1 else 159-u
        def fill(points, c):
            d.polygon([(X(x),y) for x,y in points],fill=c)
        fill([(0,9),(5,13),(12,14),(23,21),(28,20),(43,28),(47,31),(47,47),(0,47)],1)
        fill([(0,26),(7,24),(19,28),(23,27),(32,31),(47,34),(47,39),(0,39)],2)
        fill([(0,31),(12,32),(29,36),(47,37),(47,41),(0,41)],1)
        for x,h in [(1,22),(7,16),(11,23),(15,11),(19,15),(23,10),(28,8),(35,6)]:
            y = 37 - h
            for i in range(3):
                m = y + i*h//5
                r = 1+h//10+i
                fill([(x,m),(x-r,m+h//2),(x+r,m+h//2)],0)
            d.line((X(x),y,X(x),37),fill=0)
        fill([(0,35),(18,36),(32,38),(47,39),(47,47),(0,47)],0)
        for x,y,w in ((22,41,11),(24,43,6),(35,42,8),(8,40,5),(42,45,4),(29,46,11)):
            d.line((X(x),y,X(x+w),y),fill=1)
        for x,y in ((3,6),(16,11),(24,6),(27,17),(41,13),(44,3),(34,5)):
            d.point((X(x),y+(s==1)*2),fill=3 if x%2 else 2)
        for x,y in ((11,5),(37,19)):
            d.line((X(x-1),y,X(x+1),y),fill=3)
            d.line((X(x),y-1,X(x),y+1),fill=3)
    # Sculpted foot and two lower blocks of a tiered victory rostrum.
    d.rectangle((48,0,111,47),fill=4)
    for left,right,top in ((48,67,38),(92,111,40),(67,92,35)):
        d.rectangle((left,top,right,47),fill=5)
        d.rectangle((left+1,top+2,right-1,47),fill=4)
        d.line((left,top,right,top),fill=7)
        d.line((left,top+1,right,top+1),fill=6)
    word(d,77,39,"1",7)
    word(d,56,41,"2",6)
    word(d,100,42,"3",6)
    # Two chased handles and the laurel sprigs behind the cup.
    for side in (0,1):
        X = lambda x: x if side == 0 else 159-x
        def line(points,c,w=1):
            d.line([(X(x),y) for x,y in points],fill=c,width=w)
        line([(70,9),(61,9),(61,14),(64,18),(71,20)],5,3)
        line([(70,8),(61,8),(60,10),(60,13),(64,17),(71,19)],6,2)
        line([(66,8),(62,8),(60,10),(60,12)],7)
        line([(51,19),(54,26),(60,32),(68,34)],5)
        for x,y in ((52,23),(55,28),(59,31),(64,33)):
            line([(x,y),(x-3,y-1),(max(x-4,49),y-3)],6,2)
            line([(x+1,y-1),(x+1,y-5)],6,2)
            d.point((X(x+1),y-5),fill=7)
    d.polygon([(66,6),(93,6),(91,18),(87,23),(82,26),(77,26),(71,22),(68,17)],fill=5)
    d.polygon([(67,6),(90,6),(89,17),(85,22),(81,25),(77,25),(71,20),(69,16)],fill=6)
    d.polygon([(70,8),(75,8),(76,18),(79,23),(75,21),(72,17)],fill=7)
    d.rectangle((66,5,93,7),fill=5)
    d.rectangle((65,4,94,6),fill=6)
    d.line((66,4,93,4),fill=7)
    d.line((69,5,76,5),fill=7)
    d.rectangle((77,25,82,30),fill=5)
    d.rectangle((78,25,80,30),fill=6)
    d.line((76,26,82,26),fill=7)
    d.polygon([(77,29),(81,29),(87,32),(72,32)],fill=6)
    d.line((73,32,87,32),fill=7)
    d.rectangle((70,33,89,34),fill=5)
    for x,y in ((67,4),(94,13),(55,8),(105,21)):
        d.line((x-2,y,x+2,y),fill=7)
        d.line((x,y-2,x,y+2),fill=7)


def key(d,x,y,ch,label):
    d.rounded_rectangle((x,y,x+8,y+7),1,fill=GREEN+2)
    word(d,x+2,y+1,ch,GREEN)
    word(d,x+12,y+1,label,GREEN+1)


def arrows(d,x,y,vertical=False):
    for j in range(2):
        cx = x+3+j*7
        sign = j*2-1
        offsets = [(sign*2,0),(-sign,3),(-sign,-3)]
        if vertical:
            offsets = [(b,a) for a,b in offsets]
        d.polygon([(cx+a,y+3+b) for a,b in offsets],fill=GREEN+2)


def podium():
    image,d = canvas()
    sky(d)
    d.rectangle((0,48,159,55),fill=GOLD)
    for x in (6,146):
        d.polygon([(x,51),(x+3,49),(x+6,51),(x+3,54)],fill=GOLD+1)
    # Use the numeral font's ink index. The ROM can then highlight either
    # heading and its scores together without loading a second set of tiles.
    for x,label in ((5,"RANK"),(35,"PLAYER"),(82,"WINS"),(117,"STROKES")):
        word(d,x,57,label,GREEN+1)
    for y in (75,91,107):
        d.line((6,y,153,y),fill=GREEN+3)
        d.line((71,y,88,y),fill=GREEN)
    d.line((0,122,159,122),fill=GREEN+3)
    d.line((61,122,98,122),fill=GREEN+2)
    d.polygon([(76,128),(79,126),(82,128),(79,130)],fill=GREEN+2)
    key(d,5,136,"A","REPLAY")
    arrows(d,60,136)
    word(d,76,137,"CARDS",GREEN+1)
    key(d,122,136,"B","MENU")
    return image


def card():
    image,d = canvas()
    # Borrow the same shore as the awards scene.
    lake = podium().crop((0,24,160,40))
    image.paste(lake,(0,0))
    d.rectangle((40,0,119,15),fill=GREEN)
    word(d,58,5,"SCORECARD",GREEN+1)
    d.rectangle((0,24,159,119),fill=PAPER)
    for x,label in ((6,"HOLE"),(36,"PAR"),(61,"STROKES"),(116,"TO PAR")):
        word(d,x,25,label,PAPER+1)
    for x in (29,52,100):
        d.line((x,32,x,103),fill=PAPER+2)
    d.line((6,107,153,107),fill=PAPER+3)
    word(d,5,113,"NINE",PAPER+1)
    word(d,5,121,"ROUND",GREEN+2)
    arrows(d,6,136)
    word(d,22,137,"PLAYER",GREEN+1)
    key(d,122,136,"B","BACK")
    return image


def pack(image):
    for y in range(0,image.height,8):
        for x in range(0,image.width,8):
            pix = image.crop((x,y,x+8,y+8)).tobytes()
            p = {v//4 for v in pix}
            assert len(p) == 1,(x,y,p)
            tile = tuple(sum(((pix[j+i] >> bit)&1) << (7-i) for i in range(8))
                         for j in range(0,64,8) for bit in (0,1))
            yield p.pop(),tile


def main():
    tiles,ids,attrs = {},[],[]
    for page in (podium(),card()):
        for p,tile in pack(page):
            i = tiles.setdefault(tile,len(tiles))
            ids.append(i & 255)
            attrs.append(p+(8 if i>=256 else 0))
    assert 128 < len(tiles) < 256, len(tiles)
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-+ "
    font = Image.new("L",((len(alphabet)+2)*8,8),0)
    d = ImageDraw.Draw(font)
    for i,ch in enumerate(alphabet):
        x = i*8+2
        if ch in "-+":
            d.line((x-1,4,x+3,4),fill=1)
            if ch == "+": d.line((x+1,2,x+1,6),fill=1)
        else:
            word(d,x,1,ch,1)
    x = len(alphabet)*8
    for u in [x,x+8]:
        d.ellipse((u+1,1,u+6,6),fill=2)
        d.ellipse((u+1,1,u+5,5),fill=1)
        if u != x: d.line((u+2,2,u+3,2),fill=3)
    src = "// Generated by design/build_podium.py.\n"
    src += array("podium_tiles",[v for tile in tiles for v in tile])
    src += array("podium_ids",ids) + array("podium_attrs",attrs)
    src += array("podium_font",[v for p,tile in pack(font) for v in tile])
    # Separate compact, illustrated instructions for the 18-hole card.
    strip = Image.new("L",(48,8))
    d = ImageDraw.Draw(strip)
    arrows(d,1,0,True)
    word(d,18,1,"SIDE",GREEN+1)
    strip = strip.point(lambda v:v & 3)
    src += array("side_keys",[v for p,tile in pack(strip) for v in tile])
    # Pair two independently selectable labels. Both use the same 8x16
    # space and keep a breathing line above the tournament format.
    tags = []
    for name in ("STROKE PLAY","MATCH PLAY","FRONT NINE","BACK NINE","ALL 18"):
        tag = Image.new("L",(56,16))
        d = ImageDraw.Draw(tag)
        d.line((0,2,55,2),fill=3)
        word(d,(57-len(name)*5)//2,6,name,2)
        tags.extend(v for p,tile in pack(tag) for v in tile)
    src += array("round_tags",tags)
    colors = [sum((PALETTE[i+c]>>3) << (c*5) for c in range(3)) for i in range(0,96,3)]
    src += array("podium_palette",colors).replace("uint8_t","palette_color_t")
    (STATES/"podium_art.inc").write_text(src)
    print("Award ceremony and card:",len(tiles),"distinct tiles")


if __name__ == "__main__":
    main()
