import asyncio
import threading
import time
import weakref
import typing
import math

import socketio

from .wait_token import WaitToken

from .api_debug import DebugApi
from .api_scene import SceneApi
from .api_fly import FlyApi
from .api_radio import RadioApi
from .api_restricted_area import RestrictedAreaApi
from .api_vision_draw import VisionDrawApi


class RadioManager:
    socketio: socketio.Client
    namespace: str

    scene_is_init: bool

    # ---- Sub-API 模块（按领域拆分的指令集） ----
    debugApi: DebugApi
    sceneApi: SceneApi
    flyApi: FlyApi
    radioApi: RadioApi
    restrictedAreaApi: RestrictedAreaApi
    visionDrawApi: VisionDrawApi

    # wait_cmd -> list[weakref.ref[WaitToken]]
    _pending_waiters: typing.Dict[str, typing.List[weakref.ReferenceType[WaitToken]]]
    _waiters_lock: threading.Lock

    #: 最近一次生成的请求时间基 ID（用于保证单调递增，见 create_msg_timestamp_id）
    _last_time_id: int

    def create_msg_timestamp_id(self):
        # a time base random number smaller than 52bt (JavaScript Number.MAX_SAFE_INTEGER)
        #
        # 注意：time.time() 在部分平台（如 Windows）只有毫秒级精度，乘 1e5 后
        # 同一毫秒内的多次调用会得到相同的 ID，导致后发请求被先发请求的响应
        # 误唤醒（或永远等不到自己的响应）。故此处保证 ID 严格单调递增。
        with self._waiters_lock:
            time_base_id = math.floor(time.time() * 1000 * 100)
            if time_base_id <= self._last_time_id:
                time_base_id = self._last_time_id + 1
            self._last_time_id = time_base_id
        return time_base_id
        # return math.floor(time.time() * 1000 * 100) % 100000000000000

    def __init__(self):
        self.socketio = socketio.Client()
        self.namespace = '/UserSide'
        self.scene_is_init = False
        self._pending_waiters = {}
        self._waiters_lock = threading.Lock()
        self._last_time_id = 0

        # 初始化 Sub-API 模块
        self.debugApi = DebugApi(self)
        self.sceneApi = SceneApi(self)
        self.flyApi = FlyApi(self)
        self.radioApi = RadioApi(self)
        self.restrictedAreaApi = RestrictedAreaApi(self)
        self.visionDrawApi = VisionDrawApi(self)
        pass

    def connect(self, url='http://127.0.0.1:60002', namespace='/UserSide'):
        self.namespace = namespace
        self.reset()
        # 必须在 connect 之前注册事件监听器，否则 wait=True 阻塞后 on('connect') 不会触发
        self._init_listener()
        self.socketio.connect(url, namespaces=[namespace], retry=True, wait=True)
        pass

    def reset(self):
        if self.socketio.connected:
            self.socketio.disconnect()
        self.scene_is_init = False
        pass

    def _init_listener(self):
        ns = self.namespace

        # 等价于 JS 的 socket.on('connect', () => { ... })
        @self.socketio.on('connect', namespace=ns)
        def on_connect():
            print('[RadioManager] connected')
            self._check_scene_status()

        # 等价于 JS 的 socket.on('disconnect', () => { ... })
        @self.socketio.on('disconnect', namespace=ns)
        def on_disconnect():
            print('[RadioManager] disconnected')
            self.scene_is_init = False

        # 等价于 JS 的 socket.on('message', (data) => { ... })
        @self.socketio.on('message', namespace=ns)
        def on_message(data):
            print(f'[RadioManager] message: {data}')
            self.msg_dispatch(data)

        pass

    def _check_scene_status(self):
        self._send('ping')
        self._send('scene.getInitState')
        pass

    def ping(self):
        return self._send_and_wait_sync('ping', wait_cmd='pong')

    def _send(self, cmd: str, data: dict = None):
        # 等价于 JS 的 socket.emit('message', data)
        msg = {'cmd': cmd}
        if data:
            msg.update(data)
        self.socketio.emit('message', msg, namespace=self.namespace)
        pass

    # ---- 请求-响应: 核心 ----

    def _send_with_token(self, cmd: str, data: tuple = None,
                         wait_cmd: typing.Union[str, typing.Sequence[str]] = None,
                         post_processor: typing.Callable[[dict], typing.Any] = None, ) -> WaitToken:
        """
        发送命令并返回一个 WaitToken，调用方自行决定如何等待。

        RadioManager 仅持有 token 的弱引用；当调用方丢弃 token 时，
        弱引用自动失效，不会在本类中累积状态。

        :param cmd:      要发送的命令
        :param data:     附加数据
        :param wait_cmd: 期望的响应命令名，默认等同于 cmd。
                         也可传入多个候选命令名（如 ``scene.getInitState`` 的服务端响应
                         cmd 为 ``sceneIsInit`` / ``sceneNotInit`` 二者之一），
                         任一候选 cmd 的响应都会唤醒同一个令牌
        :return:         WaitToken 实例
        """
        if wait_cmd is None:
            wait_cmds: typing.List[str] = [cmd]
        elif isinstance(wait_cmd, str):
            wait_cmds = [wait_cmd]
        else:
            wait_cmds = list(wait_cmd)
        if not wait_cmds:
            wait_cmds = [cmd]

        time_base_id = self.create_msg_timestamp_id()

        token = WaitToken(wait_cmds[0], time_base_id)

        if post_processor is not None:
            token.set_post_processor(post_processor)

        # 注册弱引用（先注册再发送，避免响应在注册前到达）
        # 多个候选 cmd 共享同一个 token，因此需要在每个 cmd 下都登记一份引用
        ref = weakref.ref(token)
        with self._waiters_lock:
            for wait_cmd_name in wait_cmds:
                self._pending_waiters.setdefault(wait_cmd_name, []).append(ref)

        msg = {
            'timestampIdPython': time_base_id,
        }
        if data:
            msg.update(data)
            pass

        # remove None from data root level, to avoid sending unnecessary fields
        msg = {k: v for k, v in msg.items() if v is not None}

        self._send(cmd, msg)
        return token

    # ---- 请求-响应: 便捷方法 ----

    def _send_and_wait_sync(self, cmd: str, data: tuple = None,
                            wait_cmd: typing.Union[str, typing.Sequence[str]] = None,
                            timeout: float = 3.0,
                            post_processor: typing.Callable[[dict], typing.Any] = None,
                            ) -> typing.Optional[dict]:
        """
        发送命令并同步阻塞等待响应。

        :return: 响应 dict，超时返回 None
        """
        token = self._send_with_token(cmd, data, wait_cmd, post_processor=post_processor)
        return token.wait(timeout=timeout)

    def _send_and_wait_token(self, cmd: str, data: tuple = None,
                             wait_cmd: typing.Union[str, typing.Sequence[str]] = None,
                             post_processor: typing.Callable[[dict], typing.Any] = None,
                             ) -> WaitToken:
        """
        发送命令并同步阻塞等待响应。

        :return: WaitToken 实例，调用方可自行决定如何等待
        """
        token = self._send_with_token(cmd, data, wait_cmd, post_processor=post_processor)
        return token

    async def _send_and_wait_async(self, cmd: str, data: tuple = None,
                                   wait_cmd: typing.Union[str, typing.Sequence[str]] = None,
                                   timeout: float = 3.0,
                                   post_processor: typing.Callable[[dict], typing.Any] = None,
                                   ) -> typing.Optional[dict]:
        """
        发送命令并异步等待响应。

        :return: 响应 dict，超时返回 None
        """
        token = self._send_with_token(cmd, data, wait_cmd, post_processor=post_processor)
        try:
            return await asyncio.wait_for(token, timeout=timeout)
        except asyncio.TimeoutError:
            return None

    # ---- 弱引用分发 ----

    def _notify_waiters(self, cmd: str, data: dict) -> bool:
        """
        尝试唤醒与 cmd + timestampIdPython 精确匹配的 WaitToken。
        顺便清理已被 GC 回收的死引用。

        :return: True 表示有 token 被唤醒，False 表示无人等待
        """
        timestamp_id = data.get('timestampIdPython')

        with self._waiters_lock:
            refs = self._pending_waiters.get(cmd)
            if not refs:
                return False

            surviving = []
            matched = False
            for ref in refs:
                token = ref()
                if token is None:
                    continue  # 已被 GC，跳过
                if not matched and timestamp_id is not None and token.time_base_id == timestamp_id:
                    token.complete(data)
                    matched = True  # 精确匹配，不保留到 surviving
                else:
                    surviving.append(ref)

            if surviving:
                self._pending_waiters[cmd] = surviving
            else:
                self._pending_waiters.pop(cmd, None)

            return matched

    def msg_dispatch(self, data):
        cmd = data.get('cmd', None)

        # 优先唤醒正在同步/异步等待此 cmd 的调用者
        if self._notify_waiters(cmd, data):
            return

        match cmd:
            case None:
                # TODO maybe a error catch
                print(f'[RadioManager] received message without cmd: {data}')
                pass
            case 'pong':
                pass
            case 'sceneReset':
                self._on_scene_reset(data)
            case 'sceneNotInit':
                self._on_scene_reset(data)
            case 'sceneInit':
                self._on_scene_init(data)
            case 'sceneIsInit':
                self._on_scene_init(data)
            case 'controlContinueService.StateChange':
                # 连续控制服务的启停广播：本库不实现 controlContinueService 这一组 API，
                # 这里静默忽略，避免刷 "unknown cmd" 日志
                pass
            case _:
                print(f'[RadioManager] unknown cmd: {cmd}, data: {data}')

    # ---- cmd handlers ----

    def _on_scene_reset(self, data):
        print(f'[RadioManager] handle sceneReset: {data}')
        self.scene_is_init = False

    def _on_scene_init(self, data):
        print(f'[RadioManager] handle sceneInit: {data}')
        self.scene_is_init = True
