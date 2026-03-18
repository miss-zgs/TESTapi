"""
测试启动入口
功能：
    - 命令行参数支持
    - 多种报告格式生成（pytest-html / allure）
    - 支持并发执行
    - 支持用例过滤（标签/关键字）
    - 测试结果统计输出
"""

import os
import sys
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

from utils.logger import log
from config.config_manager import config


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="API自动化测试框架启动器",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        "-e", "--env",
        default=None,
        choices=["dev", "test", "prod"],
        help="指定运行环境（覆盖配置文件）\n示例：-e test",
    )
    parser.add_argument(
        "-t", "--testpath",
        default="tests/",
        help="测试用例路径（默认：tests/）\n示例：-t tests/test_runner.py",
    )
    parser.add_argument(
        "-k", "--keyword",
        default=None,
        help="用例过滤关键字\n示例：-k test_login",
    )
    parser.add_argument(
        "-m", "--mark",
        default=None,
        help="用例标签过滤\n示例：-m smoke",
    )
    parser.add_argument(
        "-n", "--parallel",
        default=1,
        type=int,
        help="并发线程数（默认：1）\n示例：-n 4",
    )
    parser.add_argument(
        "--report",
        default="allure",
        choices=["allure", "html", "both"],
        help="报告类型（默认：allure）\n示例：--report html",
    )
    parser.add_argument(
        "--reruns",
        default=0,
        type=int,
        help="失败用例重跑次数（默认：0）\n示例：--reruns 2",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="详细输出模式",
    )

    return parser.parse_args()


def build_pytest_args(args) -> list:
    """根据命令行参数构建pytest执行参数列表"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 报告输出目录
    allure_results_dir = "reports/allure-results"
    html_report_path   = f"reports/html/report_{timestamp}.html"

    Path(allure_results_dir).mkdir(parents=True, exist_ok=True)
    Path("reports/html").mkdir(parents=True, exist_ok=True)

    pytest_args = [args.testpath]

    # 详细输出
    if args.verbose:
        pytest_args.append("-v")
    else:
        pytest_args.append("-s")

    # 关键字过滤
    if args.keyword:
        pytest_args.extend(["-k", args.keyword])

    # 标签过滤
    if args.mark:
        pytest_args.extend(["-m", args.mark])

    # 并发执行
    if args.parallel > 1:
        pytest_args.extend(["-n", str(args.parallel)])

    # 失败重跑
    if args.reruns > 0:
        pytest_args.extend(["--reruns", str(args.reruns)])

    # allure报告
    if args.report in ("allure", "both"):
        pytest_args.extend([
            f"--alluredir={allure_results_dir}",
            "--clean-alluredir",
        ])

    # html报告
    if args.report in ("html", "both"):
        pytest_args.extend([
            f"--html={html_report_path}",
            "--self-contained-html",
        ])

    # 失败时打印完整错误
    pytest_args.extend([
        "--tb=short",
        "-p", "no:warnings",
    ])

    return pytest_args


def generate_allure_report():
    """生成并打开allure HTML报告"""
    allure_results = "reports/allure-results"
    allure_report  = "reports/allure-report"

    log.info("[报告] 正在生成Allure报告...")
    try:
        subprocess.run(
            ["allure", "generate", allure_results, "-o", allure_report, "--clean"],
            check=True,
        )
        log.info(f"[报告] Allure报告已生成: {allure_report}/index.html")

        # 尝试自动打开报告
        if sys.platform == "darwin":       # macOS
            subprocess.run(["open", f"{allure_report}/index.html"])
        elif sys.platform == "win32":      # Windows
            os.startfile(f"{allure_report}/index.html")
        elif sys.platform.startswith("linux"):
            subprocess.run(["xdg-open", f"{allure_report}/index.html"])

    except FileNotFoundError:
        log.warning("[报告] 未找到allure命令，请安装allure-commandline")
        log.info("[报告] allure安装指南: https://docs.qameta.io/allure/#_installing_a_commandline")
    except subprocess.CalledProcessError as e:
        log.error(f"[报告] allure报告生成失败: {e}")


def main():
    """主入口函数"""
    args = parse_args()

    # 设置运行环境
    if args.env:
        os.environ["ACTIVE_ENV"] = args.env
        log.info(f"[启动] 指定运行环境: {args.env}")
    else:
        log.info(f"[启动] 当前运行环境: {config.active_env}")

    log.info(f"[启动] BaseURL: {config.base_url}")
    log.info(f"[启动] 测试路径: {args.testpath}")
    log.info(f"[启动] 并发数: {args.parallel}")
    log.info(f"[启动] 报告类型: {args.report}")

    # 构建pytest参数
    pytest_args = build_pytest_args(args)
    log.info(f"[启动] pytest参数: {' '.join(pytest_args)}")

    # 执行pytest
    import pytest as _pytest
    exit_code = _pytest.main(pytest_args)

    # 生成allure报告
    if args.report in ("allure", "both"):
        generate_allure_report()

    log.info(f"[启动] 测试执行完毕，退出码: {exit_code}")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
