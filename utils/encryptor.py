"""
加密工具模块
功能：
    - MD5 / SHA256 / HMAC-SHA256 加密
    - Base64 编解码
    - Basic Auth 头生成
    - 签名生成工具
"""

import hashlib
import base64
import hmac


class Encryptor:
    """加密工具类，所有方法为静态方法，无需实例化"""

    @staticmethod
    def md5(text: str, encoding: str = "utf-8") -> str:
        """MD5加密，返回32位小写字符串"""
        return hashlib.md5(text.encode(encoding)).hexdigest()

    @staticmethod
    def sha256(text: str, encoding: str = "utf-8") -> str:
        """SHA256加密"""
        return hashlib.sha256(text.encode(encoding)).hexdigest()

    @staticmethod
    def hmac_sha256(key: str, text: str, encoding: str = "utf-8") -> str:
        """HMAC-SHA256签名"""
        return hmac.new(
            key.encode(encoding),
            text.encode(encoding),
            hashlib.sha256
        ).hexdigest()

    @staticmethod
    def base64_encode(text: str, encoding: str = "utf-8") -> str:
        """Base64编码"""
        return base64.b64encode(text.encode(encoding)).decode(encoding)

    @staticmethod
    def base64_decode(text: str, encoding: str = "utf-8") -> str:
        """Base64解码"""
        return base64.b64decode(text.encode(encoding)).decode(encoding)

    @staticmethod
    def basic_auth(username: str, password: str) -> str:
        """
        生成HTTP Basic Auth请求头值
        :return: "Basic xxxxx"
        """
        credentials = f"{username}:{password}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"

    @staticmethod
    def sign(params: dict, secret: str, encoding: str = "utf-8") -> str:
        """
        通用签名方法：参数字典按key排序后拼接secret，MD5加密
        适用于大多数API签名场景
        :param params: 请求参数字典
        :param secret: 签名密钥
        :return: 签名字符串
        """
        # 参数按key升序排列，拼接为 key1=val1&key2=val2 格式
        sorted_str = "&".join(
            f"{k}={v}" for k, v in sorted(params.items())
        )
        sign_str = sorted_str + "&secret=" + secret
        return hashlib.md5(sign_str.encode(encoding)).hexdigest().upper()

