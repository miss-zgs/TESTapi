"""
数据提取器
功能：
    - JSONPath 提取响应体数据
    - 正则表达式提取
    - 响应头提取
    - Cookie 提取
    - 状态码提取
    - 提取结果自动写入变量池
"""

import re
from typing import Any, Optional
from jsonpath_ng import parse as jsonpath_parse

from utils.logger import log


class Extractor:
    """响应数据提取器"""

    def __init__(self, variable_pool: dict):
        """
        :param variable_pool: 变量池引用（DataParser._variables的引用）
        """
        self._pool = variable_pool

    def extract_all(self, response, extract_rules: dict):
        """
        根据提取规则从响应中提取数据并存入变量池
        :param response: requests.Response 对象
        :param extract_rules: 提取规则字典
            支持格式：
            {
                "token":       "jsonpath::$.data.token",
                "user_id":     "jsonpath::$.data.user.id",
                "order_no":    "regex::orderNo=(\\w+)",
                "content_type":"header::Content-Type",
                "session_id":  "cookie::sessionId",
                "code":        "status_code",
            }
        """
        if not extract_rules:
            return

        for var_name, rule in extract_rules.items():
            try:
                value = self._do_extract(response, rule)
                if value is not None:
                    self._pool[var_name] = value
                    log.info(f"[提取] {var_name} = {value}  规则: {rule}")
                else:
                    log.warning(f"[提取] {var_name} 结果为空，规则: {rule}")
            except Exception as e:
                log.error(f"[提取] {var_name} 失败，规则: {rule}，错误: {e}")

    def _do_extract(self, response, rule: str) -> Optional[Any]:
        """
        执行单条提取
        :param response: 响应对象
        :param rule: 提取规则字符串
        :return: 提取到的值
        """
        rule = str(rule).strip()

        if rule == "status_code":
            return response.status_code

        if rule.startswith("jsonpath::"):
            path = rule[len("jsonpath::"):]
            return self._by_jsonpath(response, path.strip())

        if rule.startswith("regex::"):
            pattern = rule[len("regex::"):]
            return self._by_regex(response.text, pattern.strip())

        if rule.startswith("header::"):
            key = rule[len("header::"):]
            return response.headers.get(key.strip())

        if rule.startswith("cookie::"):
            key = rule[len("cookie::"):]
            return response.cookies.get(key.strip())

        # 默认尝试 JSONPath
        log.debug(f"[提取] 未识别前缀，默认使用JSONPath: {rule}")
        return self._by_jsonpath(response, rule)

    def _by_jsonpath(self, response, path: str) -> Optional[Any]:
        """JSONPath提取"""
        try:
            resp_json = response.json()
        except Exception:
            log.error("[提取] 响应体非JSON格式，JSONPath提取失败")
            return None
        try:
            expr = jsonpath_parse(path)
            matches = expr.find(resp_json)
            if not matches:
                log.warning(f"[提取] JSONPath无匹配: {path}")
                return None
            # 单个结果直接返回值，多个结果返回列表
            return matches[0].value if len(matches) == 1 else [m.value for m in matches]
        except Exception as e:
            log.error(f"[提取] JSONPath解析异常: {path}，错误: {e}")
            return None

    def _by_regex(self, text: str, pattern: str) -> Optional[str]:
        """正则提取"""
        try:
            match = re.search(pattern, text)
            if not match:
                log.warning(f"[提取] 正则无匹配: {pattern}")
                return None
            # 有分组返回第一个分组，否则返回完整匹配
            return match.group(1) if match.lastindex else match.group(0)
        except Exception as e:
            log.error(f"[提取] 正则提取异常: {pattern}，错误: {e}")
            return None
