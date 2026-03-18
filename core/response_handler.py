"""
响应处理器
功能：
    - 格式化打印响应信息
    - 解析响应体（JSON/文本/二进制）
    - 响应基本校验
    - 生成响应摘要（用于日志和报告）
"""

import json
from typing import Any, Optional
from utils.logger import log


class ResponseHandler:
    """HTTP响应处理器"""

    def handle(self, response) -> dict:
        """
        处理响应对象，返回结构化摘要
        :param response: requests.Response 对象
        :return: 响应摘要字典
        """
        summary = self._build_summary(response)
        self._log_response(summary)
        return summary

    def _build_summary(self, response) -> dict:
        """构建响应摘要"""
        # 尝试解析JSON响应体
        try:
            body = response.json()
        except Exception:
            body = response.text

        return {
            "status_code":   response.status_code,
            "response_time": round(response.elapsed.total_seconds() * 1000, 2),  # 毫秒
            "headers":       dict(response.headers),
            "cookies":       dict(response.cookies),
            "body":          body,
            "url":           response.url,
            "encoding":      response.encoding,
        }

    def _log_response(self, summary: dict):
        """格式化打印响应摘要"""
        body = summary["body"]
        # JSON格式美化输出
        if isinstance(body, dict) or isinstance(body, list):
            body_str = json.dumps(body, ensure_ascii=False, indent=2)
        else:
            body_str = str(body)[:500]  # 非JSON只截取前500字符

        log.info(
            f"\n{'='*60}\n"
            f"[响应] URL        : {summary['url']}\n"
            f"[响应] 状态码     : {summary['status_code']}\n"
            f"[响应] 响应时间   : {summary['response_time']} ms\n"
            f"[响应] 响应体     :\n{body_str}\n"
            f"{'='*60}"
        )

    def get_json(self, response) -> Optional[Any]:
        """安全获取JSON响应体，失败返回None"""
        try:
            return response.json()
        except Exception:
            log.warning("[响应] 响应体非JSON格式")
            return None

    def get_text(self, response) -> str:
        """获取文本响应体"""
        return response.text

    def is_success(self, response, success_codes: list = None) -> bool:
        """
        判断响应是否成功
        :param response: 响应对象
        :param success_codes: 成功状态码列表，默认[200,201,204]
        """
        success_codes = success_codes or [200, 201, 204]
        return response.status_code in success_codes
