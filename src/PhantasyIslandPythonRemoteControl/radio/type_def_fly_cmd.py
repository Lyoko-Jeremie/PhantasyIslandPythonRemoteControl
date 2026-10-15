"""
Python 等价类型定义，对应 TypeScript TypeBox 定义的飞行控制指令类型。

原始 TypeScript TypeBox 定义见 TypeDefFlyCmd.ts。
"""

from __future__ import annotations

import dataclasses
import enum
from typing import Any, Dict, Optional


# ---------------------------------------------------------------------------
# FlyCmdEnum — 飞行控制命令枚举
# ---------------------------------------------------------------------------
class FlyCmdEnum(str, enum.Enum):
    """飞行控制命令枚举，与 TypeScript 的 ``FlyCmdEnum`` 一一对应。"""

    land = 'land'
    takeoff = 'takeoff'
    hover = 'hover'
    goto = 'goto'
    left = 'left'
    right = 'right'
    up = 'up'
    down = 'down'
    forward = 'forward'
    back = 'back'
    stop = 'stop'
    rotate = 'rotate'
    cw = 'cw'
    ccw = 'ccw'
    jump = 'jump'
    high = 'high'
    speed = 'speed'
    light = 'light'
    bln = 'bln'
    rainbow = 'rainbow'


#: 无附加参数的命令
_FLY_CMD_NO_PARAM = frozenset({'hover', 'stop'})

#: 各命令的必填参数（不含 cmd 自身），对应 TS 的 ``FlyCmdPayloadMap``
_FLY_CMD_REQUIRED_FIELDS: Dict[str, tuple] = {
    'takeoff': ('h',),
    'goto': ('x', 'y', 'h'),
    'left': ('distance',),
    'right': ('distance',),
    'up': ('distance',),
    'down': ('distance',),
    'forward': ('distance',),
    'back': ('distance',),
    'rotate': ('degree',),
    'cw': ('degree',),
    'ccw': ('degree',),
    'jump': ('distance', 'f'),
    'high': ('h',),
    'light': ('colorR', 'colorG', 'colorB'),
    'bln': ('colorR', 'colorG', 'colorB'),
    'rainbow': ('colorR', 'colorG', 'colorB'),
}

#: ``jump`` 命令的合法方向
_FLY_CMD_JUMP_DIRECTIONS = frozenset({'l', 'r', 'f', 'b'})

#: dataclass 字段名 -> 随命令一起发送的键（保持一致，显式声明便于阅读）
_FLY_CMD_FIELDS = (
    'speed', 'h', 'x', 'y', 'distance', 'degree', 'f',
    'colorR', 'colorG', 'colorB',
)


# ---------------------------------------------------------------------------
# FlyCmd — 飞行控制命令消息（判别联合的 Python 表达）
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class FlyCmd:
    """
    飞行控制命令消息。

    TypeScript 侧用判别联合（以 ``cmd`` 字段区分各子类型）+ TypeBox 校验，
    Python 侧用单个 dataclass 承载全部可选字段，并在 ``to_dict()`` 时按
    ``cmd`` 做必填校验与 ``None`` 过滤，语义上与 TS 的 ``Type_FlyCmd_Compiled`` 一致。

    常用构造方式::

        FlyCmd(cmd=FlyCmdEnum.takeoff, h=100)
        FlyCmd(cmd='goto', x=100, y=200, h=150, speed=80)
        FlyCmd(cmd='cw', degree=90)
        FlyCmd(cmd='light', colorR=255, colorG=0, colorB=0)
    """

    cmd: str
    """飞行控制命令，取值见 :class:`FlyCmdEnum`"""

    speed: Optional[float] = None
    """飞行速度（多数命令可选）"""

    h: Optional[float] = None
    """高度，单位 cm（``takeoff`` / ``goto`` / ``high``）"""

    x: Optional[float] = None
    """x 坐标，单位 cm（``goto``）"""

    y: Optional[float] = None
    """y 坐标，单位 cm（``goto``）"""

    distance: Optional[float] = None
    """移动距离，单位 cm（``left`` / ``right`` / ``up`` / ``down`` / ``forward`` / ``back`` / ``jump``）"""

    degree: Optional[float] = None
    """旋转角度，单位度（``rotate`` / ``cw`` / ``ccw``）"""

    f: Optional[str] = None
    """跳跃方向，``'l'`` / ``'r'`` / ``'f'`` / ``'b'``（``jump``）"""

    colorR: Optional[float] = None
    """灯光颜色 R 分量，范围 0~255（``light`` / ``bln`` / ``rainbow``）"""

    colorG: Optional[float] = None
    """灯光颜色 G 分量，范围 0~255（``light`` / ``bln`` / ``rainbow``）"""

    colorB: Optional[float] = None
    """灯光颜色 B 分量，范围 0~255（``light`` / ``bln`` / ``rainbow``）"""

    # ---- cmd 归一化 ----

    def cmd_value(self) -> str:
        """返回 ``cmd`` 的字符串值（兼容传入 :class:`FlyCmdEnum` 或裸字符串）。"""
        cmd = self.cmd
        if isinstance(cmd, enum.Enum):
            return str(cmd.value)
        return str(cmd)

    # ---- 序列化 ----

    def to_dict(self) -> dict:
        """
        转换为可直接通过 socketio 发送的 dict。

        - 过滤值为 ``None`` 的字段
        - 校验 ``cmd`` 合法性
        - 校验该 ``cmd`` 的必填参数

        :raises ValueError: 当 cmd 非法或缺少必填参数时
        """
        cmd = self.cmd_value()
        valid_cmds = {c.value for c in FlyCmdEnum}
        if cmd not in valid_cmds:
            raise ValueError(
                f"Invalid FlyCmd cmd: {cmd!r}, expected one of {sorted(valid_cmds)}"
            )

        if cmd in _FLY_CMD_NO_PARAM:
            for name in _FLY_CMD_FIELDS:
                if getattr(self, name) is not None:
                    raise ValueError(f"FlyCmd {cmd!r} does not accept parameter {name!r}")

        result: dict = {'cmd': cmd}
        for name in _FLY_CMD_FIELDS:
            value = getattr(self, name)
            if value is not None:
                result[name] = value

        missing = [name for name in _FLY_CMD_REQUIRED_FIELDS.get(cmd, ()) if name not in result]
        if missing:
            raise ValueError(f"FlyCmd {cmd!r} missing required parameter(s): {missing}")

        if cmd == 'jump' and result['f'] not in _FLY_CMD_JUMP_DIRECTIONS:
            raise ValueError(
                f"FlyCmd 'jump' f must be one of {sorted(_FLY_CMD_JUMP_DIRECTIONS)}, "
                f"got {result['f']!r}"
            )
        return result


