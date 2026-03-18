"""
pytest全局配置文件
功能：
    - 定义全局fixture（session/module/function级别）
    - 初始化框架核心组件
    - 处理测试前后的全局清理工作
    - 生成allure报告环境信息
"""

import pytest
from pathlib import Path

from config.config_manager import config
from core.request_client import RequestClient
from core.session_manager import SessionManager
from utils.data_parser import DataParser
from utils.logger import log
from hooks.before_hooks import add_timestamp_hook, add_trace_id_hook
from hooks.after_hooks import log_slow_response_hook, assert_no_server_error_hook


# ------------------------------------------------------------------ #
#  Session级别fixture（整个测试会话只初始化一次）
# ------------------------------------------------------------------ #

@pytest.fixture(scope="session")
def data_parser():
    """
    全局数据解析器fixture
    整个测试会话共享同一个变量池
    """
    parser = DataParser()

    # 加载全局变量文件
    global_vars_path = Path("data/variables/global_vars.yaml")
    if global_vars_path.exists():
        global_vars = parser.load_yaml(global_vars_path)
        if isinstance(global_vars, dict):
            parser.update_variables(global_vars)
            log.info(f"[Fixture] 已加载全局变量: {list(global_vars.keys())}")

    yield parser

    # 测试结束后输出变量池快照（便于调试）
    log.info(f"[Fixture] 测试结束，变量池快照: {parser.get_all_variables()}")


@pytest.fixture(scope="session")
def session_client(data_parser):
    """
    全局HTTP客户端fixture（session级别）
    整个测试会话共享同一个requests.Session，保持Cookie和Token
    """
    client = RequestClient(
        session_name="session_default",
        variable_pool=data_parser._variables  # 共享变量池
    )

    # 注册全局前置钩子
    client.add_before_hook(add_timestamp_hook)   # 自动注入时间戳
    client.add_before_hook(add_trace_id_hook)    # 自动注入TraceId

    # 注册全局后置钩子
    client.add_after_hook(log_slow_response_hook(threshold_ms=3000))  # 慢响应告警
    client.add_after_hook(assert_no_server_error_hook)                # 服务器错误告警

    log.info(f"[Fixture] HTTP客户端初始化完成，环境: {config.active_env}，BaseURL: {config.base_url}")

    yield client

    # 测试结束后关闭所有会话
    client.close()
    log.info("[Fixture] HTTP客户端已关闭")


# ------------------------------------------------------------------ #
#  Function级别fixture（每个测试函数独立）
# ------------------------------------------------------------------ #

@pytest.fixture(scope="function")
def func_client(data_parser):
    """
    函数级别HTTP客户端fixture
    每个测试函数使用独立的Session，互不影响
    适用于需要隔离Cookie/Token的场景
    """
    client = RequestClient(
        session_name=f"func_{id(data_parser)}",
        variable_pool=data_parser._variables
    )
    client.add_before_hook(add_trace_id_hook)
    client.add_after_hook(log_slow_response_hook(threshold_ms=3000))

    yield client

    client.close()


@pytest.fixture(scope="function", autouse=True)
def case_log_separator(request):
    """
    自动fixture：每个测试用例前后打印分隔线，提升日志可读性
    """
    log.info(f"\n{'#'*60}\n# 开始执行: {request.node.name}\n{'#'*60}")
    yield
    log.info(f"\n{'#'*60}\n# 执行完毕: {request.node.name}\n{'#'*60}")


# ------------------------------------------------------------------ #
#  Allure环境信息生成
# ------------------------------------------------------------------ #

def pytest_configure(config_obj):
    """pytest启动时生成allure环境信息文件"""
    allure_dir = Path("reports/allure-results")
    allure_dir.mkdir(parents=True, exist_ok=True)

    env_file = allure_dir / "environment.properties"
    with open(env_file, "w", encoding="utf-8") as f:
        f.write(f"Environment={config.active_env}\n")
        f.write(f"BaseURL={config.base_url}\n")
        f.write(f"Python.Version=3.x\n")
        f.write(f"Framework=api_auto_framework\n")


def pytest_terminal_summary(terminalreporter, exitstatus, config_obj):
    """测试结束后在终端输出统计摘要"""
    passed  = len(terminalreporter.stats.get("passed",  []))
    failed  = len(terminalreporter.stats.get("failed",  []))
    error   = len(terminalreporter.stats.get("error",   []))
    skipped = len(terminalreporter.stats.get("skipped", []))
    total   = passed + failed + error + skipped

    log.info(
        f"\n{'='*60}\n"
        f"测试执行完毕汇总:\n"
        f"  总用例数 : {total}\n"
        f"  通过     : {passed} ✅\n"
        f"  失败     : {failed} ❌\n"
        f"  错误     : {error}  💥\n"
        f"  跳过     : {skipped} ⏭️\n"
        f"{'='*60}"
    )
