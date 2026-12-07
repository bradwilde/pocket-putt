"""Combine native tee and scout captures to show the full height of each green."""
import sys
from pathlib import Path
from PIL import Image
from pelican import HOLES


def gallery(captures, output):
    # The 16-pixel fixed HUD covers the top of the scouted view. Both
    # pictures overlap in the middle of every hole, well away from the ball.
    width, height = 160, 248
    gap = 6
    bg = "#082f35"
    view = Image.new("RGB", ((width+gap)*6+gap,(height+gap)*3+gap), bg)
    for i,hole in enumerate(HOLES):
        tee,green=[Image.open(captures/f"{name}-{i+1:02}.png").convert("RGB")
                   for name in ("tee","green")]
        assert tee.size == green.size == (width,144)
        top,bottom = (tee,green) if hole.tee[1]<hole.cup[1] else (green,tee)
        splice = min(140, max(16+hole.height-144, hole.height//2))
        x,y = gap+(i%6)*(width+gap),gap+(i//6)*(height+gap)+(height-hole.height)//2
        view.paste(tee.crop((0,0,width,16)),(x,y))
        view.paste(top.crop((0,16,width,splice)), (x,y+16))
        view.paste(bottom.crop((0,144+splice-hole.height,width,144)), (x,y+splice))
    view.resize((2*view.width,2*view.height),Image.Resampling.NEAREST).save(output)


if __name__ == "__main__":
    gallery(Path(sys.argv[1]),Path(sys.argv[2]))
