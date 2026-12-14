"""Play Challenge with two to four people and check every participant's card."""
from io import BytesIO
from pathlib import Path
from struct import unpack_from
import sys

from pyboy import PyBoy

from pelican_routes import CHALLENGE_ROUTES as BAY
from playtest_challenge import CHALLENGE_ROUTES
from round_start import choose_round

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "design"))
from championship import HOLES as FRONT
from back_nine import HOLES as BACK
from magnolia import HOLES as NATIONAL
from pelican import HOLES as COAST

PODIUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-+ "
MENU = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-./<>:*"


def play(cart, course, count, match, mode=2):
    ram = BytesIO(bytes(32768))
    game = PyBoy(str(cart), window="null", ram_file=ram)
    game.set_emulation_speed(0)
    holes = (FRONT + BACK, NATIONAL, COAST)[course]
    routes = BAY if course == 2 else CHALLENGE_ROUTES[2*course] + CHALLENGE_ROUTES[2*course+1]
    first, stop = ((0, 9), (9, 18), (0, 18))[mode]
    case = (course, count, "match" if match else "stroke", mode)
    names = ("BCE", "BEE", "CAT", "DOC")[:count]
    badges = {}
    cards = [[len(route) for route in routes[first:stop]] for _ in names]
    for card in cards[:-1]:
        card[0] += 1
    if mode == 0 and match:
        # Last player wins two holes but takes more shots overall. A stroke
        # play ranking accidentally used in Match would reverse the result.
        cards[-1][1] += 3
        for card in cards[:-1]:
            card[2] += 1

    def tap(key, held=3, settle=26):
        game.button(key, delay=held)
        game.tick(held+settle)

    def press(keys):
        for key in keys.split():
            tap(key)

    def ball():
        sp = game.get_sprite(0)
        # A hazard can take OAM slot zero after the ball is hidden.
        if sp.on_screen and sp.tile_identifier == 0:
            return sp.x+3, sp.y+8+game.memory[0xff42]

    def label(x, y, word, menu=False):
        addr = 0x9800 + y*32 + x
        ids = game.memory[0, addr:addr+len(word)]
        wanted = [83+MENU.index(c) if menu else PODIUM.index(c) for c in word]
        assert ids == wanted, (case, x, y, word, ids)

    def number(right, y, n, menu=False):
        label(right+1-len(str(n)), y, str(n), menu)

    def hazard_positions():
        return {(s.x, s.y+game.memory[0xff42]) for s in (game.get_sprite(i) for i in range(18))
                if s.on_screen and 8 <= s.tile_identifier < 56}

    def check_ribbon():
        # With ten objects per scanline, a hazard drawn ahead of the ribbon
        # can erase the last three letters even when all tiles exist in VRAM.
        visible = [s for s in (game.get_sprite(i) for i in range(40)) if s.on_screen]
        ribbon = [s for s in visible if 64 <= s.tile_identifier <= 82]
        assert [s.x for s in ribbon] == list(range(40,120,8)), (case,h,p,"incomplete ribbon")
        for row in range(ribbon[0].y, ribbon[0].y + 16):
            line = [s for s in visible if s.y <= row < s.y+16]
            assert line[:10] == ribbon, (case,h,p,"hazard cut through result ribbon",row)

    def whose_turn(p):
        badge = game.screen.image.crop((96, 0, 131, 8)).tobytes()
        assert badge == badges.setdefault(p, badge), (case, h, p, "wrong player badge")
        assert len(set(badges.values())) == len(badges), (case, h, "duplicate player badge")

    def pause(current, hole, totals, wins):
        before = ball()
        tap("start")
        order = sorted(range(count), key=lambda p: -wins[p] if match else totals[p])
        label(1, 4, "HOLE", True)
        assert len(game.screen.image.crop((40, 32, 48, 40)).getcolors()) == 1
        number(6 if hole < 9 else 7, 4, hole+1, True)
        if match:
            label(9, 4, "SHOTS", True)
            label(15, 4, "WINS", True)
        else:
            label(12, 4, "STROKES", True)
        for rank, p in enumerate(order):
            y = 6 + (2 if count == 2 else 1) * rank
            label(5, y, names[p], True)
            number(13 if match else 18, y, totals[p], True)
            if match:
                number(18, y, wins[p], True)
            if p == current:
                label(1, y, ">", True)
        tap("b", settle=70)
        assert ball() == before, (case, hole, "pause changed lie")
        whose_turn(current)

    try:
        game.tick(180)
        press("start select " + "right "*(count-1) + "down " + ("right " if match else "") +
              "down right down right " + "down "*count + "up start")
        press("right "*course)
        choose_round(game, round_index=mode)
        game.tick(150)
        totals = [0]*count
        wins = [0]*count
        for h in range(first, stop):
            assert ball() == holes[h].tee, (case, h, "wrong tee", ball())
            if h in (first, first+1, stop-1):
                pause(0, h, totals, wins)
            # Time the two opening lines that depend on a rotor's phase.
            if course == 0 and h == 11:
                game.tick(4)
            if course == 1 and h == 4:
                game.tick(12)
            route = routes[h]
            hazards = set()
            extra = [card[h-first]-len(route) for card in cards]
            turns = [(turn-extra[p], p) for turn in range(len(route)+max(extra))
                     for p in range(count) if turn-extra[p] < len(route)]
            for i, (j, p) in enumerate(turns):
                whose_turn(p)
                if extra[p] and -extra[p] < j <= 0:
                    tap("b", settle=45)
                if j < 0:
                    # The extra shot is banked against this player only.
                    tap("a", 3, 160)
                    totals[p] += 1
                    if p == 0:
                        pause(1, h, totals, wins)
                    continue
                if not j:
                    assert ball() == holes[h].tee, (case, h, j, p, ball())
                offset = game.memory[0xff42]
                now = hazard_positions()
                assert all(pos in now for pos in hazards if 16 <= pos[1]-offset <= 127), (
                    case, h, p, "hazard lost after handoff")
                hazards.update(now)
                clicks, held, delay = route[j]
                if delay:
                    game.tick(delay)
                for _ in range(abs(clicks)):
                    tap("right" if clicks > 0 else "left", 2, 4)
                tap("a", held, 230)
                totals[p] += 1
                sink = j == len(route)-1
                assert (ball() is None) == sink, (case, h, j, p, "bad handoff", ball())
                if sink and (h != stop-1 or i != len(turns)-1):
                    check_ribbon()
                    tap("a", settle=170)
            if extra.count(min(extra)) == 1:
                wins[extra.index(min(extra))] += 1
        game.tick(180)
        order = [count-1, *range(count-1)]
        assert totals == list(map(sum, cards))
        label(6, 6, names[-1])
        label(10, 6, "WINS")
        for rank, p in enumerate(order):
            y = (9+4*rank if count == 2 else 8+(3 if count == 3 else 2)*rank)
            number(1, y, 2 if rank else 1)
            label(5, y, names[p])
            number(11, y, wins[p])
            number(18, y, totals[p])
        for p in order:
            tap("right")
            label(3, 2, names[p])
            number(8, 2, p+1)
            for side in range(first, stop, 9):
                if side > first:
                    tap("down")
                label(11, 2, "BACK 9" if side else "FRONT 9")
                scores = cards[p][side-first:side-first+9]
                for i, strokes in enumerate(scores):
                    number(2, 4+i, side+i+1)
                    number(5, 4+i, holes[side+i].par)
                    number(10, 4+i, strokes)
                number(10, 14, sum(scores))
                number(10, 15, totals[p])
                if side > first:
                    tap("up")
        press("b left")
        label(3, 2, names[order[-1]])
        tap("b")
        tap("b", settle=160)
        assert not game.memory[0xff40] & 0x20 or game.memory[0xff4a] >= 144
        press("a a")
        game.tick(155)
        assert ball() == holes[first].tee
        whose_turn(0)
        pause(0, first, [0]*count, [0]*count)
    finally:
        ram.seek(0)
        game.stop(save=True, ram_file=ram)

    bank = ram.getvalue()[3*8192:]
    assert not any(bank[0x200:0x500] + bank[0x600:0xc00]), "Changed solo records"
    stats = unpack_from("<16H", bank, 0xc00+41+3)
    assert stats[:3] == (count, count*(stop-first), sum(totals)), (case, stats)
    assert stats[6] == 1 and not any(stats[7:]), (case, "wins or Classic bests", stats)
    # Reload after the group started another game. Only the completed round
    # belongs in the history, with the original tee order and match totals.
    ram.seek(0)
    game = PyBoy(str(cart), window="null", ram_file=ram)
    game.set_emulation_speed(0)
    try:
        game.tick(180)
        press("start start left")
        label(10, 6, "CHALLENGE", True)
        label(1, 7, "MATCH PLAY" if match else "STROKE PLAY", True)
        label(15, 15, "1/1", True)
        for p, name in enumerate(names):
            label(2, 10 + p, name, True)
            number(13 if match else 18, 10 + p, totals[p], True)
            if match:
                number(18, 10 + p, wins[p], True)
        press("left")
        number(17, 5 + 4 * course + mode, min(totals), True)
    finally:
        game.stop(save=False)
    print("Verified group Challenge", case, totals, flush=True)


if __name__ == "__main__":
    cart = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT / "build/PocketPutt.gbc"
    for case in ((0, 2, True), (1, 3, False), (2, 4, True), (2, 3, False, 1), (2, 2, True, 0)):
        play(cart, *case)
