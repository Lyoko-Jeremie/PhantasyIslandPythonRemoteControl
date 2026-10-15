"""
Python 等价类型定义，对应 TypeScript 定义的无线电可达性检查结果类型。

原始 TypeScript 定义见 RadioTypes.ts 与 RadioReachabilityShow.ts。
"""

from __future__ import annotations

import dataclasses
import enum
from typing import Any, List, Optional

from .type_def import XYZ


# ---------------------------------------------------------------------------
# ObstacleType — 障碍物类型枚举
# ---------------------------------------------------------------------------
class ObstacleType(str, enum.Enum):
    """
    障碍物类型。

    设计上将障碍物分为两类，因为它们对信号的影响机制不同：

    - ``LOS_BLOCKING``: 直接遮挡视线（中心射线命中），造成刀锋衍射损耗
    - ``FRESNEL_ZONE_INTRUSION``: 未遮挡视线但侵入菲涅尔区，造成信号衰减
    """

    LOS_BLOCKING = 'los_blocking'
    """遮挡视线（Line of Sight）——中心射线命中该障碍物"""

    FRESNEL_ZONE_INTRUSION = 'fresnel_zone_intrusion'
    """侵入菲涅尔区但未遮挡视线"""


# ---------------------------------------------------------------------------
# ObstacleInfo — 单个障碍物的详细信息
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class ObstacleInfo:
    """单个障碍物的详细信息。"""

    meshId: str
    """所属 Mesh 的 ID"""

    type: str
    """障碍物类型，取值见 :class:`ObstacleType`"""

    point: XYZ
    """关键点坐标（世界空间）：

    - ``LOS_BLOCKING``: 射线与三角面的交点
    - ``FRESNEL_ZONE_INTRUSION``: 三角面到 LOS 线段的最近点
    """

    distanceFromTx: float
    """该点沿 A→B 方向到发射端 A 的投影距离（米）"""

    fresnelRadius: float
    """该投影位置处第一菲涅尔区半径（米）"""

    distanceToLos: float
    """到 LOS 线段的垂直距离（米）。``LOS_BLOCKING`` 时为 0"""

    fresnelClearanceRatio: float
    """菲涅尔区侵入深度比 ``= 1 - distanceToLos / fresnelRadius``"""

    fresnelParameter: float
    """Fresnel-Kirchhoff 衍射参数 ν"""

    diffractionLoss_dB: float
    """该单个障碍物造成的衍射损耗（dB）"""

    meshName: Optional[str] = None
    """Mesh 名称（可选，仅用于调试）"""

    objName: Optional[str] = None
    """所属 Object3D 的名称（可选，仅用于调试）"""

    def to_dict(self) -> dict:
        """转换为 dict。"""
        return {
            'meshId': self.meshId,
            'type': self.type,
            'point': list(self.point),
            'distanceFromTx': self.distanceFromTx,
            'fresnelRadius': self.fresnelRadius,
            'distanceToLos': self.distanceToLos,
            'fresnelClearanceRatio': self.fresnelClearanceRatio,
            'fresnelParameter': self.fresnelParameter,
            'diffractionLoss_dB': self.diffractionLoss_dB,
            'meshName': self.meshName,
            'objName': self.objName,
        }


def obstacle_info_from_dict(data: dict) -> ObstacleInfo:
    """从 dict 构造 :class:`ObstacleInfo`。"""
    point = data.get('point') or (0.0, 0.0, 0.0)
    return ObstacleInfo(
        meshId=str(data.get('meshId')),
        type=str(data.get('type')),
        point=(float(point[0]), float(point[1]), float(point[2])),
        distanceFromTx=float(data.get('distanceFromTx', 0)),
        fresnelRadius=float(data.get('fresnelRadius', 0)),
        distanceToLos=float(data.get('distanceToLos', 0)),
        fresnelClearanceRatio=float(data.get('fresnelClearanceRatio', 0)),
        fresnelParameter=float(data.get('fresnelParameter', 0)),
        diffractionLoss_dB=float(data.get('diffractionLoss_dB', 0)),
        meshName=data.get('meshName'),
        objName=data.get('objName'),
    )


# ---------------------------------------------------------------------------
# MultipathPathReflectionInfo — 单条多径反射路径的详细信息
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class MultipathPathReflectionInfo:
    """单条多径反射路径的详细信息。"""

    meshId: str
    """反射面所属网格的 ID"""

    reflectionPoint: XYZ
    """反射点世界坐标 ``(x, y, z)``"""

    totalPathLength: float
    """TX→R + R→RX 总路径长（米）"""

    reflectionCoefficient: float
    """反射系数（0~1）"""

    powerMw: float
    """该反射路径的接收功率（mW，线性单位）"""

    powerDbm: float
    """该反射路径的接收功率（dBm，常用单位）"""

    def to_dict(self) -> dict:
        """转换为 dict。"""
        d = dataclasses.asdict(self)
        d['reflectionPoint'] = list(self.reflectionPoint)
        return d


