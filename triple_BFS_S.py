import asyncio
import os
from collections import deque
from typing import Dict, List, Literal, Optional, Tuple, Union

import cv2
import numpy as np
# 引入仿真库
from src.PhantasyIslandPythonRemoteControl import AirplaneController
from src.PhantasyIslandPythonRemoteControl.airplane_manager import get_airplane_manager

# 引入实机库
import uav

Node = Tuple[int, int]
DirName = Literal["up", "right", "down", "left"]
Partition = Tuple[int, int]
myth_points = []
USE_REAL = False


def write_capture(frame: np.ndarray, x: int, y: int) -> None:
    cv2.imwrite(f"imgs/pos{str(x).zfill(3)}{str(y).zfill(3)}.png", frame)


async def photo(x: int, y: int, ac: AirplaneController) -> np.ndarray:
    ac.cap_image(user_receive_callback=lambda img: write_capture(img, x, y))
    await asyncio.sleep(5)
    return cv2.imread(f"imgs/pos{str(x).zfill(3)}{str(y).zfill(3)}.png")


def split_half(gray: np.ndarray, direction: DirName) -> np.ndarray:
    h, w = gray.shape
    if direction == "up":
        return gray[: h // 2, :]
    if direction == "right":
        return gray[:, w // 2:]
    if direction == "down":
        return gray[h // 2:, :]
    return gray[:, : w // 2]


def check_point(image, x, y):
    h, w = image.shape[:2]
    min_h, max_h = int(0.2 * h), int(0.8 * h)
    min_w, max_w = int(0.2 * w), int(0.8 * w)
    img_red = image[min_h:max_h, min_w:max_w, 2]

    _, thresh_red = cv2.threshold(img_red, 240, 255, cv2.THRESH_BINARY)
    _, thresh_green = cv2.threshold(img_red, 100, 255, cv2.THRESH_BINARY_INV)

    red_count = np.count_nonzero(thresh_red == 255)
    green_count = np.count_nonzero(thresh_green == 255)

    if red_count >= 0.36 * w * h * 0.5:
        myth_points.append((int(y / 100 - 1), int(x / 100)))
        return

    if green_count >= 0.36 * w * h * 0.5:
        myth_points.append((int(y / 100 - 1), int(x / 100)))
        return


def check_border(image: np.ndarray, direction: DirName) -> Tuple[bool, Union[np.ndarray, List[int]]]:
    g = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    roi = split_half(g, direction)
    _, inv = cv2.threshold(roi, 50, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(inv, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for ct in contours:
        rect = cv2.minAreaRect(ct)
        rw, rh = rect[1]
        if rh > rw:
            rw, rh = rh, rw
        if (rw > 0.7 * w and rh > 0.05 * h) or (rw > 0.7 * h and rh > 0.05 * w):
            p = np.int32(cv2.boxPoints(rect))
            if direction == "right":
                p[:, 0] += w // 2
            if direction == "down":
                p[:, 1] += h // 2
            return True, p
    return False, [0, 0, 0, 0]


def detect_all(image: np.ndarray, _x: int, _y: int) -> List[bool]:
    ans = [False, False, False, False]
    for i, d in enumerate(["up", "right", "down", "left"]):
        ok, _ = check_border(image, d)  # type: ignore[arg-type]
        ans[i] = ok

    if len(myth_points) < 2:
        check_point(image, _x, _y)
    return ans


def to_xy(node: Node, origin: Tuple[int, int], step: int) -> Tuple[int, int]:
    return origin[0] + node[1] * step, origin[1] + node[0] * step


def split_into_three(cols: int) -> List[Partition]:
    base = cols // 3
    rem = cols % 3
    widths = [base + (1 if i < rem else 0) for i in range(3)]
    cuts: List[Partition] = []
    cur = 0
    for w in widths:
        cuts.append((cur, cur + w))
        cur += w
    return cuts


async def scan_snake_partition(
    drone: AirplaneController,
    r_drone,
    rows: int,
    col_start: int,
    col_end: int,
    origin: Tuple[int, int],
    step: int,
) -> Dict[Node, List[int]]:
    mem: Dict[Node, List[int]] = {}
    if col_start >= col_end:
        return mem

    for r in range(rows):
        if r % 2 == 0:
            seq = range(col_start, col_end)
        else:
            seq = range(col_end - 1, col_start - 1, -1)

        for c in seq:
            node = (r, c)
            x, y = to_xy(node, origin, step)
            drone.goto(x, y, 70)
            if USE_REAL:
                r_drone.goto(x, y, 70)
            await asyncio.sleep(2)
            frame = await photo(x, y, drone)
            mem[node] = [1 if f else 0 for f in detect_all(frame, x, y)]
    return mem


def moves(node: Node, rows: int, cols: int, walls: List[int]) -> List[Node]:
    base = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    out: List[Node] = []
    for i, (dr, dc) in enumerate(base):
        if walls[i] == 1:
            continue
        nr, nc = node[0] + dr, node[1] + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            out.append((nr, nc))
    return out


def bfs(mem: Dict[Node, List[int]], rows: int, cols: int, src: Node, dst: Node) -> Optional[List[Node]]:
    q = deque([src])
    prev: Dict[Node, Optional[Node]] = {src: None}
    while q:
        cur = q.popleft()
        if cur == dst:
            break
        for nxt in moves(cur, rows, cols, mem[cur]):
            if nxt in prev:
                continue
            prev[nxt] = cur
            q.append(nxt)
    if dst not in prev:
        return None
    path: List[Node] = []
    p: Optional[Node] = dst
    while p is not None:
        path.append(p)
        p = prev[p]
    path.reverse()
    return path


async def settle(planes: List[AirplaneController], r_planes) -> None:
    # 1号机降落
    planes[0].goto(150, 850, 70)
    if USE_REAL:
        r_planes[0].goto(150, 850, 70)
    await asyncio.sleep(2)

    planes[0].land()
    if USE_REAL:
        r_planes[0].land()

    # 2号机降落
    planes[1].goto(300, 850, 70)
    if USE_REAL:
        r_planes[1].goto(300, 850, 70)
    await asyncio.sleep(2)

    planes[1].land()
    if USE_REAL:
        r_planes[1].land()

    # 3号机去隐藏点做动作
    # 隐藏点1
    myth_real_pos_1 = to_xy(myth_points[0], (50, 150), 100)
    planes[2].goto(myth_real_pos_1[0], myth_real_pos_1[1], 100)
    if USE_REAL:
        r_planes[2].goto(myth_real_pos_1[0], myth_real_pos_1[1], 100)
    await asyncio.sleep(2)

    planes[2].led(255, 0, 0)
    if USE_REAL:
        r_planes[2].led(255, 0, 0)
    await asyncio.sleep(5)

    planes[2].led(0, 0, 0)
    if USE_REAL:
        r_planes[2].led(0, 0, 0)
    await asyncio.sleep(0.5)

    # 隐藏点2
    myth_real_pos_2 = to_xy(myth_points[1], (50, 150), 100)
    planes[2].goto(myth_real_pos_2[0], myth_real_pos_2[1], 100)
    if USE_REAL:
        r_planes[2].goto(myth_real_pos_2[0], myth_real_pos_2[1], 100)
    await asyncio.sleep(2)

    planes[2].led(255, 0, 0)
    if USE_REAL:
        r_planes[2].led(255, 0, 0)
    await asyncio.sleep(5)

    planes[2].led(0, 0, 0)
    if USE_REAL:
        r_planes[2].led(0, 0, 0)
    await asyncio.sleep(0.5)

    # 3号机降落
    planes[2].goto(450, 850, 70)
    if USE_REAL:
        r_planes[2].goto(450, 850, 70)
    await asyncio.sleep(2)

    planes[2].land()
    if USE_REAL:
        r_planes[2].land()


async def run_main(
    rows: int = 7,
    cols: int = 6,
    *,
    origin_xy: Tuple[int, int] = (50, 150),
    cell_step: int = 100,
    start: Node = (0, 0),
    end: Optional[Node] = None,
) -> None:
    if end is None:
        end = (rows - 1, cols - 1)

    # 仿真飞机链接
    manager = get_airplane_manager()
    manager.flush()
    manager.start()
    manager.flush()

    p1 = manager.get_airplane("FH0C:COM3")
    p2 = manager.get_airplane("FH0C:COM4")
    p3 = manager.get_airplane("FH0C:COM5")
    planes = [p1, p2, p3]

    for p in planes:
        p.use_fast_mode(fast_mode=False, future_mode=False)
    await asyncio.sleep(1)

    # 实机链接
    r1 = None
    r2 = None
    r3 = None

    if USE_REAL:
        rm = uav.get_airplane_manager()

        rm.flush()
        rm.start()
        rm.flush()

        r1 = rm.get_airplane("FH0C:COM3")  # 此处修改实机端口号
        r2 = rm.get_airplane("FH0C:COM4")  # 此处修改实机端口号
        r3 = rm.get_airplane("FH0C:COM5")  # 此处修改实机端口号

        r_planes = [r1, r2, r3]

        for rp in r_planes:
            rp.airplane_mode(1)
        await asyncio.sleep(1)

    r_planes = [r1, r2, r3]

    # 起飞
    for p, r in zip(planes, r_planes):
        p.takeoff(80)
        if USE_REAL:
            r.takeoff(80)
    await asyncio.sleep(2)

    partitions = split_into_three(cols)
    scan_jobs = [
        scan_snake_partition(plane, r_plane, rows, seg[0], seg[1], origin_xy, cell_step)
        for plane, r_plane, seg in zip(planes, r_planes, partitions)
    ]
    part_memories = await asyncio.gather(*scan_jobs)

    mem: Dict[Node, List[int]] = {}
    for part in part_memories:
        mem.update(part)

    if len(mem) != rows * cols:
        print("扫描未覆盖全部格子，当前覆盖:", len(mem), "目标:", rows * cols)
        await settle(planes, r_planes)
        return

    path = bfs(mem, rows, cols, start, end)
    if path is None:
        print("未找到路径")
        await settle(planes, r_planes)
        return

    myth_path_1 = bfs(mem, rows, cols, start, myth_points[0])
    myth_path_2 = bfs(mem, rows, cols, start, myth_points[1])

    with open('路径.txt', 'w') as f:
        f.write('path to end:\n')
        f.write(str([to_xy(it, origin_xy, cell_step) for it in path]))
        f.write("\n\n")

        f.write(f'myth 1: {myth_points[0]}\n')
        f.write('path to myth 1:\n')
        f.write(str([to_xy(it, origin_xy, cell_step) for it in myth_path_1]))
        f.write("\n\n")

        f.write(f'myth 2: {myth_points[0]}\n')
        f.write('path to myth 2:\n')
        f.write(str([to_xy(it, origin_xy, cell_step) for it in myth_path_2]))
        f.write("\n\n")

    await settle(planes, r_planes)


if __name__ == "__main__":
    if not os.path.exists("imgs"):
        os.makedirs("imgs")

    asyncio.run(run_main(rows=7, cols=6, origin_xy=(50, 150), cell_step=100))
