import concurrent.futures
import typing

from .airplane_core import AirplaneCore
from .http_layer import send_cmd, send_cmd_volatile


class AirplaneController(AirplaneCore):
    """
    无人机控制
    此类包含控制单个无人机的所有指令
    """
    count: int = 1

    _send_cmd_fn = send_cmd

    _executor = concurrent.futures.ThreadPoolExecutor(max_workers=10)

    def use_fast_mode(self, fast_mode=True, future_mode=True):
        """
        设置命令是否使用非阻塞模式

        同步阻塞模式（默认）：use_fast_mode(fast_mode=False, future_mode=False)
        同步非阻塞模式：use_fast_mode(fast_mode=True, future_mode=False)
        异步模式（用于asyncio）：use_fast_mode(fast_mode=False, future_mode=True)

        :param fast_mode: 是否使用快速模式（不等待命令完成立即返回）
        :param future_mode: 是否使用 Future 模式（返回 Future 对象以便在asyncio环境下异步等待返回）
        :return:
        """
        if not future_mode:
            if fast_mode:
                # https://stackoverflow.com/questions/55527175/how-do-i-remove-implicit-passing-of-self-in-python-class
                self._send_cmd_fn = send_cmd_volatile
            else:
                self._send_cmd_fn = send_cmd
            pass
        else:
            if fast_mode:
                self._send_cmd_fn = self._send_cmd_future_volatile
            else:
                self._send_cmd_fn = self._send_cmd_future

    def _send_cmd_future_volatile(self, s):
        return self._executor.submit(send_cmd_volatile, s)

    def _send_cmd_future(self, s):
        return self._executor.submit(send_cmd, s)

    def _next_count(self):
        self.count = self.count + 2
        return self.count

    def _prepare_command(self, command: str) -> str:
        return self.keyName + ' ' + str(self._next_count()) + ' ' + command

    def _send_cmd(self, command: str) -> str:
        f = self._send_cmd_fn
        arg = self._prepare_command(command)
        # 统一处理：如果是 bound method，直接调用；
        # 如果调用失败（通常是因为它是被 Python 自动绑定的外部函数，不接受 self），
        # 则尝试调用其原始函数 __func__ 或直接调用。
        try:
            return f(arg)
        except TypeError as e:
            # 如果是 bound method 且报错 "takes 1 positional argument but 2 were given"
            if hasattr(f, "__func__"):
                return f.__func__(arg)
            # 如果是 unbound method 且报错 "missing 1 required positional argument: 's'"
            # 或者其他情况，尝试传入 self
            try:
                return f(self, arg)
            except:
                raise e

    def make_speed_string(self, speed: typing.Optional[int] = None):
        if speed is None:
            return ""
        else:
            return f" {speed}"

    def mode(self, mode: int):
        """
        控制无人机飞行模式
        在 goto 命令之前传 mode 4
        :param mode: 1,2,3,4
        :return:
        """
        self.airplane_mode(mode)
        pass

    def takeoff(self, high: int, speed: typing.Optional[int] = None):
        """
        控制无人机起飞
        :param high: 起飞到指定高度
        :param speed:
        :return:
        """
        return self._send_cmd(f"takeoff {high}" + self.make_speed_string(speed))

    def land(self, speed: typing.Optional[int] = None):
        """
        控制无人机降落
        """
        return self._send_cmd(f"land" + self.make_speed_string(speed))

    def emergency(self):
        """停桨"""
        return self._send_cmd(f"emergency")

    def up(self, distance: int, speed: typing.Optional[int] = None):
        """
        向上移动
        :param distance:移动距离（厘米）
        :param speed:
        """
        return self._send_cmd(f"up {distance}" + self.make_speed_string(speed))

    def down(self, distance: int, speed: typing.Optional[int] = None):
        """
        向下移动
        :param distance:移动距离（厘米）
        :param speed:
        """
        return self._send_cmd(f"down {distance}" + self.make_speed_string(speed))

    def forward(self, distance: int, speed: typing.Optional[int] = None):
        """
        The forward function moves the drone forward by a specified distance (meters).

        向前移动
        :param distance:移动距离（厘米）
        :param speed:

        :param self: Access variables that belongs to the class
        :param distance:int: Specify the distance to move
        :return: The string &quot;ok&quot; if the command was successful
        :doc-author: Jeremie
        """
        return self._send_cmd(f"forward {distance}" + self.make_speed_string(speed))

    def back(self, distance: int, speed: typing.Optional[int] = None):
        """
        向后移动
        :param distance:移动距离（厘米）
        :param speed:
        """
        return self._send_cmd(f"back {distance}" + self.make_speed_string(speed))

    def left(self, distance: int, speed: typing.Optional[int] = None):
        """
        向左移动
        :param distance:移动距离（厘米）
        :param speed:
        """
        return self._send_cmd(f"left {distance}" + self.make_speed_string(speed))

    def right(self, distance: int, speed: typing.Optional[int] = None):
        """
        向右移动
        :param distance:移动距离（厘米）
        :param speed:
        """
        return self._send_cmd(f"right {distance}" + self.make_speed_string(speed))

    def goto(self, x: int, y: int, h: int, speed: typing.Optional[int] = None):
        """
        控制无人机到达指定位置
        :param x: x轴方向位置（厘米）
        :param y: y轴方向位置（厘米）
        :param h: 高度（厘米）
        :param speed:
        """
        return self._send_cmd(f"goto {x} {y} {h}" + self.make_speed_string(speed))

    def flip(self, direction: str):
        """
        flip函数用于控制无人机翻滚
        :param direction: 翻滚方向（f前 b后 l左 r右）
        """
        return self._send_cmd(f"flip {direction} 1")

    def flip_forward(self):
        """向前做翻转（翻跟头）动作
        """
        self.flip("f")
        pass

    def flip_back(self):
        """向后做翻转（翻跟头）动作
        """
        self.flip("b")
        pass

    def flip_left(self):
        """向左做翻转（翻跟头）动作
        """
        self.flip("l")
        pass

    def flip_right(self):
        """向右做翻转（翻跟头）动作
        """
        self.flip("r")
        pass

    def rotate(self, degree: int, speed: typing.Optional[int] = None):
        """
        控制无人机旋转
        :param degree: 自转方向和角度（正数顺时针，负数逆时针，单位为度数）
        :param speed:
        """
        return self._send_cmd(f"rotate {degree}" + self.make_speed_string(speed))

    def cw(self, degree: int, speed: typing.Optional[int] = None):
        """
        控制无人机顺时针自转
        :param degree: 自转角度度数
        :param speed:
        """
        return self._send_cmd(f"cw {degree}" + self.make_speed_string(speed))

    def ccw(self, degree: int, speed: typing.Optional[int] = None):
        """
        控制无人机逆时针自转
        :param degree: 自转角度度数
        :param speed:
        """
        return self._send_cmd(f"ccw {degree}" + self.make_speed_string(speed))

    def high(self, high: int, speed: typing.Optional[int] = None):
        """
        控制无人机飞行高度
        :param high: 飞行到指定高度
        :param speed:
        :return:
        """
        return self._send_cmd(f"high {high}" + self.make_speed_string(speed))

    def speed(self, speed: int):
        """
        设置无人机飞行速度
        :param speed: 飞行速度（0-200厘米/秒）
        """
        return self._send_cmd(f"setSpeed {speed}")

    def led(self, r: int, g: int, b: int):
        """
        控制无人机灯光为指定颜色
        :param r: 灯光颜色R通道
        :param g: 灯光颜色G通道
        :param b: 灯光颜色B通道
        """
        return self._send_cmd(f"light {r} {g} {b}")

    def bln(self, r: int, g: int, b: int):
        """
        控制无人机灯光，呼吸灯
        :param r: 灯光颜色R通道
        :param g: 灯光颜色G通道
        :param b: 灯光颜色B通道
        """
        return self._send_cmd(f"bln {r} {g} {b}")

    def rainbow(self, r: int, g: int, b: int):
        """
        控制无人机灯光，七彩变换
        :param r: 灯光颜色R通道
        :param g: 灯光颜色G通道
        :param b: 灯光颜色B通道
        """
        return self._send_cmd(f"rainbow {r} {g} {b}")

    def airplane_mode(self, mode: int):
        """
        设置无人机飞行模式
        :param mode: 1,2,3,4
        :return:
        """
        return self._send_cmd(f"airplane_mode {mode}")

    def stop(self):
        """
        控制无人机悬停
        """
        return self.hover()

    def hover(self):
        """
        控制无人机悬停
        """
        return self._send_cmd(f"hover")

    pass
