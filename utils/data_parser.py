"""
数据解析器
功能：
    - 加载YAML/JSON格式用例文件
    - 变量替换：${{variable_name}}
    - 内置函数调用：${func_name}
    - 支持参数化数据处理
    - 变量池管理
"""

import re
import json
import yaml
import time
import uuid
import random
import datetime
from pathlib import Path
from typing import Any, Union
from faker import Faker

from utils.logger import log

fake = Faker(locale="zh_CN")


class DataParser:
    """数据解析器"""

    # 变量引用正则：匹配 ${{var_name}}
    VAR_PATTERN = re.compile(r"\$\{\{(\w+)\}\}")

    # 内置函数正则：匹配 ${func_name} 或 ${func_name()}
    FUNC_PATTERN = re.compile(r"\$\{(\w+)(?:\([^)]*\))?\}")

    # 内置函数映射表
    BUILTIN_FUNCTIONS = {
        "fake_name":    lambda: fake.name(),
        "fake_phone":   lambda: fake.phone_number(),
        "fake_email":   lambda: fake.email(),
        "fake_address": lambda: fake.address(),
        "fake_id_card": lambda: fake.ssn(),
        "fake_company": lambda: fake.company(),
        "timestamp":    lambda: str(int(time.time())),
        "uuid":         lambda: str(uuid.uuid4()),
        "random_int":   lambda: str(random.randint(1, 99999)),
        "today":        lambda: datetime.date.today().strftime("%Y-%m-%d"),
        "now":          lambda: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    def __init__(self):
        self._variables: dict = {}

    # ------------------------------------------------------------------ #
    #  文件加载
    # ------------------------------------------------------------------ #

    def load_yaml(self, file_path: Union[str, Path]) -> Any:
        """加载YAML文件"""
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {file_path}")
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        log.debug(f"成功加载YAML文件: {file_path}")
        return data

    def load_json(self, file_path: Union[str, Path]) -> Any:
        """加载JSON文件"""
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {file_path}")
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        log.debug(f"成功加载JSON文件: {file_path}")
        return data

    # ------------------------------------------------------------------ #
    #  变量池操作
    # ------------------------------------------------------------------ #

    def set_variable(self, name: str, value: Any):
        """写入变量到变量池"""
        self._variables[name] = value
        log.debug(f"[变量池] 设置: {name} = {value}")

    def get_variable(self, name: str, default=None) -> Any:
        """从变量池读取变量"""
        return self._variables.get(name, default)

    def update_variables(self, variables: dict):
        """批量更新变量池"""
        self._variables.update(variables)
        log.debug(f"[变量池] 批量更新: {variables}")

    def get_all_variables(self) -> dict:
        """获取变量池全量快照"""
        return self._variables.copy()

    def clear_variables(self):
        """清空变量池"""
        self._variables.clear()
        log.debug("[变量池] 已清空")

    # ------------------------------------------------------------------ #
    #  数据渲染
    # ------------------------------------------------------------------ #

    def render(self, data: Any) -> Any:
        """
        渲染数据：递归替换变量引用和内置函数
        :param data: 原始数据（可含占位符）
        :return: 渲染后的数据
        """
        if isinstance(data, dict):
            return {k: self.render(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self.render(item) for item in data]
        elif isinstance(data, str):
            data = self._replace_variables(data)
            data = self._replace_functions(data)
            return data
        return data

    def _replace_variables(self, text: str) -> str:
        """替换变量引用 ${{var_name}}"""
        def replacer(match):
            var_name = match.group(1)
            value = self._variables.get(var_name)
            if value is None:
                log.warning(f"[变量替换] 变量未定义: {var_name}，保持原样")
                return match.group(0)
            log.debug(f"[变量替换] {var_name} -> {value}")
            return str(value)
        return self.VAR_PATTERN.sub(replacer, text)

    def _replace_functions(self, text: str) -> str:
        """替换内置函数 ${func_name}"""
        def replacer(match):
            func_name = match.group(1)
            func = self.BUILTIN_FUNCTIONS.get(func_name)
            if func is None:
                log.warning(f"[函数替换] 未定义函数: {func_name}，保持原样")
                return match.group(0)
            result = func()
            log.debug(f"[函数替换] {func_name}() -> {result}")
            return result
        return self.FUNC_PATTERN.sub(replacer, text)

    def register_function(self, name: str, func):
        """
        注册自定义内置函数
        :param name: 函数名
        :param func: 可调用对象（无参数lambda）
        示例：parser.register_function("my_token", lambda: generate_token())
        """
        self.BUILTIN_FUNCTIONS[name] = func
        log.debug(f"[函数注册] 注册自定义函数: {name}")
