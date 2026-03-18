"""
配置管理器
功能：
    - 读取yaml配置文件
    - 支持多环境切换（dev/test/prod）
    - 支持环境变量覆盖配置
    - 单例模式，全局唯一实例
"""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

# 加载.env文件中的环境变量（如果存在）
load_dotenv()


class ConfigManager:
    """配置管理器 - 单例模式"""

    _instance = None
    _config = None

    def __new__(cls):
        """确保全局只有一个配置实例"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance

    def _load_config(self):
        """加载配置文件"""
        config_path = Path(__file__).parent / "config.yaml"

        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f)

        # 支持通过环境变量覆盖激活环境，例如：export ACTIVE_ENV=prod
        env_override = os.getenv("ACTIVE_ENV")
        if env_override:
            self._config["active_env"] = env_override

    @property
    def active_env(self) -> str:
        """获取当前激活环境名称"""
        return self._config.get("active_env", "test")

    @property
    def env_config(self) -> dict:
        """获取当前环境配置"""
        return self._config["environments"][self.active_env]

    @property
    def base_url(self) -> str:
        """获取当前环境的BaseURL，支持环境变量覆盖"""
        return os.getenv("BASE_URL") or self.env_config.get("base_url", "")

    @property
    def timeout(self) -> int:
        """获取请求超时时间（秒）"""
        return self.env_config.get("timeout", 30)

    @property
    def verify_ssl(self) -> bool:
        """获取SSL验证开关"""
        return self.env_config.get("verify_ssl", True)

    @property
    def db_config(self) -> dict:
        """获取数据库配置"""
        return self._config.get("database", {})

    @property
    def log_config(self) -> dict:
        """获取日志配置"""
        return self._config.get("log", {})

    @property
    def retry_config(self) -> dict:
        """获取重试配置"""
        return self._config.get("retry", {})

    @property
    def report_config(self) -> dict:
        """获取报告配置"""
        return self._config.get("report", {})

    @property
    def auth_config(self) -> dict:
        """获取认证配置"""
        return self._config.get("auth", {})

    def get(self, key: str, default=None):
        """
        通用配置获取，支持点号分隔的嵌套key
        示例：config.get('database.mysql.host')
        """
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default


# 全局配置单例
config = ConfigManager()
