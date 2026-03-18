"""
前置钩子模块
功能：
    - 在请求发送前执行的操作
    - 例如：动态签名、请求头注入、参数加密等
    - 所有钩子函数接收 request_data(dict) 参数
"""

import time
from utils.logger import log
from utils.encryptor import Encryptor


def add_timestamp_hook(request_data: dict):
    """
    前置钩子：自动在请求体中注入时间戳
    适用于需要时间戳防重放的接口
    """
    if request_data.get("json") and isinstance(request_data["json"], dict):
        request_data["json"]["timestamp"] = str(int(time.time()))
        log.debug("[前置钩子] 已注入时间戳")


def add_sign_hook(secret: str):
    """
    前置钩子工厂：生成自动签名钩子
    :param secret: 签名密钥
    :return: 钩子函数
    """
    def _hook(request_data: dict):
        params = request_data.get("json") or request_data.get("params") or {}
        if params and isinstance(params, dict):
            sign = Encryptor.sign(params, secret)
            if request_data.get("json"):
                request_data["json"]["sign"] = sign
            elif request_data.get("params"):
                request_data["params"]["sign"] = sign
            log.debug(f"[前置钩子] 已注入签名: {sign}")
    return _hook


def add_trace_id_hook(request_data: dict):
    """
    前置钩子：自动注入TraceId请求头，便于链路追踪
    """
    import uuid
    trace_id = str(uuid.uuid4()).replace("-", "")
    if not request_data.get("headers"):
        request_data["headers"] = {}
    request_data["headers"]["X-Trace-Id"] = trace_id
    log.debug(f"[前置钩子] 已注入TraceId: {trace_id}")


def add_content_type_hook(content_type: str = "application/json"):
    """
    前置钩子工厂：自动设置Content-Type
    :param content_type: 内容类型
    """
    def _hook(request_data: dict):
        if not request_data.get("headers"):
            request_data["headers"] = {}
        request_data["headers"]["Content-Type"] = content_type
        log.debug(f"[前置钩子] 已设置Content-Type: {content_type}")
    return _hook
