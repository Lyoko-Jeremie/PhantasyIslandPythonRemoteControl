"""
飞行器相关 API 模块。
"""

from __future__ import annotations

import typing

from .api_module import ApiModule, SendResult
from .type_def import JoyStickInput
from .type_def_fly_cmd import FlyCmd


class FlyApi(ApiModule):

    def listFlyObject(self) -> SendResult[dict]:
        """列出场景中所有可操控飞行器。

        返回响应 dict，其中 ``flyObjectList`` 为飞行器信息列表；
        可用 :func:`~.type_def_fly_cmd.fly_object_info_list_from_dict` 解析为
        :class:`~.type_def_fly_cmd.FlyObjectInfo` 列表。
        """
        return self.send('fly.listFlyObject')

    def getFlyObjectInfo(self, keyName: str) -> SendResult[dict]:
        """获取指定飞行器的信息（位置 / 姿态 / 起降与停止状态）。

        返回响应 dict，其中 ``flyObjectInfo`` 可用
        :func:`~.type_def_fly_cmd.fly_object_info_from_dict` 解析为
        :class:`~.type_def_fly_cmd.FlyObjectInfo`。
        """
        return self.send('fly.getFlyObjectInfo', data={'keyName': keyName})

    def getFlyObjectCameraImageDown(self, keyName: str) -> SendResult[dict]:
        """获取飞行器下视相机的图像数据（响应中的 ``imageData``，base64 字符串）。"""
        return self.send('fly.getFlyObjectCameraImageDown', data={'keyName': keyName})

    def getFlyObjectCameraImageFront(self, keyName: str) -> SendResult[dict]:
        """获取飞行器前视相机的图像数据（响应中的 ``imageData``，base64 字符串）。"""
        return self.send('fly.getFlyObjectCameraImageFront', data={'keyName': keyName})

    # ---- 深度图 ----
    #
    # 与 imageData 一样，深度数据也是通过响应 dict 传递：
    #   - DepthImage*：响应字段 ``imageData``，为深度图的 base64 编码图像，
    #     可用 ``image_process.read_b64_img(resp['imageData'])`` 解码
    #   - Depth32*：响应字段 ``f32ArrayString``，为 base64 编码的 float32 深度数组，
    #     可用 ``image_process.decode_base64_float32(resp['f32ArrayString'])`` 解码

    def getFlyObjectCameraDepthImageDown(self, keyName: str) -> SendResult[dict]:
        """获取飞行器下视相机的深度图像数据（响应中的 ``imageData``）。"""
        return self.send('fly.getFlyObjectCameraDepthImageDown', data={'keyName': keyName})

    def getFlyObjectCameraDepth32Down(self, keyName: str) -> SendResult[dict]:
        """获取飞行器下视相机的 float32 深度数组数据（响应中的 ``f32ArrayString``）。"""
        return self.send('fly.getFlyObjectCameraDepth32Down', data={'keyName': keyName})

    def getFlyObjectCameraDepthImageFront(self, keyName: str) -> SendResult[dict]:
        """获取飞行器前视相机的深度图像数据（响应中的 ``imageData``）。"""
        return self.send('fly.getFlyObjectCameraDepthImageFront', data={'keyName': keyName})

    def getFlyObjectCameraDepth32Front(self, keyName: str) -> SendResult[dict]:
        """获取飞行器前视相机的 float32 深度数组数据（响应中的 ``f32ArrayString``）。"""
        return self.send('fly.getFlyObjectCameraDepth32Front', data={'keyName': keyName})

    # ---- 控制 ----

    def setJoyStickInput(self, keyName: str, input: JoyStickInput) -> SendResult[bool]:
        """
        下发摇杆输入，用于实时手动控制。

        :param keyName: 飞行器键名
        :param input: 摇杆输入，各分量范围 -1~1
        :return: 服务端返回的 ``result``

        示例::

            rm.flyApi.setJoyStickInput('FH0C:COM3', JoyStickInput(vx=0.5, yawRate=-0.2))
        """
        return self.send('fly.setJoyStickInput', data={
            'keyName': keyName,
            'input': _joystick_input_to_dict(input),
        }, post_processor=lambda d: d.get('result'))

    def flyCmd(self, keyName: str, flyCmd: FlyCmd) -> SendResult[bool]:
        """
        下发飞行控制指令（起飞 / 降落 / 定点 / 移动 / 旋转 / 灯光等）。

        :param keyName: 飞行器键名
        :param flyCmd: 飞行控制指令，见 :class:`~.type_def_fly_cmd.FlyCmd`
        :return: 服务端返回的 ``result``

        示例::

            rm.flyApi.flyCmd('FH0C:COM3', FlyCmd(cmd=FlyCmdEnum.takeoff, h=100))
            rm.flyApi.flyCmd('FH0C:COM3', FlyCmd(cmd='goto', x=100, y=200, h=150, speed=80))
        """
        return self.send('fly.flyCmd', data={
            'keyName': keyName,
            'flyCmd': _fly_cmd_to_dict(flyCmd),
        }, post_processor=lambda d: d.get('result'))


# ---------------------------------------------------------------------------
# 序列化辅助：dataclass -> 可直接 JSON 发送的 dict
# ---------------------------------------------------------------------------

def _joystick_input_to_dict(input: typing.Union[JoyStickInput, dict]) -> dict:
    """将 :class:`JoyStickInput` 或 dict 归一化为可发送的 dict。"""
    if isinstance(input, JoyStickInput):
        return input.to_dict()
    if isinstance(input, dict):
        return dict(input)
    raise TypeError(f"input must be JoyStickInput or dict, got {type(input).__name__}")


def _fly_cmd_to_dict(fly_cmd: typing.Union[FlyCmd, dict]) -> dict:
    """将 :class:`FlyCmd` 或 dict 归一化为可发送的 dict。"""
    if isinstance(fly_cmd, FlyCmd):
        return fly_cmd.to_dict()
    if isinstance(fly_cmd, dict):
        return dict(fly_cmd)
    raise TypeError(f"flyCmd must be FlyCmd or dict, got {type(fly_cmd).__name__}")
