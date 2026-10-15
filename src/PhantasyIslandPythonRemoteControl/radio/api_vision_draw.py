"""
视觉绘制（VisionDraw）相关 API 模块。

对应 TypeScript 的 ``RadioRelaySocket/client/api/visionDraw.ts``，
用于在远端场景中创建 / 更新 / 删除可编程可视化对象与分组（调试与可视化用途）。
"""

from __future__ import annotations

import typing

from .api_module import ApiModule, SendResult
from .type_def import XYZ
from .type_def_vision_draw import (
    Quaternion,
    VisionDrawGroupUpdateParams,
    VisionDrawObjectData,
    VisionDrawObjectParams,
    vision_draw_group_update_params_to_dict,
    vision_draw_object_data_from_dict,
    vision_draw_object_data_list_from_dict,
    vision_draw_object_params_to_dict,
)


class VisionDrawApi(ApiModule):
    """
    视觉绘制指令集。

    通过 ``rm.visionDrawApi`` 访问::

        rm.visionDrawApi.createObject(VisionDrawObjectParams(
            type='cube', id='marker_A', size=(3, 3, 3),
            position=(0, 15, 0), color='#00aaff', opacity=0.9,
        ))
    """

    # ---- 对象：创建 / 更新 / 删除 / 查询 ----

    def createObject(self, params: typing.Union[VisionDrawObjectParams, dict]) -> SendResult[VisionDrawObjectData]:
        """
        创建一个可视化对象。

        :param params: 对象参数，创建时 ``type`` 必填
        :return: 创建后的对象数据（含服务端生成的 ``id``）
        """
        return self.send('visionDraw.createObject', data={
            'params': vision_draw_object_params_to_dict(params),
        }, post_processor=vision_draw_object_data_from_dict)

    def updateObject(self, id: str,
                     params: typing.Union[VisionDrawObjectParams, dict]) -> SendResult[VisionDrawObjectData]:
        """
        更新一个可视化对象，只需传需要修改的字段。

        :param id: 对象 ID
        :param params: 需要修改的参数
        :return: 更新后的对象数据
        """
        return self.send('visionDraw.updateObject', data={
            'id': id,
            'params': vision_draw_object_params_to_dict(params),
        }, post_processor=vision_draw_object_data_from_dict)

    def removeObject(self, id: str) -> SendResult[bool]:
        """删除一个可视化对象。"""
        return self.send('visionDraw.removeObject', data={
            'id': id,
        }, post_processor=lambda d: d.get('result'))

    def getObject(self, id: str) -> SendResult[VisionDrawObjectData]:
        """获取一个可视化对象的当前数据。"""
        return self.send('visionDraw.getObject', data={
            'id': id,
        }, post_processor=vision_draw_object_data_from_dict)

    # ---- 分组：创建 / 更新 / 删除 / 查询 ----

    def createGroup(self, groupId: str,
                    paramsList: typing.Sequence[typing.Union[VisionDrawObjectParams, dict]],
                    ) -> SendResult[typing.List[VisionDrawObjectData]]:
        """
        批量创建一组可视化对象。

        :param groupId: 分组 ID
        :param paramsList: 每个对象的参数列表，其中 ``type`` 必填
        :return: 创建后的对象数据列表
        """
        return self.send('visionDraw.createGroup', data={
            'groupId': groupId,
            'paramsList': [vision_draw_object_params_to_dict(p) for p in paramsList],
        }, post_processor=vision_draw_object_data_list_from_dict)

    def updateGroup(self, groupId: str,
                    params: typing.Union[VisionDrawGroupUpdateParams, dict]) -> SendResult[bool]:
        """
        批量更新分组内所有对象的公共属性（颜色 / 不透明度 / 可见性 / 缩放）。

        :param groupId: 分组 ID
        :param params: 需要批量修改的属性
        """
        return self.send('visionDraw.updateGroup', data={
            'groupId': groupId,
            'params': vision_draw_group_update_params_to_dict(params),
        }, post_processor=lambda d: d.get('result'))

    def removeGroup(self, groupId: str) -> SendResult[bool]:
        """删除整个分组及其中的所有对象。"""
        return self.send('visionDraw.removeGroup', data={
            'groupId': groupId,
        }, post_processor=lambda d: d.get('result'))

    def getGroup(self, groupId: str) -> SendResult[typing.List[VisionDrawObjectData]]:
        """获取分组内的所有对象数据。"""
        return self.send('visionDraw.getGroup', data={
            'groupId': groupId,
        }, post_processor=vision_draw_object_data_list_from_dict)

    def cloneGroup(self, sourceGroupId: str, newGroupId: str,
                   offset: typing.Optional[XYZ] = None,
                   ) -> SendResult[typing.List[VisionDrawObjectData]]:
        """
        克隆整个分组。

        :param sourceGroupId: 源分组 ID
        :param newGroupId: 新分组 ID
        :param offset: 可选的偏移量 ``(x, y, z)``，新分组整体平移
        :return: 新分组中的对象数据列表
        """
        return self.send('visionDraw.cloneGroup', data={
            'sourceGroupId': sourceGroupId,
            'newGroupId': newGroupId,
            'offset': None if offset is None else list(offset),
        }, post_processor=vision_draw_object_data_list_from_dict)

    def moveGroup(self, groupId: str, offset: XYZ) -> SendResult[bool]:
        """按偏移量移动整个分组。"""
        return self.send('visionDraw.moveGroup', data={
            'groupId': groupId,
            'offset': list(offset),
        }, post_processor=lambda d: d.get('result'))

    def setGroupEnable(self, groupId: str, enable: bool) -> SendResult[bool]:
        """统一设置分组内所有对象的显示 / 隐藏。"""
        return self.send('visionDraw.setGroupEnable', data={
            'groupId': groupId,
            'enable': enable,
        }, post_processor=lambda d: d.get('result'))

    # ---- 对象：移动 / 变换 / 外观 ----

    def moveObject(self, id: str, offset: XYZ) -> SendResult[dict]:
        """按偏移量移动对象。

        :return: ``{'id': ..., 'position': [...]}``
        """
        return self.send('visionDraw.moveObject', data={
            'id': id,
            'offset': list(offset),
        }, post_processor=lambda d: d.get('data'))

    def setObjectPosition(self, id: str, position: XYZ) -> SendResult[dict]:
        """设置对象位置。

        :return: ``{'id': ..., 'position': [...]}``
        """
        return self.send('visionDraw.setObjectPosition', data={
            'id': id,
            'position': list(position),
        }, post_processor=lambda d: d.get('data'))

    def setObjectRotation(self, id: str, rotation: Quaternion) -> SendResult[dict]:
        """设置对象旋转（四元数）。

        :return: ``{'id': ..., 'rotation': [...]}``
        """
        return self.send('visionDraw.setObjectRotation', data={
            'id': id,
            'rotation': list(rotation),
        }, post_processor=lambda d: d.get('data'))

    def setObjectScale(self, id: str, scale: XYZ) -> SendResult[dict]:
        """设置对象缩放。

        :return: ``{'id': ..., 'scale': [...]}``
        """
        return self.send('visionDraw.setObjectScale', data={
            'id': id,
            'scale': list(scale),
        }, post_processor=lambda d: d.get('data'))

    def setObjectColor(self, id: str, color: str) -> SendResult[dict]:
        """设置对象颜色。

        :param color: 十六进制颜色字符串，格式 ``#RRGGBB``
        :return: ``{'id': ..., 'color': ...}``
        """
        return self.send('visionDraw.setObjectColor', data={
            'id': id,
            'color': color,
        }, post_processor=lambda d: d.get('data'))

    def setObjectOpacity(self, id: str, opacity: float) -> SendResult[dict]:
        """设置对象不透明度。

        :param opacity: 范围 0~1
        :return: ``{'id': ..., 'opacity': ...}``
        """
        return self.send('visionDraw.setObjectOpacity', data={
            'id': id,
            'opacity': opacity,
        }, post_processor=lambda d: d.get('data'))

    def setObjectEnable(self, id: str, enable: bool) -> SendResult[dict]:
        """设置对象显示 / 隐藏。

        :return: ``{'id': ..., 'enable': ...}``
        """
        return self.send('visionDraw.setObjectEnable', data={
            'id': id,
            'enable': enable,
        }, post_processor=lambda d: d.get('data'))

    # ---- 分组归属 ----

    def addObjectToGroup(self, id: str, groupId: str) -> SendResult[dict]:
        """把已存在的对象加入分组。

        :return: ``{'id': ..., 'groupId': ...}``
        """
        return self.send('visionDraw.addObjectToGroup', data={
            'id': id,
            'groupId': groupId,
        }, post_processor=lambda d: d.get('data'))

    def removeObjectFromGroup(self, id: str) -> SendResult[dict]:
        """把对象从所属分组中移出。

        :return: ``{'id': ..., 'groupId': None}``
        """
        return self.send('visionDraw.removeObjectFromGroup', data={
            'id': id,
        }, post_processor=lambda d: d.get('data'))

    # ---- 全局操作与序列化 ----

    def setAllEnable(self, enable: bool) -> SendResult[bool]:
        """统一设置所有可视化对象的显示 / 隐藏。"""
        return self.send('visionDraw.setAllEnable', data={
            'enable': enable,
        }, post_processor=lambda d: d.get('result'))

    def removeAll(self) -> SendResult[bool]:
        """删除所有可视化对象与分组。"""
        return self.send('visionDraw.removeAll', post_processor=lambda d: d.get('result'))

    def getGroupIds(self) -> SendResult[typing.List[str]]:
        """获取所有分组 ID。"""
        return self.send('visionDraw.getGroupIds', post_processor=lambda d: d.get('data'))

    def getAllJsonSerializable(self) -> SendResult[dict]:
        """
        获取全部可视化对象的可 JSON 序列化快照。

        :return: ``{'groups': {groupId: [对象...]}, 'standalone': [对象...]}``
        """
        return self.send('visionDraw.getAllJsonSerializable', post_processor=lambda d: d.get('data'))
