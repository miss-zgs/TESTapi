"""
会话管理器
功能：
    - 管理requests.Session生命周期
    - 自动携带全局Token/Cookie
    - 支持会话级别的请求头设置
    - 支持多会话隔离（多用户场景）
"""

import requests
from typing import Optional
from utils.logger import log
from config.config_manager import config


class SessionManager:
    """HTTP会话管理器"""

    def __init__(self):
        self._sessions: dict = {}        # 多会话存储：{session_name: Session}
        self._default_session_name = "default"

    def get_session(self, name: str = None) -> requests.Session:
        """
        获取指定名称的会话，不存在则创建
        :param name: 会话名称，默认使用default会话
        :return: requests.Session 对象
        """
        name = name or self._default_session_name
        if name not in self._sessions:
            session = requests.Session()
            self._apply_global_auth(session)
            self._sessions[name] = session
            log.debug(f"[会话] 创建新会话: {name}")
        return self._sessions[name]

    def _apply_global_auth(self, session: requests.Session):
        """将配置文件中的全局认证应用到会话"""
        auth_cfg = config.auth_config
        auth_type = auth_cfg.get("type", "none").lower()

        if auth_type == "bearer":
            token = auth_cfg.get("token", "")
            if token:
                session.headers.update({"Authorization": f"Bearer {token}"})
                log.debug("[会话] 已设置全局Bearer Token")

        elif auth_type == "basic":
            username = auth_cfg.get("username", "")
            password = auth_cfg.get("password", "")
            if username:
                session.auth = (username, password)
                log.debug("[会话] 已设置全局Basic Auth")

    def set_token(self, token: str, name: str = None, prefix: str = "Bearer"):
        """
        为指定会话设置Token
        :param token: Token值
        :param name: 会话名称
        :param prefix: Token前缀，默认Bearer
        """
        session = self.get_session(name)
        session.headers.update({"Authorization": f"{prefix} {token}"})
        log.info(f"[会话] 设置Token: {prefix} {token[:20]}...")

    def set_headers(self, headers: dict, name: str = None):
        """
        为指定会话设置公共请求头
        :param headers: 请求头字典
        :param name: 会话名称
        """
        session = self.get_session(name)
        session.headers.update(headers)
        log.debug(f"[会话] 更新请求头: {headers}")

    def set_cookies(self, cookies: dict, name: str = None):
        """
        为指定会话设置Cookie
        :param cookies: Cookie字典
        :param name: 会话名称
        """
        session = self.get_session(name)
        session.cookies.update(cookies)
        log.debug(f"[会话] 更新Cookie: {cookies}")

    def close_session(self, name: str = None):
        """关闭并删除指定会话"""
        name = name or self._default_session_name
        if name in self._sessions:
            self._sessions[name].close()
            del self._sessions[name]
            log.debug(f"[会话] 关闭会话: {name}")

    def close_all(self):
        """关闭所有会话"""
        for name in list(self._sessions.keys()):
            self.close_session(name)
        log.info("[会话] 所有会话已关闭")
