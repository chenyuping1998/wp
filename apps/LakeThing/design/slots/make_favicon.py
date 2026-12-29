"""The tab's icon: the part board (a honey-coloured cabinet door) on the dark of the cabinet.

180 px is the finished drawing itself; 32 px is the same door drawn again on whole pixels, because the drawing shrunk that far is a beige smudge.
    python3 design/slots/make_favicon.py        # writes static/favicon-32.png and static/favicon-180.png
"""
from pathlib import Path
from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[2]
INK, FRAME, PANEL, EDGE = (43, 27, 32), (246, 208, 146), (222, 160, 88), (190, 130, 58)
HINGE, HINGE_DARK, KNOB = (232, 88, 63), (182, 52, 36), (123, 53, 31)


def small() -> Image.Image:
	im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
	d = ImageDraw.Draw(im)
	d.rounded_rectangle((0, 0, 31, 31), 6, fill=INK)
	d.rectangle((6, 3, 26, 28), fill=FRAME)
	d.rectangle((6, 27, 26, 28), fill=EDGE)
	d.rectangle((10, 7, 22, 22), fill=PANEL)
	d.rectangle((10, 7, 22, 7), fill=EDGE)
	for y in (6, 20):
		d.rectangle((3, y, 9, y + 4), fill=HINGE)
		d.rectangle((3, y + 4, 9, y + 4), fill=HINGE_DARK)
		d.rectangle((6, y - 1, 6, y + 5), fill=HINGE_DARK)
	d.rectangle((23, 14, 25, 17), fill=KNOB)
	return im


def large() -> Image.Image:
	door = Image.open(APP / 'static/assets/sprites/lake/symbols/b.webp').convert('RGBA')
	door = door.crop(door.getbbox())
	k = 146 / max(door.size)
	door = door.resize((round(door.width * k), round(door.height * k)), Image.LANCZOS)
	im = Image.new('RGBA', (180, 180), INK + (255,))
	# the hinges stand out of the door: the board itself is in the middle, not the whole drawing
	im.alpha_composite(door, ((180 - door.width) // 2 - 4, (180 - door.height) // 2))
	return im.convert('RGB')


small().save(APP / 'static/favicon-32.png', optimize=True)
large().save(APP / 'static/favicon-180.png', optimize=True)
