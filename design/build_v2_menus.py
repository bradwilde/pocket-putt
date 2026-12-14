"""Draw the Pocket Putt postcards and clubhouse screens in native CGB tiles."""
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
    ('CLASSIC BESTS', '< > PAGE   A SETTINGS   B BACK', 'cup'),
    ('SETTINGS', '< > CHANGE      B DONE', 'flag'),
    ('PAUSED', 'A CHOOSE     B RESUME', 'flag'),
    ('CONFIRM', 'A CONFIRM     B CANCEL', 'flag'),
    ('CHALLENGE BESTS', '< > PAGE   A SETTINGS   B BACK', 'cup'),
    ('RECENT ROUNDS', '< > PAGE   A SETTINGS   B BACK', 'cup'),
)

MEDALS = ('FINISH A ROUND', 'BREAK PAR', 'HOLE IN ONE', 'MAGNOLIA 18 <PAR',
          'PARK + MAGNOLIA', 'WIN MULTIPLAYER', 'ALL THREE 18S')
TROPHY_PAGE = 3 + next(i for i, screen in enumerate(SCREENS) if screen[0]=='TROPHIES')
PAUSE_PAGE = 3 + next(i for i, screen in enumerate(SCREENS) if screen[0]=='PAUSED')
PAUSE_ACTIONS = ('RESUME', 'RESTART ROUND', 'SETTINGS', 'QUIT ROUND')
COURSE_BANDS = (('POCKET PARK', '#a3e295'), ('MAGNOLIA NATIONAL', '#ffabc0'),
                ('PELICAN BAY', '#72dbea'))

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

