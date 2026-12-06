"""Draw the Pocket Putt 2.0 postcards and clubhouse screens in native CGB tiles."""
from functools import lru_cache
from random import Random
from PIL import Image, ImageDraw, ImageColor
from build_clubhouse import label, STATES

D, T, G, C = '#083c37', '#25836b', '#ffca48', '#fff0c6'
P, M, L, S = '#15523a', '#50954d', '#accc4f', '#48c6c5'
W, R, H, B = '#26969c', '#ef5137', '#f38ba3', '#a8e8d0'
BASE = [[D,T,G,C],[G,T,C,D],[D,T,C,G],[D,T,B,'#a3e295']]
BALLS = [[D,T,C,c] for c in ['#ffffff','#ff6b55',G,'#60baff']]
ART = [[D,T,G,C],[G,T,C,D],[D,T,S,C],[D,M,L,C],
       [D,W,S,B],[D,R,G,C],[D,M,H,C],[D,R,S,C]]
GLYPHS = ' ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-./<>:*'
FONT_START = 128 - len(GLYPHS)
# Common screen geometry. Dynamic text never touches borrowed sprite tiles.
SCREENS = (
    ('GAME SETUP', 'A / START  CONFIRM     B  BACK', 'balls'),
    ('CLUBHOUSE', '< > PAGE   A SETTINGS   B BACK', 'cup'),
    ('TROPHIES', '< > PAGE   A SETTINGS   B BACK', 'cup'),
    ('PERSONAL BESTS', '< > PAGE   A SETTINGS   B BACK', 'cup'),
    ('SETTINGS', '< > CHANGE      B DONE', 'flag'),
    ('PAUSED', 'A CHOOSE     B RESUME', 'flag'),
    ('CONFIRM', 'A CONFIRM     B CANCEL', 'flag'),
)

