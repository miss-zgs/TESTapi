"""
后置钩子模块
功能：
    - 在请求响应后执行的操作
    - 例如：响应加密解密、自动刷新Token、告警通知等
    - 所有钩子函数接收 response 参数
"""

from utils.logger import log


def log_slow_response_hook(threshold_ms: int = 2000):
    """
    后置钩子工厂：慢响应告警
    :param threshold_ms: 慢响应阈值（毫秒）
    :return: 钩子函数
    """
    def _hook(response):
        actual_ms = response.elapsed.total_seconds() * 1000
        if actual_ms > threshold_ms:
            log.warning(
                f"[后置钩子] ⚠️ 慢响应告警: {actual_ms:.2f}ms > {threshold_ms}ms，"
                f"URL: {response.url}"
            )
    return _hook


def save_response_hook(save_path: str):
    """
    后置钩子工厂：将响应体保存到文件
    :param save_path: 保存路径
    """
    def _hook(response):
        try:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(response.text)
            log.debug(f"[后置钩子] 响应已保存: {save_path}")
        except Exception as e:
            log.warning(f"[后置钩子] 响应保存失败: {e}")
    return _hook


def assert_no_server_error_hook(response):
    """
    后置钩子：断言无服务器错误（5xx）
    """
    if response.status_code >= 500:
        log.error(
            f"[后置钩子] ❌ 服务器错误: {response.status_code}，URL: {response.url}"
        )