def multipath_path_reflection_info_from_dict(data: dict) -> MultipathPathReflectionInfo:
    """从 dict 构造 :class:`MultipathPathReflectionInfo`。"""
    point = data.get('reflectionPoint') or (0.0, 0.0, 0.0)
    return MultipathPathReflectionInfo(
        meshId=str(data.get('meshId')),
        reflectionPoint=(float(point[0]), float(point[1]), float(point[2])),
        totalPathLength=float(data.get('totalPathLength', 0)),
        reflectionCoefficient=float(data.get('reflectionCoefficient', 0)),
        powerMw=float(data.get('powerMw', 0)),
        powerDbm=float(data.get('powerDbm', 0)),
    )


# ---------------------------------------------------------------------------
# RadioCheckResult — 完整的无线电可达性检查结果
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class RadioCheckResult:
    """``radio.checkReachability`` 返回的完整结果。"""

    reachable: bool
    """信号是否可达（``estimatedRxPower_dBm >= rxSensitivityDbm``）"""

    lineOfSight: bool
    """中心射线是否完全无遮挡（``True`` = 直接视线通畅）"""

    fresnelZoneClear: bool
    """菲涅尔区是否清晰（``True`` = 无 LOS 遮挡且无菲涅尔区侵入）"""

    distance: float
    """A-B 两点间直线距离（米）"""

    freeSpacePathLoss_dB: float
    """自由空间路径损耗（dB）"""

    diffractionLoss_dB: float
    """衍射损耗（dB），由 LOS 遮挡障碍物引起"""

    fresnelIntrusionLoss_dB: float
    """菲涅尔区侵入损耗（dB）"""

    totalPathLoss_dB: float
    """总路径损耗（dB）"""

    estimatedRxPower_dBm: float
    """估算的接收功率（dBm）``= txPowerDbm - totalPathLoss_dB``"""

    materialLoss_dB: float
    """材质穿透衰减（dB）"""

    multipathGain_dB: float
    """多径反射增益（dB），``>= 0``。需启用 ``enableMultipath`` 选项"""

    txAntennaGain_dB: float
    """发射端天线增益（dB）"""

    rxAntennaGain_dB: float
    """接收端天线增益（dB）"""

    obstacles: List[ObstacleInfo] = dataclasses.field(default_factory=list)
    """所有检测到的障碍物列表"""

    reflectionPaths: Optional[List[MultipathPathReflectionInfo]] = None
    """多径反射路径列表，仅在 ``enableMultipath = True`` 时返回"""

    def to_dict(self) -> dict:
        """转换为 dict。"""
        return {
            'reachable': self.reachable,
            'lineOfSight': self.lineOfSight,
            'fresnelZoneClear': self.fresnelZoneClear,
            'distance': self.distance,
            'freeSpacePathLoss_dB': self.freeSpacePathLoss_dB,
            'diffractionLoss_dB': self.diffractionLoss_dB,
            'fresnelIntrusionLoss_dB': self.fresnelIntrusionLoss_dB,
            'totalPathLoss_dB': self.totalPathLoss_dB,
            'estimatedRxPower_dBm': self.estimatedRxPower_dBm,
            'materialLoss_dB': self.materialLoss_dB,
            'multipathGain_dB': self.multipathGain_dB,
            'txAntennaGain_dB': self.txAntennaGain_dB,
            'rxAntennaGain_dB': self.rxAntennaGain_dB,
            'obstacles': [o.to_dict() for o in self.obstacles],
            'reflectionPaths': (
                None if self.reflectionPaths is None
                else [p.to_dict() for p in self.reflectionPaths]
            ),
        }