def center(d, y, text, color, small=False, x=80, space=None):
    pitch = space or (5 if small else 6)
    label(d,(x-(len(text)*pitch-1)//2, y),text,color,small=small,space=pitch)

def scenic(magnolia):
    im=Image.new('RGB',(160,64),S)
    d=ImageDraw.Draw(im)
    rng=Random(13 + magnolia)
    def line(x,y,w,c): d.line((x,y,x+w-1,y),c)
    def oval(x,y,w,h,c): d.ellipse((x-w,y-h,x+w,y+h),c)
    def pine(x,y,h,c):
        for i in (0,1,2):
            z=y-h+i*h//5
            r=h//6+i
            d.polygon([(x,z),(x-r,z+h//2),(x+r,z+h//2)],c)
        d.rectangle((x-1,y-h//4,x+1,y),c)
    for x,y in [(9,8),(40,13),(98,6),(153,11)]:
        for dx,dy,rad in [(-7,0,5),(-2,-2,5),(4,-1,5),(9,0,3)]:
            oval(x+dx,y+dy,rad,rad//2,C)
        line(x-16,y+2,30,C)
    x=27 if magnolia else 121
    oval(x,10,6,6,C)
    for x,y in [(68,8),(74,5)]:
        d.line((x-2,y-1,x,y,x+2,y-1),D)
    d.polygon([(-1,24),(9,19),(21,22),(39,15),(61,22),(83,17),(94,19),
               (109,13),(131,21),(151,15),(160,18),(160,36),(-1,36)],T)
    for x in range(-2,170,4): pine(x,32,rng.randrange(8,19),T if x%3 else D)
    for x in (-2,7,14,144,152,159): pine(x,38,rng.randint(22,36),D)
    d.rectangle((0,32,159,63),M)
    for x in range(0,160,8): oval(x,32,7,rng.randint(3,5),M)
    d.polygon([(-1,42),(22,39),(48,42),(97,36),(126,39),(162,36),(162,64),(-1,64)],L)
    if magnolia:
        # A columned white clubhouse and cupola above a flowering bank.
        d.rectangle((53,16,106,33),C)
        d.rectangle((36,23,123,34),C)
        for y in (23,29):
            for x in range(40 if y==29 else 57,122 if y==29 else 106,6):
                d.rectangle((x,y,x+2,y+3),D)
        for x1,x2,y in [(31,57,23),(102,128,23),(48,111,16)]:
            d.polygon([(x1,y),(x1+8,y-6),(x2-8,y-6),(x2,y)],D)
            line(x1,y,x2-x1,C)
        d.rectangle((76,6,83,10),C)
        d.polygon([(74,6),(79,2),(85,6)],D)
        line(78,8,3,D)
        d.rectangle((65,23,94,33),T)
        for x in range(66,95,5): d.rectangle((x,23,x+1,33),C)
        d.polygon([(62,23),(80,15),(97,23)],C,D)
        line(64,34,32,C)
        oval(80,20,2,1,D)
        for x in range(0,162,5):
            if 69<x<91: continue
            y=36+rng.randint(-1,1)
            oval(x,y,5,3,D)
            for j in range(6): oval(x+rng.randint(-4,4),y+rng.randint(-2,1),1,1,rng.choice([M,H,H,C]))
    else:
        # A working Dutch windmill with a striped cap and lattice sails.
        d.polygon([(31,41),(36,16),(48,16),(54,41)],C,D)
        d.polygon([(31,17),(42,8),(53,17)],R,D)
        d.rectangle((39,33,45,41),D)
        d.rectangle((41,25,43,28),T)
        line(31,31,23,D)
        for a,b in [(1,-1),(-1,-1),(-1,1),(1,1)]:
            x,y=42,20
            d.line((x,y,x+16*a,y+16*b),D,2)
            d.polygon([(x+16*a,y+16*b),(x+13*a,y+19*b),(x+5*a,y+11*b),(x+8*a,y+8*b)],C,D)
            for j in range(9,17,3): d.line((x+j*a,y+j*b,x+(j-3)*a,y+(j+3)*b),D)
        oval(42,20,3,3,D)
        oval(42,20,1,1,C)
        for x in (8,17,70,79,85,139,148,160):
            pine(x,40,rng.randint(16,27),D)
    # Curving stream, bridge and foreground green.
    d.polygon([(0,48),(25,45),(51,46),(68,43),(86,42),(96,46),(116,47),
               (105,51),(82,51),(60,60),(30,64),(0,64)],W)
    for x in range(1,79,4):
        y=rng.randrange(48,55 if x<65 else 51)
        line(x,y,rng.randint(2,7),rng.choice([B,S,W]))
    for y in range(56,64,2): line(rng.randrange(3,29),y,rng.randint(5,18),S)
    for c,dy in [(D,0),(C,-1)]:
        d.arc((52,40+dy,88,54+dy),180,360,c,3)
    for x in range(56,89,7): d.line((x,43-abs(72-x)//-5,x,41+abs(72-x)//5),D)
    d.arc((52,36,88,52),180,360,D)
    oval(120,58,52,9,M)
    oval(120,56,42,7,L)
    oval(121,56,5,1,D)
    d.line((120,30,120,55),D,2)
    d.line((121,31,121,54),C)
    d.polygon([(122,30),(133,34),(122,39)],R,D)
    d.line((123,32,129,34),R,2)
    d.line((129,34,132,34),D,2)
    for x in list(range(0,19,3))+list(range(146,163,3)):
        y=61+rng.randint(-2,2)
        oval(x,y,5,5,D)
        oval(x,y-2,3,2,M)
        for j in range(3): oval(x+rng.randint(-3,3),y+rng.randint(-3,1),1,1,rng.choice([H,C]) if magnolia else L)
    return im

def page(index):
    im=Image.new('RGB',(160,144),D)
    d=ImageDraw.Draw(im)
    if index<2:
        center(d,4,'CHOOSE COURSE',C,False,80,7)
        for x in (8,132):
            d.line((x,7,x+19,7),T)
            d.line((x,8,x+19,8),T)
        im.paste(scenic(index),(0,16))
        d.rectangle((0,80,159,97),fill=G)
        center(d,84,'MAGNOLIA NATIONAL' if index else 'POCKET PARK',D,False,80,7)
        for x,s in [(6,'<'),(149,'>')]: label(d,(x,84),s,D,False)
        # The active course is the only selection. Keep navigation at left
        # and put the optional destinations together on the right.
        d.line((8,114,151,114),T)
        for y,button,action,key,word in [(117,'A','NEXT','START','CLUBHOUSE'),
                                         (131,'B','BACK','SELECT','SETUP')]:
            primary = button == 'A'
            d.rounded_rectangle((9,y,20,y+9),3,G if primary else C)
            center(d,y+2,button,D,True,15)
            label(d,(26,y+2),action,G if primary else C,True,6)
            d.rounded_rectangle((69,y,102,y+9),2,outline=T)
            center(d,y+2,key,C,True,86)
            label(d,(108,y+2),word,C)
        return im, ART
    title,helptext,icon = SCREENS[index-2]
    for x in range(5,160,8):
        d.line((x,0,x-7,7),T)
        d.line((x,24,x-7,31),T)
    d.rectangle((0,4,159,26),fill=D)
    d.line((0,4,159,4),G)
    d.line((0,26,159,26),G)
    center(d,12,title,C,False,92,7)
    if icon=='cup':
        d.ellipse((9,9,25,16),outline=G,width=2)
        d.rectangle((16,14,18,21),fill=G)
        d.polygon([(12,9),(22,9),(20,17),(17,19),(14,17)],G)
        d.line((13,9,14,14),C)
        d.line((13,22,21,22),G,2)
    elif icon=='flag':
        d.ellipse((7,18,26,22),T)
        d.line((14,7,14,20),C)
        d.polygon([(15,7),(25,10),(15,14)],G)
    else:
        for x,y in ((12,15),(22,15),(17,11)):
            d.ellipse((x-5,y-5,x+5,y+5),T,D)
            d.ellipse((x-4,y-4,x+3,y+3),G if y==11 else C)
            d.line((x-2,y-2,x,y-2),C)
            d.point((x+1,y+2),D)
    for y in range(33,128,8):
        for x in (2,157): d.point((x,y),T)
    if title=='GAME SETUP':
        d.line((8,74,151,74),T)
        center(d,78,'BALL COLOR',G,True,67)
        center(d,78,'INITIALS',G,True,132)
        d.line((105,78,105,118),T)
        # The two arrow pairs occupy tile columns 1-3 and 9-11.
        # The game swaps them while the cursor is on a letter.
        for x in (14,24):
            top,tip = (126,121) if x == 14 else (121,126)
            d.line((x,top,x,tip),G)
            stem = tip + (2 if x == 14 else -2)
            d.line((x-2,stem,x,tip,x+2,stem),G)
        label(d,(34,121),'MOVE',C,True,6)
        label(d,(77,121),'< >',G)
        label(d,(99,121),'CHANGE',C,True,6)
    if title=='PAUSED': d.line((8,83,151,83),T)
    if title=='CLUBHOUSE':
        for y in (74,107): d.line((16,y,143,y),T)
    d.line((4,129,155,129),T)
    center(d,134,helptext,C,True)
    return im, BASE + BALLS

def encoded(tile):
    return bytes(sum(((tile[y*8+x]>>b)&1)<<(7-x) for x in range(8))
                 for y in range(8) for b in (0,1))

def compile_page(n):
    image,pal=page(n)
    rgb=[list(map(ImageColor.getrgb,p)) for p in pal]
    @lru_cache(None)
    def nearest(px,i):
        return min((sum((a-b)**2 for a,b in zip(px,v)),k) for k,v in enumerate(rgb[i]))
    out=Image.new('RGB',image.size)
    patterns={}
    orientations={}
    layout,attrs=[],[]
    for y in range(0,144,8):
        for x in range(0,160,8):
            tile=image.crop((x,y,x+8,y+8))
            pixels=list(tile.get_flattened_data()) if hasattr(tile, "get_flattened_data") else list(tile.getdata())
            colors=tile.getcolors()
            p=min(range(8),key=lambda i:sum(k*nearest(px,i)[0] for k,px in colors))
            indices=bytes(nearest(px,p)[1] for px in pixels)
            for j,c in enumerate(indices): out.putpixel((x+j%8,y+j//8),rgb[p][c])
            if indices not in orientations:
                idx = patterns.setdefault(encoded(indices), len(patterns))
                # Reuse mirrored details and reserve the last font slots.
                for mask in (0,7,56,63):
                    mirror=bytes(indices[k ^ mask] for k in range(64))
                    flip=(32 if mask & 7 else 0) | (64 if mask & 56 else 0)
                    orientations.setdefault(mirror,(idx,flip))
            idx,flip=orientations[indices]
            # Course cards also borrow the same 28 sign and 35 scenery slots
            # as the animated title and its round menu. Never touch tile 156.
            if idx < 128+FONT_START: layout.append(idx & 127)
            else: layout.append(idx-FONT_START+int(idx>=128+FONT_START+28))
            attrs.append(p+flip+(8 if idx>=128 else 0))
    return out,b''.join(patterns)+bytes(layout)+bytes(attrs),len(patterns),[
        sum(round(v*31/255)<<(5*k) for k,v in enumerate(color)) for group in rgb for color in group]

def generate():
    banks=[bytearray()]
    records=[]
    colors=[]
    for n in range(len(SCREENS)+2):
        image,blob,count,pal=compile_page(n)
        if pal not in colors: colors.append(pal)
        if len(banks[-1])+len(blob)>16384: banks.append(bytearray())
        records.append((len(banks)-1,len(banks[-1]),count,colors.index(pal)))
        banks[-1].extend(blob)
    print('Unique tile counts', [row[2] for row in records])
    assert max(row[2] for row in records[:2])<=128+FONT_START+63
    assert max(row[2] for row in records[2:])<=128+FONT_START
    header='// Generated by design/build_v2_menus.py.\n'
    inc=header
    for i,data in enumerate(banks):
        name=f'tour_art_{i}'
        inc+=f'BANKREF_EXTERN({name})\nextern const uint8_t {name}[];\n'
        rows=',\n'.join('    '+', '.join(map(str,data[j:j+20])) for j in range(0,len(data),20))
        (STATES / f'{name}.c').write_text(header+'#pragma bank 255\n#include <gb/gb.h>\n'+
            f'BANKREF({name})\nconst uint8_t {name}[] = {{\n{rows}\n}};\n')
    inc+='static const uint16_t menu_colors[][32] = {\n'
    for pal in colors: inc+='    {'+', '.join(map(str,pal))+'},\n'
    inc+='};\nstatic const menu_page_t pages[] = {\n'
    for bank,offset,count,p in records:
        inc+=f'    {{tour_art_{bank} + {offset}, BANK(tour_art_{bank}), {count}, {p}}},\n'
    inc+='};\n'+f'#define FONT_START {FONT_START}\nstatic const uint8_t glyphs[] = {{\n'
    for ch in GLYPHS:
        tile=Image.new('L',(8,8),0)
        d=ImageDraw.Draw(tile)
        if ch=='*':
            d.ellipse((0,0,6,6),3)
            d.line((1,5,4,5),1)
            d.point((5,4),1)
            d.line((1,2,2,1),2)
        else: label(d,(1,0),ch,3,False)
        inc+='    '+', '.join(map(str,encoded(tile.tobytes())))+',\n'
    (STATES/'v2_menu_art.inc').write_text(inc+'};\n')

if __name__=='__main__': generate()
