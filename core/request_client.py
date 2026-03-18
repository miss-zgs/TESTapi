"""
HTTP请求客户端（核心模块）
功能：
    - 封装GET/POST/PUT/DELETE/PATCH请求
    - 支持请求重试机制
    - 自动记录请求详情日志
    - 支持文件上传
    - 支持请求钩子（前置/后置）
    - 集成响应处理、断言、数据提取
"""

import time
import json
from typing import Any, Callable, Optional

import requests
import urllib3

from config.config_manager import config
from core.response_handler import ResponseHandler
from core.assertion import Assertion
from core.session_manager import SessionManager
from utils.extractor import Extractor
from utils.logger import log

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class RequestClient:
    """
    HTTP请求客户端
    使用示例：
        client = RequestClient()
        response = client.send({
            "name":    "获取用户信息",
            "method":  "GET",
            "path":    "/api/user/info",
            "params":  {"user_id": 1},
            "headers": {"X-Custom": "test"},
            "asserts": [
                {"type": "status_code", "expected": 200},
                {"type": "equals", "actual": "jsonpath::$.code", "expected": 0}
            ],
            "extract": {
                "user_name": "jsonpath::$.data.name"
            }
        })
    """

    def __init__(self, session_name: str = None, variable_pool: dict = None):
        """
        :param session_name: 会话名称，用于多会话隔离
        :param variable_pool: 变量池引用（来自DataParser）
        """
        self._session_manager = SessionManager()
        self._session_name = session_name
        self._response_handler = ResponseHandler()
        self._assertion = Assertion()
        self._variable_pool = variable_pool if variable_pool is not None else {}
        self._extractor = Extractor(self._variable_pool)
        self._retry_cfg = config.retry_config
        self._base_url = config.base_url
        self._timeout = config.timeout
        self._verify_ssl = config.verify_ssl

        # 钩子函数列表
        self._before_hooks: list[Callable] = []
        self._after_hooks: list[Callable] = []

    # ------------------------------------------------------------------ #

    # ------------------------------------------------------------------ #
    #  钩子注册
    # ------------------------------------------------------------------ #

    def add_before_hook(self, func: Callable):
        """
        注册前置钩子函数
        :param func: 接收 request_data(dict) 参数的可调用对象
        示例：client.add_before_hook(lambda req: req.update({"headers": {"X-Sign": sign()}}))
        """
        self._before_hooks.append(func)

    def add_after_hook(self, func: Callable):
        """
        注册后置钩子函数
        :param func: 接收 response 参数的可调用对象
        示例：client.add_after_hook(lambda resp: log.info(resp.status_code))
        """
        self._after_hooks.append(func)

    # ------------------------------------------------------------------ #
    #  核心发送方法
    # ------------------------------------------------------------------ #

    def send(self, request_data: dict) -> requests.Response:
        """
        发送HTTP请求（框架核心入口）
        :param request_data: 请求数据字典，支持字段：
            name        : 用例名称（可选，用于日志）
            method      : 请求方法（GET/POST/PUT/DELETE/PATCH）
            path        : 接口路径（会与base_url拼接）
            base_url    : 自定义base_url（可选，覆盖全局配置）
            headers     : 请求头（可选）
            params      : URL查询参数（可选）
            json        : JSON请求体（可选）
            data        : Form表单数据（可选）
            files       : 文件上传（可选）
            timeout     : 超时时间（可选，覆盖全局配置）
            verify      : SSL验证（可选）
            asserts     : 断言规则列表（可选）
            extract     : 数据提取规则（可选）
            session     : 指定会话名称（可选）
        :return: requests.Response 对象
        """
        # 执行前置钩子
        for hook in self._before_hooks:
            try:
                hook(request_data)
            except Exception as e:
                log.warning(f"[前置钩子] 执行异常: {e}")

        # 构建请求参数
        req_kwargs = self._build_request(request_data)
        case_name  = request_data.get("name", "未命名用例")

        # 带重试机制发送请求
        response = self._send_with_retry(req_kwargs, case_name)

        # 执行后置钩子
        for hook in self._after_hooks:
            try:
                hook(response)
            except Exception as e:
                log.warning(f"[后置钩子] 执行异常: {e}")

        # 处理响应（格式化日志）
        self._response_handler.handle(response)

        # 数据提取
        extract_rules = request_data.get("extract", {})
        if extract_rules:
            self._extractor.extract_all(response, extract_rules)

        # 执行断言
        assert_rules = request_data.get("asserts", [])
        if assert_rules:
            self._assertion.assert_all(response, assert_rules)

        return response

    def _build_request(self, request_data: dict) -> dict:
        """
        构建requests库所需的请求参数字典
        :param request_data: 用例数据
        :return: requests.request() 的kwargs
        """
        method   = request_data.get("method", "GET").upper()
        path     = request_data.get("path", "")
        base_url = request_data.get("base_url") or self._base_url
        url      = base_url.rstrip("/") + "/" + path.lstrip("/")

        req_kwargs = {
            "method":  method,
            "url":     url,
            "timeout": request_data.get("timeout", self._timeout),
            "verify":  request_data.get("verify",  self._verify_ssl),
        }

        # 可选字段：按需添加，避免传递None给requests
        if request_data.get("headers"):
            req_kwargs["headers"] = request_data["headers"]
        if request_data.get("params"):
            req_kwargs["params"] = request_data["params"]
        if request_data.get("json") is not None:
            req_kwargs["json"] = request_data["json"]
        if request_data.get("data"):
            req_kwargs["data"] = request_data["data"]
        if request_data.get("files"):
            req_kwargs["files"] = request_data["files"]

        self._log_request(method, url, req_kwargs)
        return req_kwargs

    def _send_with_retry(self, req_kwargs: dict, case_name: str) -> requests.Response:
        """
        带重试机制的请求发送
        :param req_kwargs: 请求参数
        :param case_name: 用例名称（用于日志）
        :return: requests.Response
        """
        max_attempts = self._retry_cfg.get("max_attempts", 3)
        interval     = self._retry_cfg.get("interval", 1)
        session      = self._session_manager.get_session(self._session_name)
        last_exception = None

        for attempt in range(1, max_attempts + 1):
            try:
                log.info(f"[请求] 用例: {case_name}，第 {attempt}/{max_attempts} 次发送")
                response = session.request(**req_kwargs)
                return response
            except requests.exceptions.Timeout:
                last_exception = f"请求超时 (timeout={req_kwargs.get('timeout')}s)"
                log.warning(f"[重试] {last_exception}，第 {attempt} 次")
            except requests.exceptions.ConnectionError as e:
                last_exception = f"连接错误: {e}"
                log.warning(f"[重试] {last_exception}，第 {attempt} 次")
            except Exception as e:
                last_exception = f"未知错误: {e}"
                log.error(f"[重试] {last_exception}，第 {attempt} 次")

            if attempt < max_attempts:
                log.info(f"[重试] {interval}秒后重试...")
                time.sleep(interval)

        raise ConnectionError(
            f"请求失败，已重试 {max_attempts} 次，最后错误: {last_exception}"
        )

    def _log_request(self, method: str, url: str, req_kwargs: dict):
        """格式化打印请求信息"""
        body = req_kwargs.get("json") or req_kwargs.get("data", "")
        if isinstance(body, dict):
            body_str = json.dumps(body, ensure_ascii=False, indent=2)
        else:
            body_str = str(body)

        log.info(
            f"\n{'='*60}\n"
            f"[请求] 方法       : {method}\n"
            f"[请求] URL        : {url}\n"
            f"[请求] 查询参数   : {req_kwargs.get('params', {})}\n"
            f"[请求] 请求头     : {req_kwargs.get('headers', {})}\n"
            f"[请求] 请求体     :\n{body_str}\n"
            f"{'='*60}"
        )

    # ------------------------------------------------------------------ #
    #  快捷方法
    # ------------------------------------------------------------------ #

    def get(self, path: str, params: dict = None, **kwargs) -> requests.Response:
        """GET请求快捷方法"""
        return self.send({"method": "GET", "path": path, "params": params, **kwargs})

    def post(self, path: str, json: dict = None, data: dict = None, **kwargs) -> requests.Response:
        """POST请求快捷方法"""
        return self.send({"method": "POST", "path": path, "json": json, "data": data, **kwargs})

    def put(self, path: str, json: dict = None, **kwargs) -> requests.Response:
        """PUT请求快捷方法"""
        return self.send({"method": "PUT", "path": path, "json": json, **kwargs})

    def delete(self, path: str, **kwargs) -> requests.Response:
        """DELETE请求快捷方法"""
        return self.send({"method": "DELETE", "path": path, **kwargs})

    def patch(self, path: str, json: dict = None, **kwargs) -> requests.Response:
        """PATCH请求快捷方法"""
        return self.send({"method": "PATCH", "path": path, "json": json, **kwargs})

    def upload(self, path: str, file_path: str, field_name: str = "file", **kwargs) -> requests.Response:
        """
        文件上传快捷方法
        :param path: 接口路径
        :param file_path: 本地文件路径
        :param field_name: 表单字段名
        """
        with open(file_path, "rb") as f:
            files = {field_name: f}
            return self.send({"method": "POST", "path": path, "files": files, **kwargs})

    def close(self):
        """关闭所有会话"""
        self._session_manager.close_all()
