"""
调试 / 连通性 / 服务自描述 相关 API 模块。

对应服务端 ``RadioRelaySocketServerBase.ts``（TableName = ``base``）。

服务端的 ``ApiKeyList`` 同时注册了两套名字：

- ``ping`` / ``base.ping``
- ``listApi`` / ``base.listApi``

其中顶层 ``listApi`` 走服务端特殊分支，响应 cmd 为 ``listApiResult``；而
``base.listApi`` 走常规分支，响应 cmd 为 ``listApi``。两者的响应都带 ``apiList``
字段，故本模块统一按 ``apiList`` 取值。
"""

from __future__ import annotations

import typing

from .api_module import ApiModule, SendResult


class DebugApi(ApiModule):
    """
    调试与连通性指令集。

    通过 ``rm.debugApi`` 访问::

        rm.debugApi.ping()
        rm.debugApi.listApi()

    也可用 ``rm.ping()`` 直接 ping。
    """

    def ping(self) -> SendResult[dict]:
        """Ping 远端，等待 ``pong`` 回复（服务端支持顶层 ``ping`` 与 ``base.ping``）。"""
        return self.send('ping', wait_cmd='pong')

    def listApi(self) -> SendResult[typing.List[str]]:
        """
        列出服务端支持的全部 API（cmd 名列表）。

        可用它核对当前客户端与服务端的接口是否一致，例如检查服务端是否已提供
        ``visionDraw.*`` / ``fly.flyCmd`` 等指令。
        """
        return self.send('base.listApi', post_processor=lambda d: d.get('apiList') or [])
