"""
测试运行器
功能：
    - 基于YAML用例文件自动生成测试用例
    - 支持参数化测试
    - 集成allure报告
    - 支持用例过滤、标签化
"""

import pytest
import allure
from pathlib import Path
from typing import List

from core.request_client import RequestClient
from utils.data_parser import DataParser
from utils.logger import log


class YamlCaseRunner:
    """
    YAML用例驱动执行器
    根据YAML用例文件动态生成并执行测试
    """

    def __init__(self, case_file: str, data_parser: DataParser, client: RequestClient):
        """
        :param case_file: YAML用例文件路径
        :param data_parser: 数据解析器实例
        :param client: HTTP客户端实例
        """
        self._case_file = Path(case_file)
        self._parser = data_parser
        self._client = client
        self._cases: List[dict] = []

    def load_cases(self) -> List[dict]:
        """加载并渲染用例数据"""
        raw_cases = self._parser.load_yaml(self._case_file)
        if not isinstance(raw_cases, list):
            raise ValueError(f"用例文件格式错误，根节点必须是列表: {self._case_file}")

        # 渲染变量和内置函数
        self._cases = [self._parser.render(case) for case in raw_cases]
        log.info(f"[Runner] 加载用例: {self._case_file}，共 {len(self._cases)} 条")
        return self._cases

    def run_case(self, case: dict):
        """
        执行单条用例
        :param case: 渲染后的用例字典
        """
        case_name = case.get("name", "未命名用例")

        with allure.step(f"执行用例: {case_name}"):
            # 将用例数据附加到allure报告
            allure.attach(
                str(case),
                name="用例数据",
                attachment_type=allure.attachment_type.TEXT
            )

            try:
                response = self._client.send(case)

                # 将响应附加到allure报告
                allure.attach(
                    response.text,
                    name="响应数据",
                    attachment_type=allure.attachment_type.JSON
                )
                log.info(f"[Runner] 用例执行完成: {case_name}")

            except Exception as e:
                log.error(f"[Runner] 用例执行失败: {case_name}，错误: {e}")
                raise

    def run_all(self):
        """执行所有用例"""
        cases = self.load_cases()
        for case in cases:
            self.run_case(case)


# ------------------------------------------------------------------ #
#  pytest测试类示例
# ------------------------------------------------------------------ #

@allure.epic("接口自动化测试")
@allure.feature("示例接口测试")
class TestExampleAPI:
    """示例接口测试类"""

    @allure.story("用户模块")
    @allure.title("测试用户登录接口")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_user_login(self, session_client, data_parser):
        """
        测试用户登录接口
        前置条件：测试环境可访问
        预期结果：登录成功，返回token
        """
        case = {
            "name":   "用户登录",
            "method": "POST",
            "path":   "/api/auth/login",
            "json": {
                "username": data_parser.get_variable("test_username", "test_user"),
                "password": data_parser.get_variable("test_password", "123456"),
            },
            "asserts": [
                {"type": "status_code", "expected": 200},
                {"type": "equals",   "actual": "jsonpath::$.code",       "expected": 0},
                {"type": "not_null", "actual": "jsonpath::$.data.token"},
            ],
            "extract": {
                "token":   "jsonpath::$.data.token",
                "user_id": "jsonpath::$.data.user_id",
            },
        }
        # 渲染变量后发送请求
        rendered = data_parser.render(case)
        session_client.send(rendered)

        # 断言token已提取到变量池
        assert data_parser.get_variable("token") is not None, "token提取失败"

    @allure.story("用户模块")
    @allure.title("测试获取用户信息接口")
    @allure.severity(allure.severity_level.NORMAL)
    def test_get_user_info(self, session_client, data_parser):
        """
        测试获取用户信息接口
        前置条件：已完成登录（token已存入变量池）
        预期结果：返回用户详情
        """
        case = {
            "name":   "获取用户信息",
            "method": "GET",
            "path":   "/api/user/info",
            "headers": {
                "Authorization": f"Bearer {data_parser.get_variable('token', '')}",
            },
            "params": {
                "user_id": data_parser.get_variable("user_id", ""),
            },
            "asserts": [
                {"type": "status_code", "expected": 200},
                {"type": "equals",      "actual": "jsonpath::$.code", "expected": 0},
                {"type": "not_null",    "actual": "jsonpath::$.data.username"},
            ],
        }
        session_client.send(case)

    @allure.story("用户模块")
    @allure.title("参数化测试-登录场景: {username}")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize("username,password,expected_code", [
        ("test_user",  "123456",        0),    # 正常登录
        ("test_user",  "wrong_pass",    401),  # 密码错误
        ("",           "",              400),  # 空参数
        ("not_exist",  "123456",        404),  # 用户不存在
    ])
    def test_login_parametrize(self, func_client, data_parser, username, password, expected_code):
        """
        参数化测试：多场景登录验证
        """
        case = {
            "name":   f"参数化登录-{username}",
            "method": "POST",
            "path":   "/api/auth/login",
            "json": {
                "username": username,
                "password": password,
            },
            "asserts": [
                {"type": "status_code", "expected": 200},
                {"type": "equals", "actual": "jsonpath::$.code", "expected": expected_code},
            ],
        }
        func_client.send(case)

    @allure.story("用户模块")
    @allure.title("YAML驱动测试-用户全流程")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_yaml_driven(self, session_client, data_parser):
        """
        YAML文件驱动测试：执行example_cases.yaml中的所有用例
        """
        runner = YamlCaseRunner(
            case_file="data/test_cases/example_cases.yaml",
            data_parser=data_parser,
            client=session_client,
        )
        runner.run_all()

    @allure.story("用户模块")
    @allure.title("测试创建用户接口-使用Faker数据")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_user(self, session_client, data_parser):
        """
        测试创建用户接口，使用内置Faker函数生成随机数据
        """
        case = {
            "name":   "创建用户",
            "method": "POST",
            "path":   "/api/user/create",
            "headers": {
                "Authorization": "Bearer ${{token}}",
            },
            "json": {
                "username": "${fake_name}",
                "phone":    "${fake_phone}",
                "email":    "${fake_email}",
                "address":  "${fake_address}",
            },
            "asserts": [
                {"type": "status_code", "expected": 200},
                {"type": "equals",   "actual": "jsonpath::$.code", "expected": 0},
                {"type": "not_null", "actual": "jsonpath::$.data.id"},
            ],
            "extract": {
                "new_user_id": "jsonpath::$.data.id",
            },
        }
        # 先渲染变量和内置函数，再发送
        rendered = data_parser.render(case)
        session_client.send(rendered)


@allure.epic("接口自动化测试")
@allure.feature("健康检查")
class TestHealthCheck:
    """服务健康检查测试类"""

    @allure.story("基础连通性")
    @allure.title("测试服务健康检查接口")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_health_check(self, session_client):
        """
        测试服务是否正常启动
        此用例建议作为所有测试的前置检查
        """
        case = {
            "name":   "健康检查",
            "method": "GET",
            "path":   "/health",
            "asserts": [
                {"type": "status_code", "expected": 200},
            ],
        }
        session_client.send(case)
