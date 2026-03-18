"""
断言模块
功能：
    - 支持多种断言类型
    - 断言失败时输出详细对比信息
    - 支持批量断言
    - 支持JSONPath断言
    - 断言类型可扩展
"""

import re
from typing import Any
from jsonpath_ng import parse as jsonpath_parse

from utils.logger import log


class AssertionError(Exception):
    """断言失败异常"""
    pass


class Assertion:
    """
    断言处理器
    支持的断言类型（assert_type）：
        equals          : 相等
        not_equals      : 不相等
        contains        : 包含（字符串/列表）
        not_contains    : 不包含
        startswith      : 以...开头
        endswith        : 以...结尾
        greater_than    : 大于
        less_than       : 小于
        is_null         : 为空（None/空字符串/空列表）
        not_null        : 不为空
        regex_match     : 正则匹配
        jsonpath_equals : JSONPath取值后相等
        jsonpath_exists : JSONPath路径存在
        status_code     : 响应状态码断言
        response_time   : 响应时间断言（毫秒）
    """

    def assert_all(self, response, assert_rules: list):
        """
        批量执行断言
        :param response: requests.Response 对象
        :param assert_rules: 断言规则列表
            格式：
            [
              {type: "status_code",     expected: 200},
              {type: "equals",          actual: "jsonpath::$.code", expected: 0},
              {type: "contains",        actual: "jsonpath::$.msg",  expected: "success"},
              {type: "response_time",   expected: 3000},
              {type: "jsonpath_exists", path: "$.data.token"},
            ]
        """
        if not assert_rules:
            log.warning("[断言] 未配置断言规则")
            return

        passed = 0
        failed = 0

        for idx, rule in enumerate(assert_rules, start=1):
            assert_type = rule.get("type", "equals")
            try:
                self._dispatch(response, rule, assert_type)
                log.info(f"[断言 {idx}] ✅ PASS  类型: {assert_type}")
                passed += 1
            except AssertionError as e:
                log.error(f"[断言 {idx}] ❌ FAIL  类型: {assert_type}，原因: {e}")
                failed += 1
                # 断言失败后继续执行后续断言，最终统一抛出
            except Exception as e:
                log.error(f"[断言 {idx}] ❌ ERROR 类型: {assert_type}，异常: {e}")
                failed += 1

        log.info(f"[断言汇总] 共{passed + failed}条，通过{passed}条，失败{failed}条")

        if failed > 0:
            raise AssertionError(f"断言失败 {failed} 条，请查看日志详情")

    def _dispatch(self, response, rule: dict, assert_type: str):
        """根据断言类型分发处理"""

        # ① 状态码断言
        if assert_type == "status_code":
            self._assert_status_code(response, rule["expected"])
            return

        # ② 响应时间断言
        if assert_type == "response_time":
            self._assert_response_time(response, rule["expected"])
            return

        # ③ JSONPath存在性断言
        if assert_type == "jsonpath_exists":
            self._assert_jsonpath_exists(response, rule["path"])
            return

        # ④ 其他断言：先解析actual值
        actual = self._resolve_actual(response, rule.get("actual"))
        expected = rule.get("expected")

        assert_map = {
            "equals": self._equals,
            "not_equals": self._not_equals,
            "contains": self._contains,
            "not_contains": self._not_contains,
            "startswith": self._startswith,
            "endswith": self._endswith,
            "greater_than": self._greater_than,
            "less_than": self._less_than,
            "is_null": self._is_null,
            "not_null": self._not_null,
            "regex_match": self._regex_match,
            "jsonpath_equals": self._jsonpath_equals,
        }

        func = assert_map.get(assert_type)
        if func is None:
            raise ValueError(f"不支持的断言类型: {assert_type}")

        if assert_type in ("is_null", "not_null"):
            func(actual)
        else:
            func(actual, expected)

    def _resolve_actual(self, response, actual_rule: Any) -> Any:
        """
        解析actual值
        支持：
          - "jsonpath::$.data.code"  从响应体JSONPath取值
          - "header::Content-Type"   从响应头取值
          - "status_code"            响应状态码
          - 直接值                   原样返回
        """
        if not isinstance(actual_rule, str):
            return actual_rule

        if actual_rule.startswith("jsonpath::"):
            path = actual_rule[len("jsonpath::"):]
            try:
                resp_json = response.json()
                expr = jsonpath_parse(path.strip())
                matches = expr.find(resp_json)
                return matches[0].value if matches else None
            except Exception as e:
                log.error(f"[断言] JSONPath解析失败: {path}，错误: {e}")
                return None

        if actual_rule.startswith("header::"):
            key = actual_rule[len("header::"):]
            return response.headers.get(key.strip())

        if actual_rule == "status_code":
            return response.status_code

        return actual_rule


    # ------------------------------------------------------------------ #
    #  各类断言方法
    # ------------------------------------------------------------------ #

    def _assert_status_code(self, response, expected: int):
        actual = response.status_code
        if actual != expected:
            raise AssertionError(
                f"状态码断言失败: 期望={expected}，实际={actual}"
            )

    def _assert_response_time(self, response, max_ms: int):
        """响应时间断言，单位毫秒"""
        actual_ms = response.elapsed.total_seconds() * 1000
        if actual_ms > max_ms:
            raise AssertionError(
                f"响应时间断言失败: 期望<={max_ms}ms，实际={actual_ms:.2f}ms"
            )

    def _assert_jsonpath_exists(self, response, path: str):
        """断言JSONPath路径存在且有值"""
        try:
            resp_json = response.json()
            expr = jsonpath_parse(path.strip())
            matches = expr.find(resp_json)
            if not matches:
                raise AssertionError(f"JSONPath路径不存在: {path}")
        except AssertionError:
            raise
        except Exception as e:
            raise AssertionError(f"JSONPath解析异常: {path}，错误: {e}")

    def _equals(self, actual: Any, expected: Any):
        """相等断言（自动类型转换比较）"""
        if str(actual) != str(expected):
            raise AssertionError(
                f"相等断言失败:\n  期望: {expected} (type={type(expected).__name__})\n  实际: {actual} (type={type(actual).__name__})"
            )

    def _not_equals(self, actual: Any, expected: Any):
        """不相等断言"""
        if str(actual) == str(expected):
            raise AssertionError(
                f"不相等断言失败: 期望不等于 {expected}，但实际值相同: {actual}"
            )

    def _contains(self, actual: Any, expected: Any):
        """包含断言：支持字符串包含和列表包含"""
        if isinstance(actual, (list, tuple)):
            if expected not in actual:
                raise AssertionError(
                    f"包含断言失败: 列表 {actual} 中不包含 {expected}"
                )
        else:
            if str(expected) not in str(actual):
                raise AssertionError(
                    f"包含断言失败: '{actual}' 中不包含 '{expected}'"
                )

    def _not_contains(self, actual: Any, expected: Any):
        """不包含断言"""
        if isinstance(actual, (list, tuple)):
            if expected in actual:
                raise AssertionError(
                    f"不包含断言失败: 列表 {actual} 中包含了 {expected}"
                )
        else:
            if str(expected) in str(actual):
                raise AssertionError(
                    f"不包含断言失败: '{actual}' 中包含了 '{expected}'"
                )

    def _startswith(self, actual: Any, expected: Any):
        """以...开头断言"""
        if not str(actual).startswith(str(expected)):
            raise AssertionError(
                f"开头断言失败: '{actual}' 不以 '{expected}' 开头"
            )

    def _endswith(self, actual: Any, expected: Any):
        """以...结尾断言"""
        if not str(actual).endswith(str(expected)):
            raise AssertionError(
                f"结尾断言失败: '{actual}' 不以 '{expected}' 结尾"
            )

    def _greater_than(self, actual: Any, expected: Any):
        """大于断言"""
        try:
            if float(actual) <= float(expected):
                raise AssertionError(
                    f"大于断言失败: {actual} 不大于 {expected}"
                )
        except ValueError:
            raise AssertionError(
                f"大于断言失败: 无法比较 {actual} 和 {expected}（非数值类型）"
            )

    def _less_than(self, actual: Any, expected: Any):
        """小于断言"""
        try:
            if float(actual) >= float(expected):
                raise AssertionError(
                    f"小于断言失败: {actual} 不小于 {expected}"
                )
        except ValueError:
            raise AssertionError(
                f"小于断言失败: 无法比较 {actual} 和 {expected}（非数值类型）"
            )

    def _is_null(self, actual: Any):
        """为空断言：None、空字符串、空列表均视为空"""
        if actual is not None and actual != "" and actual != [] and actual != {}:
            raise AssertionError(f"为空断言失败: 实际值不为空: {actual}")

    def _not_null(self, actual: Any):
        """不为空断言"""
        if actual is None or actual == "" or actual == [] or actual == {}:
            raise AssertionError(f"不为空断言失败: 实际值为空: {actual}")

    def _regex_match(self, actual: Any, expected: Any):
        """正则匹配断言"""
        if not re.search(str(expected), str(actual)):
            raise AssertionError(
                f"正则匹配断言失败: '{actual}' 不匹配正则 '{expected}'"
            )

    def _jsonpath_equals(self, actual: Any, expected: Any):
        """JSONPath取值后相等断言（actual已由_resolve_actual解析）"""
        self._equals(actual, expected)
