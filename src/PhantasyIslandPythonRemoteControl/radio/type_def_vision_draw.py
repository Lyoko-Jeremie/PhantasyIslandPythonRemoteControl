"""
Python 等价类型定义，对应 TypeScript 定义的视觉绘制（VisionDraw）类型。

原始 TypeScript 定义见 RadioRelaySocket/client/api/visionDraw.ts。
"""

from __future__ import annotations

import dataclasses
from typing import Any, Dict, List, Optional, Tuple, Union

from .type_def import XYZ

#: 四元数 ``(x, y, z, w)``
Quaternion = Tuple[float, float, float, float]


# ---------------------------------------------------------------------------
# VisionDrawObjectParams — 创建 / 更新可视化对象的参数
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class VisionDrawObjectParams:
    """
    创建 / 更新可视化对象的参数。

    服务端对两种用途的校验要求不同：

    - ``createObject`` / ``createGroup``：``type`` 与 ``name`` **必填**；``type`` 只能取
      ``'sphere'`` / ``'cube'`` / ``'line'``（形状字段分别对应 ``radius`` / ``size`` /
      ``lineVec``）；不满足时服务端返回 ``error: 'Invalid params'``
    - ``updateObject``：所有字段均可选，仅传入需要修改的属性实现增量更新

    字段均可为 None，``to_dict()`` 会自动过滤。
    """

    type: Optional[str] = None
    """对象形状，创建时必填，只能取 ``'sphere'`` / ``'cube'`` / ``'line'``（服务端校验）"""

    name: Optional[str] = None
    """对象名称，创建时必填"""

    id: Optional[str] = None
    """对象 ID，不传则由服务端生成"""

    groupId: Optional[str] = None
    """所属分组 ID"""

    radius: Optional[float] = None
    """球体半径（``type='sphere'``）"""

    size: Optional[XYZ] = None
    """立方体尺寸 ``(x, y, z)``（``type='cube'``）"""

    lineVec: Optional[XYZ] = None
    """线段方向向量 ``(x, y, z)``（``type='line'``）"""

    position: Optional[XYZ] = None
    """位置 ``(x, y, z)``"""

    rotation: Optional[Quaternion] = None
    """旋转四元数 ``(x, y, z, w)``（服务端也接受欧拉角 ``(x, y, z, order)``）"""

    scale: Optional[XYZ] = None
    """缩放 ``(x, y, z)``"""

    color: Optional[Union[str, int]] = None
    """颜色：CSS 颜色字符串（如 ``'#RRGGBB'``）或十六进制数值（如 ``0x00ff00``）"""

    opacity: Optional[float] = None
    """不透明度，范围 0~1"""

    enable: Optional[bool] = None
    """是否显示"""

    lineRadius: Optional[float] = None
    """线段半径（``type='line'``）"""

    lineRadiusSegment: Optional[int] = None
    """线段圆柱的圆周分段数（``type='line'``）"""

    showTimeout: Optional[float] = None
    """自动隐藏的超时时间（毫秒），到点后对象自动失效"""

    #: 需要由 tuple 转为 list 才能 JSON 序列化的字段
    _VECTOR_FIELDS = frozenset({'size', 'lineVec', 'position', 'rotation', 'scale'})

    def to_dict(self) -> dict:
        """
        转换为可直接通过 socketio 发送的 dict。

        自动过滤值为 ``None`` 的字段，并把向量字段由 tuple 转为 list。
        字段完整性由服务端校验（``create*`` 需要 ``type`` + ``name``）。
        """
        result: dict = {}
        for k, v in dataclasses.asdict(self).items():
            if v is None:
                continue
            if k in VisionDrawObjectParams._VECTOR_FIELDS:
                v = list(v)
            result[k] = v
        return result


