"""
数据库处理器
功能：
    - MySQL 增删改查封装
    - Redis 常用操作封装
    - 支持SQL结果作为测试断言数据源
    - 自动管理连接生命周期
"""

from typing import Any, List, Optional
from utils.logger import log
from config.config_manager import config


class MySQLHandler:
    """MySQL 数据库处理器"""

    def __init__(self, **kwargs):
        try:
            import pymysql
            import pymysql.cursors
            self._pymysql = pymysql
        except ImportError:
            raise ImportError("请先安装pymysql: pip install pymysql")

        db_cfg = config.db_config.get("mysql", {})
        self._conn_params = {
            "host":        kwargs.get("host",     db_cfg.get("host", "localhost")),
            "port":        kwargs.get("port",     db_cfg.get("port", 3306)),
            "user":        kwargs.get("user",     db_cfg.get("user", "root")),
            "password":    kwargs.get("password", db_cfg.get("password", "")),
            "database":    kwargs.get("database", db_cfg.get("database", "")),
            "charset":     kwargs.get("charset",  db_cfg.get("charset", "utf8mb4")),
            "cursorclass": self._pymysql.cursors.DictCursor,  # 结果以字典形式返回
        }
        self._connection = None

    def connect(self):
        """建立数据库连接"""
        try:
            self._connection = self._pymysql.connect(**self._conn_params)
            log.info(f"[MySQL] 连接成功: {self._conn_params['host']}:{self._conn_params['port']}")
        except Exception as e:
            log.error(f"[MySQL] 连接失败: {e}")
            raise

    def close(self):
        """关闭数据库连接"""
        if self._connection:
            self._connection.close()
            self._connection = None
            log.info("[MySQL] 连接已关闭")

    def _ensure_connected(self):
        """确保已连接，未连接则自动连接"""
        if not self._connection or not self._connection.open:
            self.connect()

    def execute_query(self, sql: str, params: tuple = None) -> List[dict]:
        """
        执行SELECT查询，返回全部结果
        :param sql: SQL语句，参数用%s占位
        :param params: 参数元组，防SQL注入
        :return: 字典列表
        示例：handler.execute_query("SELECT * FROM users WHERE id=%s", (1,))
        """
        self._ensure_connected()
        try:
            with self._connection.cursor() as cursor:
                cursor.execute(sql, params or ())
                result = cursor.fetchall()
                log.debug(f"[MySQL] 查询SQL: {sql}，参数: {params}，结果行数: {len(result)}")
                return list(result)
        except Exception as e:
            log.error(f"[MySQL] 查询失败: {sql}，错误: {e}")
            raise

    def execute_one(self, sql: str, params: tuple = None) -> Optional[dict]:
        """
        执行SELECT查询，只返回第一条结果
        :param sql: SQL语句
        :param params: 参数元组
        :return: 单条字典结果，无结果返回None
        """
        self._ensure_connected()
        try:
            with self._connection.cursor() as cursor:
                cursor.execute(sql, params or ())
                result = cursor.fetchone()
                log.debug(f"[MySQL] 查询单条SQL: {sql}，参数: {params}，结果: {result}")
                return result
        except Exception as e:
            log.error(f"[MySQL] 查询单条失败: {sql}，错误: {e}")
            raise

    def execute_update(self, sql: str, params: tuple = None) -> int:
        """
        执行INSERT/UPDATE/DELETE语句
        :param sql: SQL语句
        :param params: 参数元组
        :return: 受影响行数
        """
        self._ensure_connected()
        try:
            with self._connection.cursor() as cursor:
                rows = cursor.execute(sql, params or ())
                self._connection.commit()
                log.debug(f"[MySQL] 执行SQL: {sql}，参数: {params}，影响行数: {rows}")
                return rows
        except Exception as e:
            self._connection.rollback()
            log.error(f"[MySQL] 执行失败已回滚: {sql}，错误: {e}")
            raise

    def execute_many(self, sql: str, params_list: list) -> int:
        """
        批量执行SQL（executemany）
        :param sql: SQL模板
        :param params_list: 参数列表
        :return: 受影响行数
        """
        self._ensure_connected()
        try:
            with self._connection.cursor() as cursor:
                rows = cursor.executemany(sql, params_list)
                self._connection.commit()
                log.debug(f"[MySQL] 批量执行SQL: {sql}，批次数: {len(params_list)}，影响行数: {rows}")
                return rows
        except Exception as e:
            self._connection.rollback()
            log.error(f"[MySQL] 批量执行失败已回滚: {sql}，错误: {e}")
            raise

    def __enter__(self):
        """支持with语句"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """with语句退出时自动关闭连接"""
        self.close()


class RedisHandler:
    """Redis 处理器"""

    def __init__(self, **kwargs):
        try:
            import redis
            self._redis_lib = redis
        except ImportError:
            raise ImportError("请先安装redis: pip install redis")

        redis_cfg = config.db_config.get("redis", {})
        self._client = self._redis_lib.Redis(
            host=kwargs.get("host",     redis_cfg.get("host", "localhost")),
            port=kwargs.get("port",     redis_cfg.get("port", 6379)),
            password=kwargs.get("password", redis_cfg.get("password", None)),
            db=kwargs.get("db",         redis_cfg.get("db", 0)),
            decode_responses=True,      # 自动将bytes解码为str
        )
        log.info("[Redis] 客户端初始化完成")

    def get(self, key: str) -> Optional[str]:
        """获取字符串值"""
        value = self._client.get(key)
        log.debug(f"[Redis] GET {key} = {value}")
        return value

    def set(self, key: str, value: Any, ex: int = None):
        """
        设置字符串值
        :param key: 键
        :param value: 值
        :param ex: 过期时间（秒），None表示永不过期
        """
        self._client.set(key, value, ex=ex)
        log.debug(f"[Redis] SET {key} = {value}，过期: {ex}s")

    def delete(self, *keys: str) -> int:
        """删除一个或多个key，返回删除数量"""
        count = self._client.delete(*keys)
        log.debug(f"[Redis] DEL {keys}，删除数量: {count}")
        return count

    def exists(self, key: str) -> bool:
        """判断key是否存在"""
        return bool(self._client.exists(key))

    def hget(self, name: str, key: str) -> Optional[str]:
        """获取Hash字段值"""
        value = self._client.hget(name, key)
        log.debug(f"[Redis] HGET {name} {key} = {value}")
        return value

    def hset(self, name: str, key: str, value: Any):
        """设置Hash字段值"""
        self._client.hset(name, key, value)
        log.debug(f"[Redis] HSET {name} {key} = {value}")

    def hgetall(self, name: str) -> dict:
        """获取Hash所有字段"""
        result = self._client.hgetall(name)
        log.debug(f"[Redis] HGETALL {name} = {result}")
        return result

    def expire(self, key: str, seconds: int):
        """设置key过期时间"""
        self._client.expire(key, seconds)
        log.debug(f"[Redis] EXPIRE {key} {seconds}s")

    def flush_db(self):
        """清空当前数据库（慎用！）"""
        self._client.flushdb()
        log.warning("[Redis] 当前数据库已清空！")
