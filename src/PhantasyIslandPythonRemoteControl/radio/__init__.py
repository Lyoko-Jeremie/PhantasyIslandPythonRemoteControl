"""
无线电遥控客户端（socket.io 通道）。

按领域拆分的 API 模块（与真实服务端
``PhantasyEngine/src/Radio/RadioRelaySocket`` 的 ApiTable 分组一一对应）：

===============  ============================  ==============================
子模块            访问方式                       说明
===============  ============================  ==============================
DebugApi         ``rm.debugApi``               连通性与服务自描述
SceneApi         ``rm.sceneApi``               场景对象查询与管理
FlyApi           ``rm.flyApi``                 飞行器查询、摇杆、飞行指令与相机图像
RadioApi         ``rm.radioApi``               电磁材质与链路可达性
RestrictedAreaApi ``rm.restrictedAreaApi``      无线电禁区（电子围栏）
VisionDrawApi    ``rm.visionDrawApi``          可编程可视化对象与分组
===============  ============================  ==============================

典型用法::

    from PhantasyIslandPythonRemoteControl.radio import RadioManager, as_sync, JoyStickInput

    rm = RadioManager()
    rm.connect()

    # 一次性摇杆输入
    rm.flyApi.setJoyStickInput('FH0C:COM3', JoyStickInput(vx=0.5))

    # 飞行指令
    rm.flyApi.flyCmd('FH0C:COM3', FlyCmd(cmd=FlyCmdEnum.takeoff, h=100))
    rm.flyApi.flyCmd('FH0C:COM3', FlyCmd(cmd='goto', x=100, y=200, h=150))

    print(as_sync(rm.radioApi.listRadioLocalObjectsIds()))
    print(as_sync(rm.sceneApi.getInitState()))
"""

from .wait_token import WaitToken
from .api_module import (
    ApiModule,
    AsyncResult,
    SendResult,
    SyncResult,
    TokenResult,
    as_awaitable,
    as_sync,
    as_token,
)
from .radio_manager import RadioManager

from .api_debug import DebugApi
from .api_scene import SceneApi
from .api_fly import FlyApi
from .api_radio import RadioApi, ReachabilityShowConfigLike
from .api_restricted_area import (
    EulerLike,
    EulerOrder,
    QuaternionLike,
    RestrictedAreaApi,
    RestrictedAreaData,
    RestrictedAreaType,
    RotationLike,
    restricted_area_data_from_dict,
    restricted_area_data_list_from_dict,
)
from .api_vision_draw import VisionDrawApi

from .type_def import (
    CheckReachabilityRequest,
    JoyStickInput,
    RadioCheckOptions,
    RadioMaterialProperties,
    UpdateMeshRadioMaterialRequest,
    UpdateObjectPosRequest,
    XYZ,
    check_reachability_request_from_dict,
    joystick_input_from_dict,
    radio_check_options_from_dict,
    radio_material_properties_from_dict,
    update_mesh_radio_material_request_from_dict,
    update_object_pos_request_from_dict,
    xyz_from_list,
)
from .type_def_fly_cmd import (
    FlyCmd,
    FlyCmdEnum,
    FlyObjectInfo,
    FlyObjectXYHR,
    fly_cmd_from_dict,
    fly_object_info_from_dict,
    fly_object_info_list_from_dict,
    fly_object_xyhr_from_dict,
)
from .type_def_radio_result import (
    CheckReachabilityShowConfig,
    CheckReachabilityShowConfigExtend,
    MultipathPathReflectionInfo,
    ObstacleInfo,
    ObstacleType,
    RadioCheckResult,
    RadioReachabilityShowConfig,
    check_reachability_show_config_to_dict,
    multipath_path_reflection_info_from_dict,
    obstacle_info_from_dict,
    radio_check_result_from_dict,
)
from .type_def_vision_draw import (
    VisionDrawGroupUpdateParams,
    VisionDrawObjectData,
    VisionDrawObjectParams,
    vision_draw_group_update_params_to_dict,
    vision_draw_object_data_from_dict,
    vision_draw_object_data_list_from_dict,
    vision_draw_object_params_from_dict,
    vision_draw_object_params_to_dict,
)
from .type_def_view import (
    ViewMaterialChangeCommand,
    ViewMaterialChangeCommandSimple,
    view_material_change_command_from_dict,
    view_material_change_command_simple_from_dict,
    view_material_change_command_simple_to_dict,
    view_material_change_command_to_dict,
)
from .radio_material_database import PRESET_MATERIALS, get_preset_material

__all__ = [
    # 客户端与基类
    'RadioManager', 'ApiModule', 'WaitToken',
    'SendResult', 'SyncResult', 'TokenResult', 'AsyncResult',
    'as_sync', 'as_token', 'as_awaitable',
    # 子 API 模块
    'DebugApi', 'SceneApi', 'FlyApi', 'RadioApi', 'RestrictedAreaApi', 'VisionDrawApi',
    # 基础类型
    'XYZ',
    'RadioCheckOptions', 'CheckReachabilityRequest',
    'UpdateObjectPosRequest', 'UpdateMeshRadioMaterialRequest',
    'RadioMaterialProperties', 'JoyStickInput',
    'xyz_from_list', 'radio_check_options_from_dict',
    'check_reachability_request_from_dict', 'update_object_pos_request_from_dict',
    'update_mesh_radio_material_request_from_dict', 'radio_material_properties_from_dict',
    'joystick_input_from_dict',
    # 飞行控制类型
    'FlyCmd', 'FlyCmdEnum', 'FlyObjectInfo', 'FlyObjectXYHR',
    'fly_cmd_from_dict', 'fly_object_info_from_dict',
    'fly_object_info_list_from_dict', 'fly_object_xyhr_from_dict',
    # 链路检查结果类型
    'ObstacleType', 'ObstacleInfo', 'MultipathPathReflectionInfo', 'RadioCheckResult',
    'RadioReachabilityShowConfig', 'CheckReachabilityShowConfigExtend', 'CheckReachabilityShowConfig',
    'ReachabilityShowConfigLike',
    'obstacle_info_from_dict', 'multipath_path_reflection_info_from_dict',
    'radio_check_result_from_dict', 'check_reachability_show_config_to_dict',
    # 禁区类型
    'EulerOrder', 'EulerLike', 'QuaternionLike', 'RotationLike', 'RestrictedAreaType',
    'RestrictedAreaData', 'restricted_area_data_from_dict', 'restricted_area_data_list_from_dict',
    # 可视化绘制类型
    'VisionDrawObjectParams', 'VisionDrawObjectData', 'VisionDrawGroupUpdateParams',
    'vision_draw_object_params_from_dict', 'vision_draw_object_params_to_dict',
    'vision_draw_object_data_from_dict', 'vision_draw_object_data_list_from_dict',
    'vision_draw_group_update_params_to_dict',
    # 视图材质类型
    'ViewMaterialChangeCommand', 'ViewMaterialChangeCommandSimple',
    'view_material_change_command_from_dict', 'view_material_change_command_simple_from_dict',
    'view_material_change_command_to_dict', 'view_material_change_command_simple_to_dict',
    # 预置材质库
    'PRESET_MATERIALS', 'get_preset_material',
]
