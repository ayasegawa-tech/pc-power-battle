import math
from pathlib import Path

import cv2
import numpy as np

WIDTH, HEIGHT = 3200, 3200
BLACK, WHITE = 0, 255
SHIFT = 8
LINE_WIDTH = 4

def fixed(points):
    return np.rint(np.asarray(points) * (1 << SHIFT)).astype(np.int32)

def lines(canvas, points, closed=False):
    cv2.polylines(canvas, [fixed(points)], closed, BLACK, round(LINE_WIDTH), cv2.LINE_8, SHIFT)

def circle(canvas, center, radius):
    center = tuple(map(int, fixed(center)))
    radius = round(radius * (1 << SHIFT))
    cv2.circle(canvas, center, radius, BLACK, round(LINE_WIDTH), cv2.LINE_8, SHIFT)

def draw(canvas):
    canvas.fill(WHITE)
    triangle1 = 100
    triangle2 = (math.sqrt(5) - 1) / 2 * triangle1
    triangle3 = triangle1 + triangle2
    offset1 = math.sqrt(3) * triangle1
    offset3 = math.sqrt(3) * (2 * triangle1 + triangle2)
    r1 = offset1 / 3
    r2 = r1 / 2
    for i in range(100):
        for j in range(i % 2, 100, 2):
            x0 = i * triangle3
            y0 = j * offset3

            # large triangle
            lines(canvas, [(x0 - triangle3, y0), (x0 + triangle3, y0), (x0, y0 + offset3)], closed=True)

            # sine wave
            xs = range(int(x0 - triangle3), int(x0 + triangle3))
            sign = 1 if i % 4 == 0 else -1
            for frequency, phase, amplitude in [ (1, 0, -r2),(3 / 4, math.pi / 2, sign * r2) ]:
                points = [(x, y0 + amplitude * math.sin(math.tau * (x - x0) / triangle3 * frequency + phase)) for x in xs]
                lines(canvas, points)

            # triangles and circles
            for t in (-1, 1):
                for size, top in [(triangle1, 0), (triangle2, offset1)]:
                    bottom = top + math.sqrt(3) * size
                    lines(canvas, [ (x0, y0 + t * top),(x0 - size, y0 + t * bottom),(x0 + size, y0 + t * bottom)], closed=True,)
                center = (x0, y0 + t * 2 * r1)
                cx, cy = center
                for radius in (r1, r2):
                    circle(canvas, center, radius)

                lines(canvas, [(x0, y0), center])
                for s in (1, -1):
                    tip = (cx + s * math.sqrt(3) / 2 * r2, cy + t * r2 / 2)
                    lines(canvas, [center, tip])
                lines(canvas, [(cx, cy + t * r2), (cx, cy + t * r1)])

def main():
    canvas = np.full((HEIGHT, WIDTH), WHITE, dtype=np.uint8)
    draw(canvas)
    canvas = cv2.resize(canvas, (WIDTH, HEIGHT), interpolation=cv2.INTER_NEAREST)
    output = Path(__file__).resolve().parent / "output"
    output.mkdir(exist_ok=True)
    path = output / "sketch.png"
    if not cv2.imwrite(str(path), canvas):
        raise OSError(f"画像を保存できませんでした: {path}")

    cv2.imshow("polyrhythm", canvas)
    try:
        while cv2.getWindowProperty("polyrhythm", cv2.WND_PROP_VISIBLE) >= 1:
            cv2.waitKey(100)
    finally:
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