def fly_cmd_from_dict(data: dict) -> FlyCmd:
    """从 dict 构造 :class:`FlyCmd`，忽略 ``cmd`` 以外的未知字段。"""
    return FlyCmd(
        cmd=str(data['cmd']),
        **{name: data.get(name) for name in _FLY_CMD_FIELDS},
    )


# ---------------------------------------------------------------------------
# FlyObjectInfo — 飞行器信息
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class FlyObjectXYHR:
    """位置 + 姿态（世界坐标）与区域缩放后的对应值。"""

    h: float
    """高度"""

    x: float
    """x 坐标"""

    y: float
    """y 坐标"""

    rX: float
    """绕 x 轴旋转"""

    rY: float
    """绕 y 轴旋转"""

    rZ: float
    """绕 z 轴旋转"""

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


def fly_object_xyhr_from_dict(data: dict) -> FlyObjectXYHR:
    """从 dict 构造 :class:`FlyObjectXYHR`。"""
    return FlyObjectXYHR(
        h=float(data.get('h', 0)),
        x=float(data.get('x', 0)),
        y=float(data.get('y', 0)),
        rX=float(data.get('rX', 0)),
        rY=float(data.get('rY', 0)),
        rZ=float(data.get('rZ', 0)),
    )


@dataclasses.dataclass
class FlyObjectInfo:
    """
    飞行器（可操控飞行物体）信息，对应 TypeScript 的 ``FlyObjectInfo``。
    """

    keyName: str
    """飞行器唯一键名，所有 fly.* 接口都用它定位飞行器"""

    typeName: str
    """飞行器类型名"""

    XYH: FlyObjectXYHR
    """当前实际位置与姿态"""

    XYHR_areaScale: FlyObjectXYHR
    """按区域缩放换算后的位置与姿态（可视化坐标系）"""

    isStop: bool
    """是否处于停止状态"""

    isTakingOff: bool
    """是否正在起飞"""

    isLanding: bool
    """是否正在降落"""

    def to_dict(self) -> dict:
        """转换为 dict（嵌套的 XYH / XYHR_areaScale 一并展开）。"""
        return {
            'keyName': self.keyName,
            'typeName': self.typeName,
            'XYH': self.XYH.to_dict(),
            'XYHR_areaScale': self.XYHR_areaScale.to_dict(),
            'isStop': self.isStop,
            'isTakingOff': self.isTakingOff,
            'isLanding': self.isLanding,
        }


def fly_object_info_from_dict(data: dict) -> FlyObjectInfo:
    """从 dict 构造 :class:`FlyObjectInfo`。"""
    return FlyObjectInfo(
        keyName=str(data.get('keyName')),
        typeName=str(data.get('typeName')),
        XYH=fly_object_xyhr_from_dict(data.get('XYH') or {}),
        XYHR_areaScale=fly_object_xyhr_from_dict(data.get('XYHR_areaScale') or {}),
        isStop=bool(data.get('isStop', False)),
        isTakingOff=bool(data.get('isTakingOff', False)),
        isLanding=bool(data.get('isLanding', False)),
    )


def fly_object_info_list_from_dict(data: Any) -> list:
    """将 ``fly.listFlyObject`` 的返回值列表转为 :class:`FlyObjectInfo` 列表。"""
    return [fly_object_info_from_dict(item) for item in (data or [])]