def radio_check_result_from_dict(data: dict) -> RadioCheckResult:
    """
    从 ``radio.checkReachability`` 的响应构造 :class:`RadioCheckResult`。

    服务端把计算结果放在响应顶层的 ``result`` 字段中（同层还有回显的 ``aTx`` /
    ``bRx`` / ``options``），因此这里会自动下钻一层；直接传入结果 dict 本身同样可用。
    """
    inner = data.get('result')
    if isinstance(inner, dict):
        data = inner
    paths = data.get('reflectionPaths')
    return RadioCheckResult(
        reachable=bool(data.get('reachable', False)),
        lineOfSight=bool(data.get('lineOfSight', False)),
        fresnelZoneClear=bool(data.get('fresnelZoneClear', False)),
        distance=float(data.get('distance', 0)),
        freeSpacePathLoss_dB=float(data.get('freeSpacePathLoss_dB', 0)),
        diffractionLoss_dB=float(data.get('diffractionLoss_dB', 0)),
        fresnelIntrusionLoss_dB=float(data.get('fresnelIntrusionLoss_dB', 0)),
        totalPathLoss_dB=float(data.get('totalPathLoss_dB', 0)),
        estimatedRxPower_dBm=float(data.get('estimatedRxPower_dBm', 0)),
        materialLoss_dB=float(data.get('materialLoss_dB', 0)),
        multipathGain_dB=float(data.get('multipathGain_dB', 0)),
        txAntennaGain_dB=float(data.get('txAntennaGain_dB', 0)),
        rxAntennaGain_dB=float(data.get('rxAntennaGain_dB', 0)),
        obstacles=[obstacle_info_from_dict(o) for o in (data.get('obstacles') or [])],
        reflectionPaths=(
            None if paths is None
            else [multipath_path_reflection_info_from_dict(p) for p in paths]
        ),
    )


# ---------------------------------------------------------------------------
# 显示配置
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class RadioReachabilityShowConfig:
    """对应 RadioReachabilityShow.ts，控制菲涅尔区可视化颜色。"""

    fresnelZoneColor1: Optional[str] = None
    """第一菲涅尔区颜色，CSS 颜色字符串，默认 ``"rgba(0, 255, 0, 0.5)"``"""

    fresnelZoneColor2: Optional[str] = None
    """第二菲涅尔区颜色，CSS 颜色字符串，默认 ``"rgba(255, 255, 0, 0.5)"``"""

    def to_dict(self) -> dict:
        """转换为 dict，自动过滤 ``None``。"""
        return {k: v for k, v in dataclasses.asdict(self).items() if v is not None}


@dataclasses.dataclass
class CheckReachabilityShowConfigExtend:
    """对应 RadioTypes.ts 的 ``CheckReachabilityShowConfigExtend``。"""

    color2LowRxPowerDbm: Optional[float] = None
    """接收功率较低时的颜色阈值（dBm），配合服务端默认配色使用"""

    def to_dict(self) -> dict:
        """转换为 dict，自动过滤 ``None``。"""
        return {k: v for k, v in dataclasses.asdict(self).items() if v is not None}


@dataclasses.dataclass
class CheckReachabilityShowConfig:
    """
    ``RadioReachabilityShowConfig`` 与 ``CheckReachabilityShowConfigExtend`` 的交集，
    即 ``radio.checkReachability`` 第 4 个参数 ``configRadioReachabilityShow`` 的完整形态。
    """

    fresnelZoneColor1: Optional[str] = None
    """第一菲涅尔区颜色，CSS 颜色字符串"""

    fresnelZoneColor2: Optional[str] = None
    """第二菲涅尔区颜色，CSS 颜色字符串"""

    color2LowRxPowerDbm: Optional[float] = None
    """接收功率较低时的颜色阈值（dBm）"""

    def to_dict(self) -> dict:
        """转换为 dict，自动过滤 ``None``。"""
        return {k: v for k, v in dataclasses.asdict(self).items() if v is not None}


def check_reachability_show_config_to_dict(config: Any) -> Optional[dict]:
    """
    将 ``configRadioReachabilityShow`` 参数归一化为可直接发送的 dict。

    接受 :class:`CheckReachabilityShowConfig`、:class:`RadioReachabilityShowConfig`、
    :class:`CheckReachabilityShowConfigExtend` 或普通 dict；``None`` 原样返回。
    """
    if config is None:
        return None
    if isinstance(config, (CheckReachabilityShowConfig, RadioReachabilityShowConfig,
                           CheckReachabilityShowConfigExtend)):
        return config.to_dict()
    if isinstance(config, dict):
        return {k: v for k, v in config.items() if v is not None}
    raise TypeError(
        f"configRadioReachabilityShow must be a dataclass or dict, got {type(config).__name__}"
    )


# ---------------------------------------------------------------------------
# 原始 TypeScript 定义摘要（详见 RadioTypes.ts / RadioReachabilityShow.ts）
# ---------------------------------------------------------------------------
#
# export enum ObstacleType {
#     LOS_BLOCKING = 'los_blocking',
#     FRESNEL_ZONE_INTRUSION = 'fresnel_zone_intrusion',
# }
#
# export interface ObstacleInfo { meshId; meshName?; objName?; type; point; ... }
# export interface MultipathPathReflectionInfo { meshId; reflectionPoint; ... }
# export interface RadioCheckResult { reachable; lineOfSight; ...; reflectionPaths? }
# export interface RadioReachabilityShowConfig { fresnelZoneColor1?; fresnelZoneColor2? }
# export interface CheckReachabilityShowConfigExtend { color2LowRxPowerDbm? }
