"""
无线电传播材质属性数据模型与预置材质库。

对应 TypeScript 的 RadioMaterialDatabase.ts：

1. 通过 ``radio.addRadioMaterial()`` 注册自定义材质属性
2. 通过 ``scene.setObjectRadioMaterial()`` / ``radio.updateMeshRadioMaterial()``
   把材质绑定到对象上

材质属性独立于三维渲染材质，专门用于信号穿透衰减和反射计算。
"""

from __future__ import annotations

import typing

from .type_def import RadioMaterialProperties

# ---------------------------------------------------------------------------
# 预置材质常量（参考值 @ 2.4 GHz）
#
# 数据来源:
# - ITU-R P.2040: 建筑材料的电磁特性
# - 3GPP TR 38.901: 室内传播模型
# - 工程经验值
# ---------------------------------------------------------------------------
PRESET_MATERIALS: typing.Dict[str, RadioMaterialProperties] = {
    'concrete': RadioMaterialProperties(
        id='concrete',
        displayName='混凝土',
        penetrationLoss_dBPerMeter=40,
        reflectionCoefficient=0.5,
        defaultThickness_m=0.3,
    ),
    'glass': RadioMaterialProperties(
        id='glass',
        displayName='玻璃',
        penetrationLoss_dBPerMeter=10,
        reflectionCoefficient=0.25,
        defaultThickness_m=0.01,
    ),
    'wood': RadioMaterialProperties(
        id='wood',
        displayName='木材',
        penetrationLoss_dBPerMeter=15,
        reflectionCoefficient=0.15,
        defaultThickness_m=0.1,
    ),
    'brick': RadioMaterialProperties(
        id='brick',
        displayName='砖块',
        penetrationLoss_dBPerMeter=25,
        reflectionCoefficient=0.4,
        defaultThickness_m=0.2,
    ),
    'metal': RadioMaterialProperties(
        id='metal',
        displayName='金属',
        penetrationLoss_dBPerMeter=100,
        reflectionCoefficient=0.9,
        defaultThickness_m=0.005,
    ),
    'drywall': RadioMaterialProperties(
        id='drywall',
        displayName='石膏板',
        penetrationLoss_dBPerMeter=8,
        reflectionCoefficient=0.1,
        defaultThickness_m=0.015,
    ),
    'ground': RadioMaterialProperties(
        id='ground',
        displayName='地面',
        penetrationLoss_dBPerMeter=50,
        reflectionCoefficient=0.3,
        defaultThickness_m=1.0,
    ),
}
"""预置材质库，键为材质 ``id``。可直接传给 ``radio.addRadioMaterial()``。"""


def get_preset_material(material_id: str) -> RadioMaterialProperties:
    """
    按 ``id`` 取预置材质。

    :raises KeyError: 当 ``material_id`` 不在 :data:`PRESET_MATERIALS` 中时
    """
    return PRESET_MATERIALS[material_id]
