"""Read-only coordinate check. Does not move the cursor or post messages."""
from src import constants
from src.window import start, target


def run_tests():
    start()
    for name in ('MAKE_BUTTON', 'MAKE_ALL_BUTTON', 'REPAIR_TAB', 'REPAIR_ALL_BUTTON',
                 'BROWSE_THE_SHOP_RECT', 'QUANTITY_INCREMENT_ARROW'):
        x, y, width, height = getattr(constants, name)
        for px in (x, x + width):
            for py in (y, y + height):
                target().point(px, py)
        print(name, 'corners inside the game window')
    print('Button locations and game input support are unverified.')
