import cv2
import time

from src.PhantasyIslandPythonRemoteControl.airplane_manager import get_airplane_manager

m = get_airplane_manager()

m.flush()
m.start()
m.flush()

a = m.get_airplane('FH0C:COM3')
m.sleep(1)

a.mode(4)
m.sleep(1)

a.speed(70)
m.sleep(1)

a.takeoff(100)
m.sleep(3)

img_d = a.get_camera_front_depth_img()
if img_d is not None:
    cv2.imshow('depth_f', img_d)
    cv2.imwrite(f'depth_f-{int(time.time())}.png', img_d)
    cv2.waitKey(0)
    pass

img_c = a.get_camera_front_img()
if img_c is not None:
    cv2.imshow('depth_c', img_c)
    cv2.imwrite(f'depth_c-{int(time.time())}.png', img_c)
    cv2.waitKey(0)
    pass

a.land()
m.sleep(3)
