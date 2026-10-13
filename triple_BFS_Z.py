import asyncio
import os
from collections import deque
from typing import Dict, List, Literal, Optional, Tuple, Union

import cv2
import numpy as np
from src.PhantasyIslandPythonRemoteControl import AirplaneController
from src.PhantasyIslandPythonRemoteControl.airplane_manager import get_airplane_manager

Grid = Tuple[int, int]
Side = Literal["up", "right", "down", "left"]
Partition = Tuple[int, int]


def dump_photo(frame: np.ndarray, px: int, py: int) -> None:
    cv2.imwrite(f"imgs/pos{str(px).zfill(3)}{str(py).zfill(3)}.png", frame)


async def snap(px: int, py: int, drone: AirplaneController) -> np.ndarray:
    drone.cap_image(user_receive_callback=lambda img: dump_photo(img, px, py))
    await asyncio.sleep(5)
    return cv2.imread(f"imgs/pos{str(px).zfill(3)}{str(py).zfill(3)}.png")


def half(gray: np.ndarray, side: Side) -> np.ndarray:
    h, w = gray.shape
    if side == "up":
        return gray[: h // 2, :]
    if side == "right":
        return gray[:, w // 2 :]
    if side == "down":
        return gray[h // 2 :, :]
    return gray[:, : w // 2]


def detect_one_side(img: np.ndarray, side: Side) -> Tuple[bool, Union[np.ndarray, List[int]]]:
    found = False
    box: Union[np.ndarray, List[int]] = [0, 0, 0, 0]
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    roi = half(g, side)
    _, bw = cv2.threshold(roi, 50, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for c in contours:
        rect = cv2.minAreaRect(c)
        rw, rh = rect[1]
        if rh > rw:
            rw, rh = rh, rw
        if (rw > 0.7 * w and rh > 0.05 * h) or (rw > 0.7 * h and rh > 0.05 * w):
            p = np.int32(cv2.boxPoints(rect))
            if side == "right":
                p[:, 0] += w // 2
            if side == "down":
                p[:, 1] += h // 2
            found, box = True, p
            break
    return found, box


def detect_walls(img: np.ndarray, _px: int, _py: int) -> List[bool]:
    out = [False, False, False, False]
    for i, side in enumerate(["up", "right", "down", "left"]):
        ok, _ = detect_one_side(img, side)  # type: ignore[arg-type]
        out[i] = ok
    return out


def grid_to_xy(cell: Grid, origin: Tuple[int, int], step: int) -> Tuple[int, int]:
    r, c = cell
    ox, oy = origin
    return ox + c * step, oy + r * step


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


async def scan_z_partition(
    drone: AirplaneController,
    rows: int,
    col_start: int,
    col_end: int,
    origin: Tuple[int, int],
    step: int,
) -> Dict[Grid, List[int]]:
    memory: Dict[Grid, List[int]] = {}
    if col_start >= col_end:
        return memory

    for r in range(rows):
        # 与 single_BFS_Z.py 保持一致：每行都按同一方向扫描（单向 Z 型）
        for c in range(col_start, col_end):
            cell = (r, c)
            x, y = grid_to_xy(cell, origin, step)
            drone.goto(x, y, 70)
            await asyncio.sleep(2)
            img = await snap(x, y, drone)
            b = detect_walls(img, x, y)
            memory[cell] = [1 if it else 0 for it in b]

    return memory


def neighbors(cell: Grid, rows: int, cols: int, walls: List[int]) -> List[Grid]:
    r, c = cell
    shifts = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    res: List[Grid] = []
    for i in range(4):
        if walls[i] == 0:
            nr, nc = r + shifts[i][0], c + shifts[i][1]
            if 0 <= nr < rows and 0 <= nc < cols:
                res.append((nr, nc))
    return res


def solve_bfs(wall_mem: Dict[Grid, List[int]], rows: int, cols: int, start: Grid, goal: Grid) -> Optional[List[Grid]]:
    q = deque([start])
    seen = {start}
    parent: Dict[Grid, Optional[Grid]] = {start: None}
    while q:
        cur = q.popleft()
        if cur == goal:
            break
        for nxt in neighbors(cur, rows, cols, wall_mem[cur]):
            if nxt in seen:
                continue
            seen.add(nxt)
            parent[nxt] = cur
            q.append(nxt)
    if goal not in parent:
        return None
    path: List[Grid] = []
    node: Optional[Grid] = goal
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


async def final_land(planes: List[AirplaneController]) -> None:
    targets = [(150, 850), (300, 850), (450, 850)]
    for p, (x, y) in zip(planes, targets):
        p.goto(x, y, 70)
        await asyncio.sleep(2)
        p.land()


async def main_task(
    rows: int = 7,
    cols: int = 6,
    *,
    origin_xy: Tuple[int, int] = (50, 150),
    cell_step: int = 100,
    start: Grid = (0, 0),
    end: Optional[Grid] = None,
) -> None:
    if end is None:
        end = (rows - 1, cols - 1)

    mgr = get_airplane_manager()
    mgr.flush()
    mgr.start()
    mgr.flush()

    p1 = mgr.get_airplane("FH0C:COM3")
    p2 = mgr.get_airplane("FH0C:COM4")
    p3 = mgr.get_airplane("FH0C:COM5")
    planes = [p1, p2, p3]
    for p in planes:
        p.use_fast_mode(fast_mode=False, future_mode=False)
        p.takeoff(100)
    await asyncio.sleep(2)

    partitions = split_into_three(cols)
    scan_jobs = [
        scan_z_partition(plane, rows, seg[0], seg[1], origin_xy, cell_step)
        for plane, seg in zip(planes, partitions)
    ]
    result_parts = await asyncio.gather(*scan_jobs)

    walls: Dict[Grid, List[int]] = {}
    for part in result_parts:
        walls.update(part)

    if len(walls) != rows * cols:
        print("扫描未覆盖全部格子，当前覆盖:", len(walls), "目标:", rows * cols)
        await final_land(planes)
        return

    route = solve_bfs(walls, rows, cols, start, end)
    if route is None:
        print("未找到路径")
        await final_land(planes)
        return

    route_xy = [grid_to_xy(cell, origin_xy, cell_step) for cell in route]
    print("路径(格子坐标):", route)
    print("路径(飞行坐标):", route_xy)
    await final_land(planes)


if __name__ == "__main__":
    if not os.path.exists("imgs"):
        os.makedirs("imgs")

    asyncio.run(main_task(rows=7, cols=6, origin_xy=(50, 150), cell_step=100))
