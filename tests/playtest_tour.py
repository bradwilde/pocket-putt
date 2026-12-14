"""Four-player match play, three-player restart/quit and a cold SRAM reload."""
from io import BytesIO
from pathlib import Path
import struct
import sys
from pyboy import PyBoy
from front_nine_routes import QUICK_ROUTES, PAR_ROUTES
from round_start import choose_round

ROOT = Path(__file__).resolve().parents[1]


def playtest(cart):
    def boot(data):
        g = PyBoy(str(cart), window="null", ram_file=BytesIO(data))
        g.set_emulation_speed(0)
        g.tick(180)
        return g

    def tap(key, held=3, settle=22):
        game.button(key, delay=held)
        game.tick(held + settle)

    def ball():
        sp = game.get_sprite(0)
        if sp.on_screen:
            return sp.x+3, sp.y+8+game.memory[0xff42]

    def mill_blades_visible():
        # Millpond's Challenge obstacle uses sprite tiles 8–55.
        sprites = (game.get_sprite(i) for i in range(18))
        return any(sprite.on_screen and 8 <= sprite.tile_identifier < 56 for sprite in sprites)

    def row(x, y, word):
        expected = ["0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-+ ".index(c) for c in word]
        addr = 0x9800 + y*32+x
        assert game.memory[0, addr:addr+len(word)] == expected, (x, y, word)

    def setup(keys):
        for key in keys.split():
            tap(key)

    def play(route, turn):
        change, power = route[turn]
        for _ in range(abs(change)):
            tap("right" if change > 0 else "left", 2, 5)
        tap("a", power, 265)
        if turn == len(route)-1:
            assert not ball(), (h, p, turn, ball())
            if h != 8 or p != 2:
                tap("a", settle=175)
        else:
            assert ball()

    ram = bytearray(32768)
    bank = 3*8192
    # One Classic and one Challenge record with different scores and initials.
    for offset, version, score, name in ((0x200,5,39,b"OLD"),(0x600,11,48,b"NEW")):
        ram[bank+offset:bank+offset+31] = bytes([0xc5,version,1])+struct.pack("<H3s",score,name)+bytes(20)+name
    game = boot(ram)
    try:
        setup("start select down right start a a")
        addr = 0x9800 + 32*7 + 16
        assert game.memory[0, addr:addr+2] == [107,113], "Classic should rank first in All"
        assert game.memory[0, addr+64:addr+66] == [108,112], "Missing Challenge score in All"
        tap("right")
        assert game.memory[0, addr:addr+2] == [107,113], "Classic filter"
        assert game.memory[0, addr+65] == 140, "Extra score on the Classic board"
        # Tee off from the opposite filter, then return to the same preview
        # to continue setting up the three-player round.
        preview = BytesIO()
        game.save_state(preview)
        tap("a", settle=150)
        assert ball() == (69,129) and mill_blades_visible(), "Classic filter changed Challenge rules"
        preview.seek(0)
        game.load_state(preview)
        setup("b b select down right up right right start a a")
        assert game.memory[0, addr+64:addr+66] == [108,112], "Filter persisted across visits"
        tap("left")
        assert game.memory[0, addr:addr+2] == [108,112], "Challenge filter"
        assert game.memory[0, addr+65] == 140, "Extra score on the Challenge board"
        tap("a",settle=140)
        assert not mill_blades_visible(), "Challenge filter changed Classic rules"
        tee = (69,129)
        badges = set()
        for _ in range(3):
            assert ball() == tee
            badges.add(game.screen.image.crop((96,0,131,8)).tobytes())
            tap("a",settle=120)
        assert len(badges) == 3 and ball() != tee
        old = ball()
        setup("start down a b b")
        game.tick(40)
        assert ball() == old
        setup("start down a right")
        tap("a",settle=175)
        assert ball() == tee
        setup("start up a right")
        tap("a",settle=175)
        setup("b select right down right start")
        choose_round(game)
        game.tick(150)
        assert ball() == tee
        # CAT takes the first hole outright and loses on total strokes.
        # Ties on every other hole must leave CAT ahead in match play.
        expected = [0]*4
        for h in range(9):
            routes = [PAR_ROUTES[0] if h==0 and p!=2 else PAR_ROUTES[h] if h and p==2
                      else QUICK_ROUTES[h] for p in range(4)]
            for turn in range(max(map(len,routes))):
                for p, route in enumerate(routes):
                    if turn < len(route):
                        play(route,turn)
                        expected[p]+=1
        assert expected[2]>expected[0]
        row(6,6,"CAT")
        row(10,6,"WINS")
        for i,p in enumerate((2,0,1,3)):
            y=8+2*i
            row(1,y,"2" if i else "1")
            row(5,y,("ACE","BEE","CAT","DOC")[p])
            row(11,y,"0" if i else "1")
            row(17,y,str(expected[p]))
        saved = BytesIO()
        game.stop(save=True,ram_file=saved)
        game = None
        data = saved.getvalue()
        assert data[bank+0x200:bank+0x500] == ram[bank+0x200:bank+0x500]
        assert data[bank+0x600:bank+0x900] == ram[bank+0x600:bank+0x900]
        game = boot(data)
        setup("start start")
        for y,n in [(5,4),(6,36),(7,sum(expected)),(14,1)]:
            digits = [110+int(c) for c in str(n)]
            end = 0x9800+32*y+18
            assert game.memory[0,end-len(digits):end] == digits, (y,n)
    finally:
        if game:
            game.stop(save=False)


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT / "build/PocketPutt.gbc")
    print("Passed filter-independent tee off, three-player quit/restart, four-player match win and career reload.")
