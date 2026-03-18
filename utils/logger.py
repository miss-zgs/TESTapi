"""
日志工具模块
功能：
    - 基于loguru封装，开箱即用
    - 控制台彩色输出 + 文件持久化
    - 按日期自动分割日志文件
    - 错误日志单独记录
    - 单例模式，全局唯一实例
"""

import sys
from pathlib import Path
from loguru import logger as _logger

from config.config_manager import config


class Logger:
    """日志管理器 - 单例模式"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._setup_logger()
            Logger._initialized = True

    def _setup_logger(self):
        """配置日志输出格式和目标"""
        log_cfg = config.log_config
        log_level = log_cfg.get("level", "DEBUG")
        log_dir = Path(log_cfg.get("output_dir", "logs"))
        rotation = log_cfg.get("rotation", "00:00")
        retention = log_cfg.get("retention", "7 days")

        # 创建日志目录
        log_dir.mkdir(parents=True, exist_ok=True)

        # 移除loguru默认输出
        _logger.remove()

        # ① 控制台彩色输出
        _logger.add(
            sys.stdout,
            level=log_level,
            colorize=True,
            format=(
                "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                "<level>{level: <8}</level> | "
                "<cyan>{name}</cyan>:<cyan>{line}</cyan> | "
                "<level>{message}</level>"
            ),
        )

        # ② 完整日志文件（按日期切割）
        _logger.add(
            str(log_dir / "framework_{time:YYYY-MM-DD}.log"),
            level=log_level,
            rotation=rotation,
            retention=retention,
            encoding="utf-8",
            format=(
                "{time:YYYY-MM-DD HH:mm:ss} | "
                "{level: <8} | "
                "{name}:{line} | "
                "{message}"
            ),
        )

        # ③ 错误日志单独文件
        _logger.add(
            str(log_dir / "error_{time:YYYY-MM-DD}.log"),
            level="ERROR",
            rotation=rotation,
            retention=retention,
            encoding="utf-8",
            format=(
                "{time:YYYY-MM-DD HH:mm:ss} | "
                "{level: <8} | "
                "{name}:{line} | "
                "{message}"
            ),
        )

    @property
    def logger(self):
        return _logger


# 全局日志实例，其他模块直接 from utils.logger import log 使用
log = Logger().logger
