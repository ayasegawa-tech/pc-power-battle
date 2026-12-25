import numpy as np
import cv2

size = 400
new_pattern = np.zeros([size,size])
pos = np.array([size/2,size/2])

length = 97164
for i in range(length):
    arg = i * (length - i) * 0.001
    pos += np.array([np.cos(arg),np.sin(arg)])
    new_pattern[int(pos[0]) % size][int(pos[1]) % size] = 255 * i / length

cv2.imwrite("97164.png", new_pattern.astype(np.uint8))
