"""Check the rendered terrain, book, held controls and scoring in both alternate lights."""
from io import BytesIO
from pathlib import Path
import sys
from pyboy import PyBoy

from course_view import check_view
from round_start import choose_round
from playtest_book import assert_book_page
from playtest_endurance import COURSES
from front_nine_routes import QUICK_ROUTES as FRONT
from back_nine_routes import QUICK_ROUTES as BACK
from magnolia_routes import QUICK_ROUTES as MAGNOLIA
from pelican_routes import QUICK_ROUTES as BAY

ROUTES = (FRONT + BACK, MAGNOLIA, BAY)


def run(rom, course, light):
    g = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)))
    g.set_emulation_speed(0)

    def tap(key, duration=3, settle=30):
        g.button(key, delay=duration)
        g.tick(duration+settle)

    def ball():
        s = g.get_sprite(0)
        if s.on_screen:
            return s.x+3, s.y+8+g.memory[0xff42]

    def verify(hole):
        assert ball()==hole.tee, (hole.slug, light, "lie", ball())
        assert g.memory[0xff4a]==0 and g.memory[0xff40]&32, (hole.slug, "HUD")
        check_view(g,hole.slug,night=light==2)

    try:
        g.tick(180)
        for key in ("start","start","a","down","down","right" if light==1 else "left","b","b"):
            tap(key)
        if course != 0:
            tap("right" if course==1 else "left")
        choose_round(g,round_index=2)
        g.tick(150)
        for i,(hole,route) in enumerate(zip(COURSES[course],ROUTES[course],strict=True)):
            verify(hole)
            hud = g.screen.image.crop((0,0,160,16))
            g.button_press("up")
            g.tick(110)
            check_view(g,hole.slug,night=light==2)
            tap("select",settle=40)
            assert_book_page(g,i+1,course)
            # Held close buttons must be consumed without charging, re-teeing
            # or immediately entering another screen.
            tap(("b","a","select","start")[i%4],33,60)
            check_view(g,hole.slug,night=light==2)
            g.button_release("up")
            g.tick(90)
            verify(hole)
            g.button_press("down")
            g.tick(35)
            tap("start")
            tap(("a","b","start")[i%3],24,65)
            g.button_release("down")
            g.tick(60)
            verify(hole)
            assert hud == g.screen.image.crop((0,0,160,16)), (hole.slug,"HUD after resume")
            for j,(turn,charge) in enumerate(route):
                for _ in range(abs(turn)):
                    tap("right" if turn>0 else "left",2,6)
                tap("a",charge,200)
                assert (ball() is None)==(j+1==len(route)), (hole.slug,j,turn,charge,ball())
            if i<17:
                tap("a",settle=170)
        g.tick(160)
        start=0x9800+15*32+16
        assert g.memory[0,start:start+2]==[64+int(d) for d in str(sum(map(len,ROUTES[course])))],(course,light,"card")
        print(("Park","Magnolia","Pelican Bay")[course],("day","sunset","night")[light],
              "all 18 greens, book, pause and score passed",flush=True)
    finally:
        g.stop(save=False)


if __name__=="__main__":
    rom=Path(sys.argv[1]) if len(sys.argv)>1 else Path("build/PocketPutt.gbc")
    for light in (2,1):
        for course in range(3):
            run(rom,course,light)