def bay_card():
    # Trade winds, a striped harbor light and the last two boats coming in.
    im=Image.new('RGB',(160,64),S)
    d=ImageDraw.Draw(im)
    rng=Random(42)
    for x,y in [(7,9),(66,11),(135,5),(155,14)]:
        for dx,r in [(-7,3),(-2,5),(4,4),(9,2)]:
            d.ellipse((x+dx-r,y-r,x+dx+r,y+1),C)
        d.line((x-14,y+1,x+14,y+1),C)
    d.ellipse((82,4,95,17),C)
    for x,y in [(46,7),(53,4),(74,18)]:
        d.line((x-3,y-1,x-2,y-1,x,y+1,x+2,y-1,x+3,y-1),D)
    d.polygon([(0,25),(23,21),(38,25),(57,23),(74,27),(101,20),
               (121,23),(151,18),(159,22),(159,31),(0,31)],T)
    d.rectangle((0,28,159,63),W)
    for y in range(29,63,4):
        for x in range(-6,161,16):
            u=x+((y*3)%13)
            d.line((u,y,u+8,y,u+9,y-1,u+13,y-1),S)
    for j in range(11):
        x=89+rng.randrange(-9,8)
        d.line((x,29+j*2,x+rng.randrange(2,8),29+j*2),B)
    # Headland has a deep undercut and a foamy shoreline.
    d.polygon([(82,36),(99,29),(122,25),(145,23),(159,24),(160,40),(138,39),(112,36)],D)
    d.line((81,36,117,37,132,40,159,41),B,2)
    d.polygon([(87,32),(103,26),(120,25),(143,20),(159,19),(159,32)],M)
    d.rectangle((120,22,139,29),C,D)
    d.polygon([(117,23),(124,17),(136,17),(143,23)],R,D)
    for x in (126,133): d.rectangle((x,25,x+2,29),D)
    d.polygon([(103,31),(108,10),(116,10),(121,31)],C,D)
    for y in (14,22):
        w=(y-6)//4+2
        d.polygon([(112-w,y),(112+w,y),(113+w,y+3),(111-w,y+3)],R)
    d.rectangle((110,27,113,31),D)
    d.rectangle((108,6,116,10),G,D)
    d.line((112,6,112,10),D)
    d.rectangle((106,10,118,11),D)
    d.polygon([(106,5),(112,1),(118,5)],R,D)
    for x,y,h in [(59,39,15),(81,32,8)]:
        d.line((x,y,x,y-h),D)
        d.polygon([(x-1,y-h+1),(x-h//2,y-3),(x-1,y-3)],C)
        d.polygon([(x+2,y-h+4),(x+2,y-3),(x+h//3,y-3)],C)
        d.polygon([(x-h//2-1,y-2),(x+h//2,y-2),(x+h//2-3,y),(x-h//2+2,y)],D)
        d.line((x-h//2,y+1,x+h//2,y+1),B)
    d.polygon([(0,38),(21,38),(40,45),(53,52),(81,55),(117,53),(159,45),(159,64),(0,64)],C)
    d.polygon([(0,39),(24,41),(46,51),(61,55),(101,57),(138,52),(159,47),(159,64),(0,64)],G)
    for x,y in [(35,51),(39,53),(71,59),(98,60),(119,56),(126,55)]:
        d.line((x,y,x+3,y),C)
    def palm(x,y,h,side):
        a,b=x+side*h//4,y-h
        d.line((x,y,x+side*2,y-h//2,a,b),D,4)
        d.line((x+1,y,x+side*2+1,y-h//2,a+1,b),G)
        for u,v in [(-19,4),(-13,-8),(-7,12),(6,-9),(17,-5),(21,7),(10,12)]:
            s=h/33; ax,ay=a+round(u*s),b+round(v*s)
            m=(ax+a)//2
            d.polygon([(a,b),(m,min(b,ay)-4),(ax,ay),(m,min(ay,b)+1)],D)
            d.line((a,b,m,min(ay,b)-3,ax,ay),M)
        d.ellipse((a-3,b,a+2,b+4),D)
    palm(12,48,33,1)
    palm(28,47,22,-1)
    palm(151,54,27,-1)
    for x in list(range(-3,53,5))+list(range(116,168,5)):
        y=62-min(x,160-x)*-1//5-rng.randint(0,5)-10
        d.ellipse((x-7,y,x+7,y+12),M,D)
        d.ellipse((x-5,y+3,x+6,y+14),D)
        if x%3==0: d.ellipse((x,y+4,x+2,y+6),R)
    return im


def page(index):
    im=Image.new('RGB',(160,144),D)
    d=ImageDraw.Draw(im)
    if index<3:
        center(d,4,'CHOOSE COURSE',C,False,80,7)
        for x in (8,132):
            d.line((x,7,x+19,7),T)
            d.line((x,8,x+19,8),T)
        im.paste(bay_card() if index==2 else scenic(index),(0,16))
        d.rectangle((0,80,159,97),fill=G)
        center(d,84,('POCKET PARK','MAGNOLIA NATIONAL','PELICAN BAY')[index],D,False,80,7)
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
    title,helptext,icon = SCREENS[index-3]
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
    if title=='PAUSED':
        # With a 12px pitch no tile row contains two actions. The menu
        # swaps just the ink of the old and new rows when the cursor moves.
        d.line((8,81,151,81),T)
        d.line((16,81,143,81),G)
        for i,action in enumerate(PAUSE_ACTIONS):
            y=84+12*i
            d.rectangle((16,y,143,y+7),T)
            center(d,y,action,C,False,80,8)
    if title=='SETTINGS':
        d.line((8,99,151,99),T)
        center(d,109,'SAVES ON EXIT',G,True,80,6)
    if title=='CLUBHOUSE':
        for y in (71,107): d.line((16,y,143,y),T)
    if title=='TROPHIES':
        # Every other label straddles two tile rows. Each medal owns one
        # palette, so the game can fill in a check when a medal is won.
        for i,name in enumerate(MEDALS):
            y=40+12*i
            d.ellipse((9,y,15,y+6),G,T)
            d.line((10,y+3,11,y+4,12,y+4,14,y+2),D)
            label(d,(25,y),name,C,False,8)
    if title.endswith(' BESTS'):
        for i,(name,color) in enumerate(COURSE_BANDS):
            y=32+i*32
            # Leave a dark scanline above the first score row.
            d.rectangle((8,y,151,y+6),color)
            center(d,y,name,D,True,80,7)
    if title=='RECENT ROUNDS':
        for y in (67,115):
            d.line((8,y,151,y),T)
        for x,top,tip in ((18,126,121), (28,121,126)):
            d.line((x,top,x,tip),G)
            stem = tip + (2 if tip < top else -2)
            d.line((x-2,stem,x,tip,x+2,stem),G)
        label(d,(38,121),'ROUND',C,True,6)
    d.line((4,129,155,129),T)
    center(d,134,helptext,C,True)
    if title.endswith(' BESTS'):
        return im, BASE + [[D,T,C,color] for _,color in COURSE_BANDS] + [BALLS[0]]
    if title=='RECENT ROUNDS':
        # The live course name sits on its matching Bests band color.
        return im, BASE + [[color,T,C,D] for _,color in COURSE_BANDS] + [BALLS[0]]
    if title=='TROPHIES':
        return im, [BASE[0]] + [[D,T,D,C]]*len(MEDALS)
    if title=='PAUSED':
        return im, [BASE[0], [D,G,T,D], BASE[2], [D,D,T,C]] + BALLS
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
            if n==TROPHY_PAGE and 8<=x<152 and 40<=y<120:
                # The source uses palette zero as an ink mask. Both halves
                # of each 12px-spaced label must share its status palette.
                assert p==0
                p=1+(y-40+4)//12
            action = n==PAUSE_PAGE and 16<=x<144 and 80<=y<128
            if action:
                assert p==0
                p=3
            for j,c in enumerate(indices): out.putpixel((x+j%8,y+j//8),rgb[p][c])
            if indices not in orientations:
                idx = patterns.setdefault(encoded(indices), len(patterns))
                # Reuse mirrored details and reserve the last font slots.
                for mask in (0,7,56,63):
                    mirror=bytes(indices[k ^ mask] for k in range(64))
                    flip=(32 if mask & 7 else 0) | (64 if mask & 56 else 0)
                    orientations.setdefault(mirror,(idx,flip))
            idx,flip=orientations[indices]
            if action:
                # Runtime changes only the palette bits with fill_bkg_rect.
                # Keep these tiles unflipped and in background bank zero.
                idx,flip=patterns.setdefault(encoded(indices),len(patterns)),0
                assert idx<128
            # Course cards also borrow the same 28 sign and 35 scenery slots
            # as the animated title and its round menu. Never touch tile 156.
            if idx < 128+FONT_START: layout.append(idx & 127)
            else: layout.append(idx-FONT_START+int(idx>=128+FONT_START+28))
            attrs.append(p+flip+(8 if idx>=128 else 0))
    return out,b''.join(patterns)+bytes(layout)+bytes(attrs),len(patterns),[
        sum(round(v*31/255)<<(5*k) for k,v in enumerate(color)) for group in rgb for color in group]

def choice_art():
    # Pack the choices independently of the general 8px grid so even
    # LIGHTING and CHALLENGE leave clear space around the arrows.
    patterns, rows, offsets = {}, [], []
    for key,values in (('PLAYERS','1 2 3 4'), ('FORMAT','SOLO MATCH STROKE'),
                       ('RULES','CLASSIC CHALLENGE'), ('SOUND','OFF ON'),
                       ('INTROS','OFF ON'), ('LIGHTING','DAY SUNSET NIGHT')):
        offsets.append(f'ROW_{key} = {len(rows)}')
        for value in values.split():
            strip=Image.new('L',(144,8),0)
            d=ImageDraw.Draw(strip)
            label(d,(3,0),key,3,False,7 if len(key)>7 else 8)
            center(d,0,value,3,False,103,6 if len(value)>8 else 7)
            if value!='SOLO':
                label(d,(66,0),'<',3,False)
                label(d,(136,0),'>',3,False)
            row=[]
            for x in range(0,144,8):
                tile=encoded(strip.crop((x,0,x+8,8)).tobytes())
                row.append(patterns.setdefault(tile,len(patterns)))
            rows.append(row)
    assert len(patterns)<=FONT_START
    result='enum { ' + ', '.join(offsets) + ' };\n'
    result+='static const uint8_t choice_tiles[] = {\n'
    for tile in patterns:
        result+='    '+', '.join(map(str,tile))+',\n'
    result+='};\nstatic const uint8_t choice_rows[][18] = {\n'
    for row in rows:
        result+='    {'+', '.join(map(str,row))+'},\n'
    return result+'};\n'

def generate():
    banks=[bytearray()]
    records=[]
    colors=[]
    for n in range(len(SCREENS)+3):
        image,blob,count,pal=compile_page(n)
        if pal not in colors: colors.append(pal)
        if len(banks[-1])+len(blob)>16384: banks.append(bytearray())
        records.append((len(banks)-1,len(banks[-1]),count,colors.index(pal)))
        banks[-1].extend(blob)
    print('Unique tile counts', [row[2] for row in records])
    assert max(row[2] for row in records[:3])<=128+FONT_START+63
    assert max(row[2] for row in records[3:])<=128+FONT_START
    # Setup and Settings use bank one's free slots below the shared font.
    assert all(records[i][2]<=128 for i in (3,7))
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
    (STATES/'v2_menu_art.inc').write_text(inc+'};\n'+choice_art())

if __name__=='__main__': generate()