def vision_draw_object_params_from_dict(data: dict) -> VisionDrawObjectParams:
    """从 dict 构造 :class:`VisionDrawObjectParams`，忽略未知字段。"""
    known_fields = {f.name for f in dataclasses.fields(VisionDrawObjectParams)}
    kwargs: dict = {}
    for k, v in data.items():
        if k not in known_fields or v is None:
            continue
        if k in VisionDrawObjectParams._VECTOR_FIELDS and isinstance(v, (list, tuple)):
            v = tuple(float(x) for x in v)
        kwargs[k] = v
    return VisionDrawObjectParams(**kwargs)


def vision_draw_object_params_to_dict(params: Any) -> dict:
    """
    将 ``params`` 参数归一化为可直接发送的 dict。

    接受 :class:`VisionDrawObjectParams` 或普通 dict。
    """
    if isinstance(params, VisionDrawObjectParams):
        return params.to_dict()
    if isinstance(params, dict):
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items() if v is not None}
    raise TypeError(
        f"params must be VisionDrawObjectParams or dict, got {type(params).__name__}"
    )


# ---------------------------------------------------------------------------
# VisionDrawObjectData — 服务端返回的对象数据
# ---------------------------------------------------------------------------
#: 服务端返回的可视化对象数据。与 TS 的 ``VisionDrawObjectData`` 一致，
#: 除 ``id`` / ``type`` 外可能携带任意附加字段，因此用 dict 表示。
VisionDrawObjectData = Dict[str, Any]


def vision_draw_object_data_from_dict(data: Any) -> VisionDrawObjectData:
    """将单个对象数据 dict 归一化（原样透传，便于与 ``from_dict`` 风格保持一致）。"""
    return dict(data or {})


def vision_draw_object_data_list_from_dict(data: Any) -> List[VisionDrawObjectData]:
    """将对象数据列表归一化。"""
    return [dict(item or {}) for item in (data or [])]


# ---------------------------------------------------------------------------
# VisionDrawGroupUpdateParams — 分组属性批量更新参数
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class VisionDrawGroupUpdateParams:
    """分组属性批量更新参数，除 ``scale`` 外均为标量。"""

    color: Optional[str] = None
    """分组内所有对象的颜色，十六进制字符串 ``#RRGGBB``"""

    opacity: Optional[float] = None
    """分组内所有对象的不透明度，范围 0~1"""

    enable: Optional[bool] = None
    """分组内所有对象是否显示"""

    scale: Optional[XYZ] = None
    """分组内所有对象的缩放 ``(x, y, z)``"""

    def to_dict(self) -> dict:
        """转换为 dict，自动过滤 ``None``。"""
        result: dict = {}
        for k, v in dataclasses.asdict(self).items():
            if v is None:
                continue
            if k == 'scale':
                v = list(v)
            result[k] = v
        return result


def vision_draw_group_update_params_to_dict(params: Any) -> dict:
    """
    将 ``params`` 归一化为可直接发送的 dict。

    接受 :class:`VisionDrawGroupUpdateParams` 或普通 dict。
    """
    if isinstance(params, VisionDrawGroupUpdateParams):
        return params.to_dict()
    if isinstance(params, dict):
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items() if v is not None}
    raise TypeError(
        f"params must be VisionDrawGroupUpdateParams or dict, got {type(params).__name__}"
    )


# ---------------------------------------------------------------------------
# 原始 TypeScript 定义摘要（详见 client/api/visionDraw.ts）
# ---------------------------------------------------------------------------
#
# export interface VisionDrawObjectParams {
#     "type": 'sphere' | 'cube' | 'line' | string;
#     name?; id?; groupId?; radius?; size?; lineVec?; position?; rotation?; scale?;
#     color?; opacity?; enable?; lineRadius?; lineRadiusSegment?; showTimeout?;
# }
#
# export interface VisionDrawObjectData {
#     id: string; type: string; name?: string; groupId?: string; [key: string]: any;
# }
#
# export interface VisionDrawGroupUpdateParams {
#     color?: string; opacity?: number; enable?: boolean; scale?: [number, number, number];
# }
