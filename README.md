# API 接口自动化测试框架

## 目录
1. [框架简介](#框架简介)
2. [项目结构](#项目结构)
3. [环境安装](#环境安装)
4. [快速开始](#快速开始)
5. [配置说明](#配置说明)
6. [编写测试用例](#编写测试用例)
7. [变量与函数](#变量与函数)
8. [断言规则](#断言规则)
9. [数据提取](#数据提取)
10. [钩子机制](#钩子机制)
11. [运行测试](#运行测试)
12. [查看报告](#查看报告)
13. [高级用法](#高级用法)
14. [常见问题](#常见问题)

---

## 框架简介

本框架是一个基于 Python + pytest + requests 构建的通用接口自动化测试框架，具备以下核心能力：

| 能力             | 说明                                                    |
|------------------|---------------------------------------------------------|
| 多环境支持       | dev/test/prod 一键切换，支持环境变量覆盖                |
| YAML驱动         | 测试用例写在YAML文件中，无需修改代码                    |
| 变量池           | 用例间数据传递，支持跨用例引用提取值                    |
| 内置函数         | Faker造数、时间戳、UUID等开箱即用                       |
| 多种断言         | 状态码/相等/包含/正则/JSONPath等14种断言类型            |
| 数据提取         | JSONPath/正则/响应头/Cookie 四种提取方式                |
| 请求重试         | 网络异常自动重试，可配置次数和间隔                      |
| 会话管理         | 自动维护Cookie/Token，支持多会话隔离                    |
| 钩子机制         | 前置/后置钩子，支持签名注入、慢响应告警等               |
| 数据库支持       | MySQL/Redis 查询，支持DB数据作为断言来源                |
| 并发执行         | 基于pytest-xdist，支持多线程并发                        |
| 双报告           | allure美观报告 + pytest-html轻量报告                    |
| 完善日志         | 控制台彩色输出 + 文件持久化 + 按日期分割                |

---

## 项目结构

```
api_auto_framework/
├── config/                     # 配置模块
│   ├── config.yaml             # 全局配置（环境/DB/日志/重试）
│   └── config_manager.py       # 配置管理器（单例）
├── core/                       # 核心模块
│   ├── request_client.py       # HTTP请求客户端（框架核心）
│   ├── response_handler.py     # 响应处理器
│   ├── assertion.py            # 断言引擎
│   └── session_manager.py      # 会话管理器
├── data/                       # 测试数据
│   ├── test_cases/             # YAML用例文件目录
│   │   └── example_cases.yaml  # 示例用例
│   └── variables/              # 全局变量
│       └── global_vars.yaml    # 全局变量定义
├── utils/                      # 工具模块
│   ├── logger.py               # 日志工具
│   ├── data_parser.py          # 数据解析器（变量/函数替换）
│   ├── extractor.py            # 数据提取器
│   ├── encryptor.py            # 加密工具
│   └── db_handler.py           # 数据库处理器
├── hooks/                      # 钩子模块
│   ├── before_hooks.py         # 前置钩子（请求前执行）
│   └── after_hooks.py          # 后置钩子（响应后执行）
├── tests/                      # 测试执行层
│   ├── conftest.py             # pytest全局配置/fixture
│   └── test_runner.py          # 测试类/测试方法
├── reports/                    # 报告输出目录（自动创建）
├── logs/                       # 日志输出目录（自动创建）
├── run.py                      # 启动入口
└── requirements.txt            # 依赖清单
```

---

## 环境安装

### 1. Python版本要求
```bash
Python >= 3.10
```

### 2. 克隆项目
```bash
git clone https://github.com/yourname/api_auto_framework.git
cd api_auto_framework
```

### 3. 创建虚拟环境（推荐）
```bash
# 创建虚拟环境
python -m venv venv

# 激活（macOS/Linux）
source venv/bin/activate

# 激活（Windows）
venv\Scripts\activate
```

### 4. 安装依赖
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 5. 安装 Allure 命令行（可选，用于生成报告）
```bash
# macOS
brew install allure

# Windows（需要先安装scoop）
scoop install allure

# 验证安装
allure --version
```

---

## 快速开始

### Step 1：修改配置文件
编辑 `config/config.yaml`，配置你的测试环境地址：
```yaml
active_env: test

environments:
  test:
    base_url: "http://your-api-server.com"
    timeout: 30
    verify_ssl: false
```

### Step 2：编写测试用例
在 `data/test_cases/` 目录下创建 YAML 用例文件：
```yaml
# data/test_cases/my_cases.yaml
- name: "登录接口测试"
  method: POST
  path: /api/login
  json:
    username: "admin"
    password: "123456"
  asserts:
    - type: status_code
      expected: 200
    - type: equals
      actual: "jsonpath::$.code"
      expected: 0
  extract:
    token: "jsonpath::$.data.token"
```

### Step 3：运行测试
```bash
# 基础运行
python run.py

# 指定环境
python run.py -e test

# 指定测试文件
python run.py -t tests/test_runner.py

# 关键字过滤
python run.py -k test_login

# 并发执行（4线程）
python run.py -n 4

# 生成HTML报告
python run.py --report html
```

### Step 4：查看报告
```bash
# allure报告（自动打开浏览器）
allure serve reports/allure-results

# html报告（直接打开文件）
open reports/html/report_xxx.html
```

---

## 配置说明

### config.yaml 完整说明

```yaml
# 激活环境
active_env: test          # 可选: dev / test / prod

environments:
  test:
    base_url: "http://test-api.example.com"   # 接口基础地址
    timeout: 30                                # 请求超时（秒）
    verify_ssl: false                          # 是否验证SSL证书

database:
  mysql:
    host: "localhost"
    port: 3306
    user: "root"
    password: "123456"
    database: "test_db"

log:
  level: "DEBUG"           # 日志级别: DEBUG/INFO/WARNING/ERROR
  output_dir: "logs"       # 日志输出目录
  rotation: "00:00"        # 每天零点切割
  retention: "7 days"      # 保留7天

retry:
  max_attempts: 3          # 最大重试次数
  interval: 1              # 重试间隔（秒）

auth:
  type: "bearer"           # 认证类型: bearer/basic/none
  token: "your_token"      # 全局Token（可被用例覆盖）
```

### 环境变量覆盖
支持通过环境变量动态覆盖配置，无需修改文件：
```bash
# 切换环境
export ACTIVE_ENV=prod

# 覆盖BaseURL
export BASE_URL=http://custom-api.example.com

# 然后运行
python run.py
```

---

## 编写测试用例

### 用例字段完整说明

```yaml
- name: "用例名称"              # 必填：用例描述，用于日志和报告
  method: POST                  # 必填：HTTP方法 GET/POST/PUT/DELETE/PATCH
  path: /api/user/login         # 必填：接口路径（自动拼接base_url）
  base_url: "http://other.com"  # 可选：覆盖全局base_url（跨域测试）
  headers:                      # 可选：请求头
    Content-Type: application/json
    Authorization: "Bearer ${{token}}"
  params:                       # 可选：URL查询参数（GET请求）
    page: 1
    size: 10
  json:                         # 可选：JSON请求体（POST/PUT）
    username: "admin"
    password: "123456"
  data:                         # 可选：Form表单（multipart/form-data）
    username: "admin"
  files:                        # 可选：文件上传
    file: "./test.jpg"
  timeout: 60                   # 可选：超时时间（覆盖全局配置）
  asserts:                      # 可选：断言规则列表
    - type: status_code
      expected: 200
  extract:                      # 可选：数据提取规则
    token: "jsonpath::$.data.token"
```

### Python代码方式编写用例

```python
def test_login(self, session_client, data_parser):
    case = {
        "name":   "用户登录",
        "method": "POST",
        "path":   "/api/auth/login",
        "json": {
            "username": "admin",
            "password": "123456",
        },
        "asserts": [
            {"type": "status_code", "expected": 200},
            {"type": "equals", "actual": "jsonpath::$.code", "expected": 0},
        ],
        "extract": {
            "token": "jsonpath::$.data.token",
        },
    }
    session_client.send(case)
```

---

## 变量与函数

### 变量引用语法：`${{变量名}}`

变量需先通过 `extract` 提取或在全局变量文件中定义：
```yaml
# 在后续用例中引用前面提取的变量
- name: "获取用户信息"
  method: GET
  path: /api/user/info
  headers:
    Authorization: "Bearer ${{token}}"    # 引用已提取的token
  params:
    user_id: "${{user_id}}"              # 引用已提取的user_id
```

### 内置函数语法：`${函数名}`

| 函数名          | 说明               | 示例输出                     |
|-----------------|--------------------|------------------------------|
| `${fake_name}`  | 随机中文姓名       | 张三                         |
| `${fake_phone}` | 随机手机号         | 13812345678                  |
| `${fake_email}` | 随机邮箱           | test@example.com             |
| `${fake_address}`| 随机地址          | 北京市朝阳区xxx              |
| `${fake_id_card}`| 随机身份证号      | 110101199001011234           |
| `${fake_company}`| 随机公司名        | xxx科技有限公司              |
| `${timestamp}`  | 当前时间戳（秒）   | 1703123456                   |
| `${uuid}`       | 随机UUID           | 550e8400-e29b-41d4-a716-... |
| `${random_int}` | 随机整数           | 12345                        |
| `${today}`      | 今日日期           | 2024-01-15                   |
| `${now}`        | 当前日期时间       | 2024-01-15 10:30:00          |

```yaml
# 在用例中使用内置函数
- name: "创建用户"
  method: POST
  path: /api/user/create
  json:
    name: "${fake_name}"
    phone: "${fake_phone}"
    email: "${fake_email}"
    request_id: "${uuid}"
    create_time: "${timestamp}"
```

### 注册自定义函数

```python
# 在conftest.py或测试代码中注册
def my_token_func():
    return generate_special_token()

data_parser.register_function("my_token", my_token_func)

# 然后在YAML中使用
# json:
#   token: "${my_token}"
```

---

## 断言规则

### 断言规则格式
```yaml
asserts:
  - type: 断言类型
    actual: 实际值来源    # 部分类型不需要
    expected: 期望值      # 部分类型不需要
```

### 支持的断言类型

| 断言类型          | 说明             | 示例                                                                 |
|-------------------|------------------|----------------------------------------------------------------------|
| `status_code`     | 响应状态码       | `{type: status_code, expected: 200}`                                |
| `equals`          | 完全相等         | `{type: equals, actual: "jsonpath::$.code", expected: 0}`           |
| `not_equals`      | 不相等           | `{type: not_equals, actual: "jsonpath::$.code", expected: -1}`      |
| `contains`        | 包含             | `{type: contains, actual: "jsonpath::$.msg", expected: "success"}`  |
| `not_contains`    | 不包含           | `{type: not_contains, actual: "jsonpath::$.msg", expected: "error"}`|
| `startswith`      | 以...开头        | `{type: startswith, actual: "jsonpath::$.url", expected: "https"}`  |
| `endswith`        | 以...结尾        | `{type: endswith, actual: "jsonpath::$.file", expected: ".jpg"}`    |
| `greater_than`    | 大于             | `{type: greater_than, actual: "jsonpath::$.total", expected: 0}`    |
| `less_than`       | 小于             | `{type: less_than, actual: "
| `is_null`         | 为空             | `{type: is_null, actual: "jsonpath::$.data.error"}`                 |
| `not_null`        | 不为空           | `{type: not_null, actual: "jsonpath::$.data.token"}`                |
| `regex_match`     | 正则匹配         | `{type: regex_match, actual: "jsonpath::$.phone", expected: "^1[3-9]\\d{9}$"}` |
| `jsonpath_exists` | JSONPath路径存在 | `{type: jsonpath_exists, path: "$.data.token"}`                     |
| `response_time`   | 响应时间（毫秒） | `{type: response_time, expected: 3000}`                             |

### actual 值来源说明

| 来源格式                    | 说明                     | 示例                                |
|-----------------------------|--------------------------|-------------------------------------|
| `jsonpath::$.data.token`    | 从响应体JSONPath取值     | `actual: "jsonpath::$.data.token"`  |
| `header::Content-Type`      | 从响应头取值             | `actual: "header::Content-Type"`    |
| `status_code`               | 响应状态码               | `actual: "status_code"`             |
| 直接值                      | 直接使用该值             | `actual: "hello"`                   |

### 完整断言示例

```yaml
asserts:
  # 1. 状态码断言
  - type: status_code
    expected: 200

  # 2. 业务码相等断言（JSONPath取值）
  - type: equals
    actual: "jsonpath::$.code"
    expected: 0

  # 3. 消息包含断言
  - type: contains
    actual: "jsonpath::$.msg"
    expected: "success"

  # 4. Token不为空断言
  - type: not_null
    actual: "jsonpath::$.data.token"

  # 5. 列表长度大于0断言
  - type: greater_than
    actual: "jsonpath::$.data.total"
    expected: 0

  # 6. 手机号格式正则断言
  - type: regex_match
    actual: "jsonpath::$.data.phone"
    expected: "^1[3-9]\\d{9}$"

  # 7. 响应时间断言（3秒内）
  - type: response_time
    expected: 3000

  # 8. 响应头断言
  - type: equals
    actual: "header::Content-Type"
    expected: "application/json;charset=UTF-8"

  # 9. JSONPath路径存在性断言
  - type: jsonpath_exists
    path: "$.data.user_id"

  # 10. 不包含错误信息断言
  - type: not_contains
    actual: "jsonpath::$.msg"
    expected: "error"
```

---

## 数据提取

### 提取规则格式
```yaml
extract:
  变量名: "提取规则"
```

### 支持的提取方式

| 提取方式        | 格式                          | 示例                                          |
|-----------------|-------------------------------|-----------------------------------------------|
| JSONPath提取    | `jsonpath::JSONPath表达式`    | `token: "jsonpath::$.data.token"`             |
| 正则提取        | `regex::正则表达式`           | `order_no: "regex::orderNo=(\\w+)"`           |
| 响应头提取      | `header::头字段名`            | `content_type: "header::Content-Type"`        |
| Cookie提取      | `cookie::Cookie名`            | `session_id: "cookie::JSESSIONID"`            |
| 状态码提取      | `status_code`                 | `code: "status_code"`                         |

### 完整提取示例

```yaml
- name: "登录并提取多个变量"
  method: POST
  path: /api/auth/login
  json:
    username: "admin"
    password: "123456"
  extract:
    # JSONPath提取（最常用）
    token:        "jsonpath::$.data.token"
    user_id:      "jsonpath::$.data.user_id"
    username:     "jsonpath::$.data.username"
    expire_time:  "jsonpath::$.data.expire_time"

    # 正则提取（适用于非标准JSON响应）
    trace_id:     "regex::traceId=(\\w+)"

    # 响应头提取
    request_id:   "header::X-Request-Id"

    # Cookie提取
    session_id:   "cookie::JSESSIONID"

    # 状态码提取
    resp_code:    "status_code"

# 后续用例引用提取的变量
- name: "使用提取的变量"
  method: GET
  path: /api/order/list
  headers:
    Authorization: "Bearer ${{token}}"
    X-User-Id: "${{user_id}}"
  params:
    user_id: "${{user_id}}"
```

### Python代码中操作变量池

```python
# 手动设置变量
data_parser.set_variable("custom_token", "my_token_value")

# 读取变量
token = data_parser.get_variable("token")

# 批量更新变量
data_parser.update_variables({
    "env": "test",
    "version": "1.0.0",
})

# 查看所有变量
all_vars = data_parser.get_all_variables()
print(all_vars)

# 清空变量池
data_parser.clear_variables()
```

---

## 钩子机制

### 前置钩子（before_hooks）
在请求发送前执行，可修改请求数据：

```python
# conftest.py 中注册钩子

from hooks.before_hooks import (
    add_timestamp_hook,    # 自动注入时间戳
    add_trace_id_hook,     # 自动注入TraceId
    add_sign_hook,         # 自动签名
    add_content_type_hook, # 自动设置Content-Type
)

# 注册到客户端
client.add_before_hook(add_timestamp_hook)
client.add_before_hook(add_trace_id_hook)
client.add_before_hook(add_sign_hook(secret="your_secret_key"))
client.add_before_hook(add_content_type_hook("application/json"))
```

### 后置钩子（after_hooks）
在收到响应后执行，可处理响应数据：

```python
from hooks.after_hooks import (
    log_slow_response_hook,      # 慢响应告警
    save_response_hook,          # 保存响应到文件
    assert_no_server_error_hook, # 5xx错误告警
)

# 注册到客户端
client.add_after_hook(log_slow_response_hook(threshold_ms=2000))
client.add_after_hook(assert_no_server_error_hook)
client.add_after_hook(save_response_hook("reports/last_response.json"))
```

### 自定义钩子

```python
# 自定义前置钩子：动态注入签名
def my_sign_hook(request_data: dict):
    import hashlib, time
    params = request_data.get("json", {})
    ts = str(int(time.time()))
    sign_str = f"ts={ts}&secret=my_secret"
    params["ts"]   = ts
    params["sign"] = hashlib.md5(sign_str.encode()).hexdigest()

client.add_before_hook(my_sign_hook)

# 自定义后置钩子：提取响应中的新Token并刷新会话
def auto_refresh_token_hook(response):
    try:
        data = response.json()
        new_token = data.get("data", {}).get("new_token")
        if new_token:
            # 更新会话Token
            response_session = response.request  # 可通过此方式访问请求信息
            log.info(f"[钩子] Token已自动刷新: {new_token[:20]}...")
    except Exception:
        pass

client.add_after_hook(auto_refresh_token_hook)
```

---

## 运行测试

### 基础运行命令

```bash
# 运行所有测试（默认test环境，allure报告）
python run.py

# 指定环境运行
python run.py -e dev
python run.py -e prod

# 指定测试文件
python run.py -t tests/test_runner.py

# 指定测试类或方法
python run.py -t tests/test_runner.py::TestExampleAPI
python run.py -t tests/test_runner.py::TestExampleAPI::test_user_login
```

### 过滤运行

```bash
# 关键字过滤（用例名包含login的）
python run.py -k login

# 标签过滤（需要在用例上添加@pytest.mark.smoke）
python run.py -m smoke

# 组合过滤
python run.py -k login -m smoke
```

### 并发运行

```bash
# 4线程并发（适合用例间无依赖的场景）
python run.py -n 4

# 自动检测CPU核心数
python run.py -n auto
```

### 失败重跑

```bash
# 失败用例重跑2次
python run.py --reruns 2
```

### 报告类型

```bash
# 生成allure报告（默认）
python run.py --report allure

# 生成html报告
python run.py --report html

# 同时生成两种报告
python run.py --report both
```

### 直接使用pytest命令

```bash
# 直接运行pytest
pytest tests/ -v -s

# 生成allure报告数据
pytest tests/ --alluredir=reports/allure-results --clean-alluredir

# 生成html报告
pytest tests/ --html=reports/report.html --self-contained-html

# 并发+重跑+allure
pytest tests/ -n 4 --reruns 2 --alluredir=reports/allure-results
```

---

## 查看报告

### Allure 报告

```bash
# 方式1：启动本地服务查看（推荐）
allure serve reports/allure-results

# 方式2：先生成静态HTML再打开
allure generate reports/allure-results -o reports/allure-report --clean
open reports/allure-report/index.html    # macOS
start reports/allure-report/index.html   # Windows
```

### Allure 报告功能说明

| 功能         | 说明                                   |
|--------------|----------------------------------------|
| 总览         | 通过率饼图、用例趋势图                 |
| 用例列表     | 按Epic/Feature/Story分层展示           |
| 用例详情     | 请求数据、响应数据、断言结果           |
| 失败分析     | 失败截图、错误堆栈                     |
| 环境信息     | 测试环境、BaseURL等                    |
| 历史趋势     | 多次执行结果对比                       |

### pytest-html 报告

```bash
# 直接打开HTML文件
open reports/html/report_20240115_103000.html
```

---

## 高级用法

### 1. 多接口依赖（用例编排）

```yaml
# 用例1：登录，提取token
- name: "Step1-用户登录"
  method: POST
  path: /api/auth/login
  json:
    username: "admin"
    password: "123456"
  extract:
    token: "jsonpath::$.data.token"
    user_id: "jsonpath::$.data.user_id"

# 用例2：使用token创建订单，提取order_id
- name: "Step2-创建订单"
  method: POST
  path: /api/order/create
  headers:
    Authorization: "Bearer ${{token}}"
  json:
    user_id: "${{user_id}}"
    product_id: 1001
    quantity: 2
  extract:
    order_id: "jsonpath::$.data.order_id"

# 用例3：查询订单，使用order_id
- name: "Step3-查询订单"
  method: GET
  path: /api/order/detail
  headers:
    Authorization: "Bearer ${{token}}"
  params:
    order_id: "${{order_id}}"
  asserts:
    - type: equals
      actual: "jsonpath::$.data.status"
      expected: "pending"
```

### 2. 数据库联合断言

```python
# 在测试方法中结合数据库验证
def test_create_user_with_db(self, session_client, data_parser):
    # 发送创建用户请求
    case = {
        "name":   "创建用户",
        "method": "POST",
        "path":   "/api/user/create",
        "json":   {"username": "db_test_user", "phone": "13800138000"},
        "asserts": [{"type": "status_code", "expected": 200}],
        "extract": {"new_user_id": "jsonpath::$.data.id"},
    }
    session_client.send(case)

    # 从数据库验证数据已正确写入
    from utils.db_handler import MySQLHandler
    with MySQLHandler() as db:
        user_id = data_parser.get_variable("new_user_id")
        result = db.execute_one(
            "SELECT * FROM users WHERE id = %s", (user_id,)
        )
        assert result is not None,             "数据库中未找到新用户"
        assert result["username"] == "db_test_user", "用户名不匹配"
        assert result["phone"] == "13800138000",     "手机号不匹配"
```

### 3. 参数化测试

```python
# Python参数化
@pytest.mark.parametrize("username,password,expected_code", [
    ("admin",    "123456",      0),
    ("admin",    "wrongpass",   401),
    ("",         "",            400),
    ("notexist", "123456",      404),
])
def test_login_cases(self, func_client, username, password, expected_code):
    case = {
        "name":   f"登录测试-{username}",
        "method": "POST",
        "path":   "/api/auth/login",
        "json":   {"username": username, "password": password},
        "asserts": [
            {"type": "status_code", "expected": 200},
            {"type": "equals", "actual": "jsonpath::$.code", "expected": expected_code},
        ],
    }
    func_client.send(case)
```

```yaml
# YAML参数化（在global_vars.yaml中定义参数化数据）
login_cases:
  - username: "admin"
    password: "123456"
    expected_code: 0
  - username: "admin"
    password: "wrongpass"
    expected_code: 401
  - username: ""
    password: ""
    expected_code: 400
```

```python
# 读取YAML参数化数据执行测试
def test_login_from_yaml(self, func_client, data_parser):
    # 从全局变量中读取参数化数据
    login_cases = data_parser.get_variable("login_cases", [])
    
    for case_data in login_cases:
        case = {
            "name":   f"参数化登录-{case_data['username']}",
            "method": "POST",
            "path":   "/api/auth/login",
            "json": {
                "username": case_data["username"],
                "password": case_data["password"],
            },
            "asserts": [
                {"type": "status_code", "expected": 200},
                {
                    "type":     "equals",
                    "actual":   "jsonpath::$.code",
                    "expected": case_data["expected_code"],
                },
            ],
        }
        func_client.send(case)
```

### 4. 加密签名示例

```python
from utils.encryptor import Encryptor

# MD5加密密码
encrypted_pwd = Encryptor.md5("my_password")

# 生成请求签名
params = {"user_id": 1, "timestamp": "1703123456"}
sign = Encryptor.sign(params, secret="my_secret_key")

# HMAC-SHA256签名
hmac_sign = Encryptor.hmac_sha256(key="secret", text="data_to_sign")

# Basic Auth
auth_header = Encryptor.basic_auth("username", "password")
# 输出: "Basic dXNlcm5hbWU6cGFzc3dvcmQ="

# 在用例中使用
case = {
    "name":   "带签名的请求",
    "method": "POST",
    "path":   "/api/order/create",
    "headers": {
        "Authorization": auth_header,
    },
    "json": {
        "user_id":   1,
        "timestamp": Encryptor.md5(str(int(__import__("time").time()))),
        "sign":      sign,
    },
}
```

### 5. Redis操作示例

```python
from utils.db_handler import RedisHandler

def test_with_redis(self, session_client, data_parser):
    redis = RedisHandler()
    
    # 发送验证码接口
    case = {
        "name":   "发送验证码",
        "method": "POST",
        "path":   "/api/sms/send",
        "json":   {"phone": "13800138000"},
        "asserts": [{"type": "status_code", "expected": 200}],
    }
    session_client.send(case)
    
    # 从Redis中读取验证码（绕过短信，直接获取）
    sms_code = redis.get("sms:13800138000")
    assert sms_code is not None, "Redis中未找到验证码"
    
    # 使用验证码登录
    data_parser.set_variable("sms_code", sms_code)
    login_case = {
        "name":   "验证码登录",
        "method": "POST",
        "path":   "/api/auth/login_by_sms",
        "json": {
            "phone": "13800138000",
            "code":  sms_code,
        },
        "asserts": [
            {"type": "status_code", "expected": 200},
            {"type": "equals", "actual": "jsonpath::$.code", "expected": 0},
        ],
        "extract": {"token": "jsonpath::$.data.token"},
    }
    session_client.send(login_case)
```

### 6. 文件上传示例

```python
# 方式1：使用快捷方法
response = session_client.upload(
    path="/api/file/upload",
    file_path="./test_files/test.jpg",
    field_name="file",
)

# 方式2：使用send方法
case = {
    "name":   "文件上传",
    "method": "POST",
    "path":   "/api/file/upload",
    "headers": {
        "Authorization": f"Bearer {data_parser.get_variable('token')}",
    },
    "files": {
        "file": open("./test_files/test.jpg", "rb"),
    },
    "asserts": [
        {"type": "status_code",  "expected": 200},
        {"type": "not_null", "actual": "jsonpath::$.data.file_url"},
    ],
    "extract": {
        "file_url": "jsonpath::$.data.file_url",
    },
}
session_client.send(case)
```

### 7. 多会话隔离（多用户并发场景）

```python
def test_multi_user_scenario(self, data_parser):
    # 用户A的会话
    client_a = RequestClient(
        session_name="user_a",
        variable_pool={}
    )
    # 用户B的会话
    client_b = RequestClient(
        session_name="user_b",
        variable_pool={}
    )

    # 用户A登录
    client_a.send({
        "name":   "用户A登录",
        "method": "POST",
        "path":   "/api/auth/login",
        "json":   {"username": "user_a", "password": "pass_a"},
        "extract": {"token_a": "jsonpath::$.data.token"},
    })

    # 用户B登录
    client_b.send({
        "name":   "用户B登录",
        "method": "POST",
        "path":   "/api/auth/login",
        "json":   {"username": "user_b", "password": "pass_b"},
        "extract": {"token_b": "jsonpath::$.data.token"},
    })

    # 两个用户互不干扰，各自维护独立Session
    client_a.close()
    client_b.close()
```

### 8. 自定义pytest标签

```python
# 在测试方法上添加标签
@pytest.mark.smoke          # 冒烟测试
@pytest.mark.regression     # 回归测试
@pytest.mark.p0             # 优先级P0
def test_critical_login(self, session_client):
    pass

# 运行指定标签
# python run.py -m smoke
# python run.py -m "smoke and p0"
# python run.py -m "smoke or regression"
```

```ini
# pytest.ini 中注册自定义标签（避免warning）
[pytest]
markers =
    smoke: 冒烟测试用例
    regression: 回归测试用例
    p0: P0级别用例
    p1: P1级别用例
    p2: P2级别用例
```

---

## 常见问题

### Q1：如何切换测试环境？

```bash
# 方式1：修改config.yaml中的active_env字段
active_env: prod

# 方式2：命令行参数指定（推荐，不需要改文件）
python run.py -e prod

# 方式3：环境变量（适合CI/CD）
export ACTIVE_ENV=prod
python run.py
```

---

### Q2：变量提取后在下一个用例中取不到值？

原因：两个用例使用了不同的 `data_parser` 实例，变量池不共享。

解决：确保使用 `session_client` 和 `session` 级别的 `data_parser` fixture，
不要在每个测试方法中单独创建 `DataParser()` 实例。

```python
# ❌ 错误：每次创建新实例，变量池不共享
def test_case(self):
    parser = DataParser()   # 新实例，变量池为空

# ✅ 正确：使用fixture注入的共享实例
def test_case(self, session_client, data_parser):
    # data_parser 是session级别共享实例
    token = data_parser.get_variable("token")
```

---

### Q3：如何跳过某条用例？

```python
# 方式1：pytest.mark.skip
@pytest.mark.skip(reason="接口暂未开发完成")
def test_not_ready(self):
    pass

# 方式2：条件跳过
@pytest.mark.skipif(
    condition=config.active_env == "prod",
    reason="生产环境不执行此用例"
)
def test_skip_on_prod(self):
    pass
```

---

### Q4：如何处理HTTPS证书验证失败？

```yaml
# config.yaml 中关闭SSL验证
environments:
  test:
    verify_ssl: false
```

```python
# 或在单个用例中指定
case = {
    "name":   "HTTPS接口",
    "method": "GET",
    "path":   "/api/secure",
    "verify": False,   # 单用例关闭SSL验证
}
```

---

### Q5：如何设置全局请求头？

```python
# 方式1：在conftest.py的session_client fixture中设置
@pytest.fixture(scope="session")
def session_client(data_parser):
    client = RequestClient(variable_pool=data_parser._variables)
    # 设置全局请求头
    client._session_manager.set_headers({
        "X-App-Version": "1.0.0",
        "X-Platform":    "iOS",
        "X-Channel":     "AppStore",
    })
    yield client
    client.close()

# 方式2：在config.yaml的auth配置中设置全局Token
auth:
  type: "bearer"
  token: "your_global_token_here"
```

---

### Q6：测试报告中如何展示更多信息？

```python
import allure

@allure.epic("订单模块")
@allure.feature("订单创建")
@allure.story("正常下单")
@allure.title("测试正常商品下单流程")
@allure.description("验证用户在余额充足情况下可正常下单")
@allure.severity(allure.severity_level.CRITICAL)
def test_create_order(self, session_client):
    with allure.step("步骤1：登录获取Token"):
        # 登录逻辑
        pass
    
    with allure.step("步骤2：创建订单"):
        # 下单逻辑
        pass
    
    with allure.step("步骤3：验证订单状态"):
        # 验证逻辑
        pass
    
    # 附加额外信息
    allure.attach("订单号: ORDER_123", name="订单信息", 
                  attachment_type=allure.attachment_type.TEXT)
```

---

### Q7：如何在CI/CD中集成？

```yaml
# .github/workflows/api_test.yml (GitHub Actions示例)
name: API自动化测试

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  schedule:
    - cron: '0 2 * * *'    # 每天凌晨2点定时执行

jobs:
  api-test:
    runs-on: ubuntu-latest
    steps:
      - name: 检出代码
        uses: actions/checkout@v3

      - name: 安装Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: 安装依赖
        run: pip install -r requirements.txt

      - name: 运行测试
        env:
          ACTIVE_ENV: test
          BASE_URL: ${{ secrets.TEST_BASE_URL }}
        run: python run.py -e test --report allure

      - name: 上传测试报告
        uses: actions/upload-artifact@v3
        if: always()
        with:
          name: allure-results
          path: reports/allure-results/
```

---

### Q8：如何调试单个用例？

```bash
# 方式1：直接运行指定测试方法
pytest tests/test_runner.py::TestExampleAPI::test_user_login -v -s

# 方式2：使用关键字过滤
pytest tests/ -k "test_user_login" -v -s

# 方式3：在代码中临时添加断点
import pdb; pdb.set_trace()

# 方式4：使用pytest的--pdb参数（失败时自动进入调试）
pytest tests/ -k "test_login" --pdb
```

---

## 框架扩展指南

### 添加新的内置函数

```python
# utils/data_parser.py 中的 BUILTIN_FUNCTIONS 添加
BUILTIN_FUNCTIONS = {
    # ... 已有函数 ...
    "my_custom_func": lambda: your_custom_logic(),
}

# 或动态注册
data_parser.register_function("my_func", lambda: "custom_value")
```

### 添加新的断言类型

```python
# core/assertion.py 的 assert_map 中添加
assert_map = {
    # ... 已有断言 ...
    "my_assert": self._my_assert_method,
}

def _my_assert_method(self, actual: Any, expected: Any):
    """自定义断言逻辑"""
    if not your_condition(actual, expected):
        raise AssertionError(f"自定义断言失败: actual={actual}, expected={expected}")
```

### 添加新的数据提取方式

```python
# utils/extractor.py 的 _do_extract 中添加
def _do_extract(self, response, rule: str):
    # ... 已有提取方式 ...
    
    # 新增：XML提取
    if rule.startswith("xpath::"):
        xpath = rule[len("xpath::"):]
        return self._by_xpath(response.text, xpath)

def _by_xpath(self, text: str, xpath: str):
    """XPath提取（需要安装lxml）"""
    from lxml import etree
    root = etree.fromstring(text.encode())
    result = root.xpath(xpath)
    return result[0] if result else None
```

---

## 版本历史

| 版本  | 日期       | 更新内容                                   | |
|-------|------------|-------------------------------------------------|
| 1.0.0 | 2024-01-01 | 初始版本，基础HTTP请求、断言、提取功能          |
| 1.1.0 | 2024-02-01 | 新增Faker内置函数、数据库支持、Redis支持        |
| 1.2.0 | 2024-03-01 | 新增钩子机制、多会话隔离、文件上传支持          |
| 1.3.0 | 2024-04-01 | 新增allure报告集成、并发执行、失败重跑          |
| 1.4.0 | 2024-05-01 | 新增加密工具、签名支持、CI/CD集成示例           |

---

## 联系与贡献

- 提交Issue：https://github.com/yourname/api_auto_framework/issues
- 贡献代码：Fork后提交Pull Request
- 文档改进：欢迎完善README和注释

---

> 本框架基于 MIT 协议开源，欢迎自由使用和二次开发。


