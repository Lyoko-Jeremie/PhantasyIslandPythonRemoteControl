"""
无线电相关 API 模块。
"""

from __future__ import annotations

import typing

from .api_module import ApiModule, SendResult

from .type_def import (
    XYZ,
    RadioCheckOptions,
    RadioMaterialProperties,
    radio_material_properties_from_dict,
    xyz_from_list,
)
from .type_def_radio_result import (
    CheckReachabilityShowConfig,
    CheckReachabilityShowConfigExtend,
    RadioReachabilityShowConfig,
    check_reachability_show_config_to_dict,
)

#: ``checkReachability`` 第 4 个参数可接受的类型
ReachabilityShowConfigLike = typing.Union[
    CheckReachabilityShowConfig,
    RadioReachabilityShowConfig,
    CheckReachabilityShowConfigExtend,
    dict,
]


class RadioApi(ApiModule):

    def isSceneInit(self) -> SendResult[bool]:
        return self.send('radio.isSceneInit', post_processor=lambda d: d.get('init'))

    def isRadioReachabilityCheckerInit(self) -> SendResult[bool]:
        return self.send('radio.isRadioReachabilityCheckerInit', post_processor=lambda d: d.get('init'))

    def checkReachability(self, aTx: XYZ, bRx: XYZ,
                          options: typing.Optional[RadioCheckOptions] = None,
                          configRadioReachabilityShow: typing.Optional[ReachabilityShowConfigLike] = None,
                          ) -> SendResult[dict]:
        """
        检查两点之间的无线电链路可达性。

        :param aTx: 发射端坐标 ``(x, y, z)``
        :param bRx: 接收端坐标 ``(x, y, z)``
        :param options: 可选的链路检查参数，见 :class:`~.type_def.RadioCheckOptions`
        :param configRadioReachabilityShow: 可选的可视化显示配置，控制菲涅尔区 / 低接收功率
            的颜色提示。可传 :class:`~.type_def_radio_result.CheckReachabilityShowConfig`、
            :class:`~.type_def_radio_result.RadioReachabilityShowConfig`、
            :class:`~.type_def_radio_result.CheckReachabilityShowConfigExtend` 或普通 dict
        :return: 服务端响应 dict，形如::

                {
                    'cmd': 'radio.checkReachability',
                    'aTx': [...], 'bRx': [...], 'options': {...},
                    'result': { ...RadioCheckResult 的字段... },
                    'timestamp': ..., 'timestampString': ...,
                    # 出错时另有 'error'
                }

            即计算结果在 ``result`` 字段中，可用
            :func:`~.type_def_radio_result.radio_check_result_from_dict` 直接解析
            （该函数会自动下钻到 ``result``）
        """
        return self.send('radio.checkReachability', data={
            'aTx': aTx,
            'bRx': bRx,
            'options': options.to_dict() if options is not None else None,
            'configRadioReachabilityShow': check_reachability_show_config_to_dict(configRadioReachabilityShow),
        })

    def updateObjectPos(self, objectId: str, position: XYZ) -> SendResult[dict]:
        return self.send('radio.updateObjectPos', data={
            'objectId': objectId,
            'position': position,
        })

    def getObjectPos(self, objectId: str) -> SendResult[typing.Optional[XYZ]]:
        """
        查询对象的当前位置。

        服务端 cmd 为 ``radio.getObjectPos``（与 ``radio.updateObjectPos`` 是两个
        不同的指令），响应字段为 ``position``。

        :return: 位置 ``(x, y, z)``；对象不存在或出错时返回 None
        """
        return self.send('radio.getObjectPos', data={
            'objectId': objectId,
        }, post_processor=lambda d: xyz_from_list(d['position']) if d.get('position') else None)

    def updateMeshRadioMaterial(self, meshId: str, materialId: typing.Optional[str],
                                thickness_m: typing.Optional[float]) -> SendResult[dict]:
        return self.send('radio.updateMeshRadioMaterial', data={
            'meshId': meshId,
            'materialId': materialId,
            'thickness_m': thickness_m,
        })

    def getAllRadioMaterial(self) -> SendResult[typing.List[RadioMaterialProperties]]:
        """获取全部电磁材质定义（响应字段 ``meshIds``）。"""
        return self.send('radio.getAllRadioMaterial',
                         post_processor=lambda d: [radio_material_properties_from_dict(n) for n in (d.get('meshIds') or [])],
                         )

    def localRadioMaterial(self) -> SendResult[typing.List[RadioMaterialProperties]]:
        """获取本地（客户端注册的）电磁材质定义（响应字段 ``meshIds``）。"""
        return self.send('radio.localRadioMaterial',
                         post_processor=lambda d: [radio_material_properties_from_dict(n) for n in (d.get('meshIds') or [])],
                         )

    def getBuildingRadioMaterial(self) -> SendResult[dict]:
        """
        获取建筑类电磁材质定义。

        服务端与 :meth:`getAllRadioMaterial` / :meth:`localRadioMaterial` 一样把材质列表
        放在 ``meshIds`` 字段中返回（本方法保留返回完整响应 dict 的既有行为，
        可用 :func:`~.type_def.radio_material_properties_from_dict` 逐个解析）。
        """
        return self.send('radio.getBuildingRadioMaterial')

    def addRadioMaterial(self, material: RadioMaterialProperties) -> SendResult[dict]:
        """
        注册一个新电磁材质。

        服务端要求材质字段平铺在消息顶层（与 ``Type_RadioMaterialProperties`` 一致），
        因此这里直接把 ``material.to_dict()`` 合并进消息；成功时响应含 ``result: true``。
        """
        return self.send('radio.addRadioMaterial', data=material.to_dict())

    def listRadioLocalObjectsIds(self) -> SendResult[typing.List[str]]:
        """列出本地（无线电可达性检查器所管理的）对象 ID（响应字段 ``localObjectIds``）。"""
        return self.send('radio.listRadioLocalObjects', post_processor=lambda d: d.get('localObjectIds') or [])
