"""
场景相关 API 模块。
"""

from __future__ import annotations

import typing

from .api_module import ApiModule, SendResult
from .type_def_view import (
    ViewMaterialChangeCommand,
    ViewMaterialChangeCommandSimple,
    view_material_change_command_simple_to_dict,
    view_material_change_command_to_dict,
)


class SceneApi(ApiModule):

    def getInitState(self) -> SendResult[bool]:
        """
        查询场景初始化状态。

        服务端响应的 cmd 为 ``sceneIsInit`` 或 ``sceneNotInit``（**不是**请求的
        ``scene.getInitState``），因此这里按两个候选响应 cmd 等待，并归一化为 bool。

        :return: True 表示场景已初始化。响应到达时 ``RadioManager.scene_is_init``
            也会被同步更新
        """
        return self.send('scene.getInitState',
                         wait_cmd=['sceneIsInit', 'sceneNotInit'],
                         post_processor=lambda d: d.get('cmd') == 'sceneIsInit')

    def listAllMeshObjectInScene(self) -> SendResult[dict]:
        return self.send('scene.listAllMeshObjectInScene')

    def getObjectInfoById(self, objectId: str) -> SendResult[dict]:
        return self.send('scene.getObjectInfoById', data={'objectId': objectId})

    def removeObjectById(self, objectId: str) -> SendResult[dict]:
        return self.send('scene.removeObjectById', data={'objectId': objectId})

    def moveObjectById(self, objectId: str, position: typing.Tuple[float, float, float]) -> SendResult[dict]:
        return self.send('scene.moveObjectById',
                         data={'objectId': objectId,
                               'position': [position[0], position[1], position[2]]})

    def setObjectRadioMaterial(self, objectId: str, materialId: typing.Optional[str],
                               thickness_m: typing.Optional[float]) -> SendResult[dict]:
        return self.send('scene.setObjectRadioMaterial',
                         data={'objectId': objectId,
                               'materialId': materialId,
                               'thickness_m': thickness_m})

    def updateMeshViewMaterial(self, meshId: str,
                               viewMaterialChangeCommand: typing.Union[ViewMaterialChangeCommand, dict]) -> SendResult[dict]:
        """
        修改 mesh 的可视化材质（完整版指令）。

        :param meshId: 网格 ID（服务端在部分实现中记作 ``objectId``，键名以服务端为准）
        :param viewMaterialChangeCommand: 材质修改指令，:class:`ViewMaterialChangeCommand` 或 dict
        """
        return self.send('scene.updateMeshViewMaterial',
                         data={'meshId': meshId,
                               'viewMaterialChangeCommand':
                                   view_material_change_command_to_dict(viewMaterialChangeCommand)})

    def updateMeshViewMaterialSimple(self, meshId: str,
                                     viewMaterialChangeCommandSimple: typing.Union[ViewMaterialChangeCommandSimple, dict]) -> SendResult[dict]:
        """
        修改 mesh 的可视化材质（简化版指令）。

        :param meshId: 网格 ID（服务端在部分实现中记作 ``objectId``，键名以服务端为准）
        :param viewMaterialChangeCommandSimple: 材质修改指令，:class:`ViewMaterialChangeCommandSimple` 或 dict
        """
        return self.send('scene.updateMeshViewMaterialSimple',
                         data={'meshId': meshId,
                               'viewMaterialChangeCommandSimple':
                                   view_material_change_command_simple_to_dict(viewMaterialChangeCommandSimple)})
