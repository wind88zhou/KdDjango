# TestDev Platform 测试开发平台

基于 `wind88zhou/KdDjango` 原仓库改造，在 Django 3.2 LTS 体系内构建的六合一测试开发平台。

## 一、启动方式

```bash
cd D:\00Download\workbuddy19006608017\KdDjango-platform
python manage.py runserver 127.0.0.1:8000
```

访问 http://127.0.0.1:8000/ 进入总览看板。

依赖：`pip install -r requirements.txt`（Django 3.2.25 / requests / playwright / locust）。
本环境额外需要：`jsonpath`（遗留源码依赖）、`_compat.py` 提供的 cgi 垫片（Python 3.13 兼容）。

## 二、六大测试能力

| 模块 | 路径 | 核心能力 |
|------|------|----------|
| 接口测试 | `/api-test/` | HTTP 用例管理、状态码与 JSON 路径断言、单用例/批量执行、JSON 报告导出 |
| UI 自动化 | `/ui-test/` | Playwright 步骤编排（fill/click/goto/wait/assert_text/screenshot）、执行日志、独立脚本导出 |
| 性能测试 | `/perf-test/` | 内置线程池并发压测，采集 TPS/平均响应/P95，支持导出 Locust 脚本 |
| 用例与报告 | `/case/` | 测试计划、用例库、优先级与执行状态跟踪、报告快照生成、看板统计 |
| AI 测试 | `/ai-test/` | 评测集管理、本地基准模式与 OpenAI 兼容端点评测、相似度评分 |
| AI 数据标注 | `/label/` | 标注任务、批量数据导入、标注工作台、JSON 结果导出 |

## 三、跨模块能力（扩展）

### 1. 统一报告中心 `/reports/`

- 聚合六个模块的执行记录：接口/UI 运行结果、压测请求成功率、用例执行状态、AI 评测结果、标注准确率。
- 总体通过率、模块健康度进度条、最近 N 天执行趋势图（Chart.js）、最近 20 条执行记录。
- 支持按 7 / 14 / 30 天切换，可导出完整 JSON 与独立 HTML 报告。

### 2. 开放 API `/openapi/`

供 Jenkins、GitLab CI 等流水线调用，采用 Bearer Token 鉴权。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/openapi/status/` | 平台总览与各模块通过率 |
| GET | `/openapi/cases/<module>/` | 用例列表，`module` 可选 api / ui / case / ai |
| POST | `/openapi/run/api/<id>/` | 执行接口用例 |
| POST | `/openapi/run/ui/<id>/` | 执行 UI 用例 |
| POST | `/openapi/run/perf/<id>/` | 执行压测任务 |

在 `/openapi/` 页面创建令牌后调用：

```bash
curl -X GET http://127.0.0.1:8000/openapi/status/ \
  -H "Authorization: Bearer YOUR_TOKEN"
```

未携带或携带无效令牌时返回 401。执行类接口为同步执行，返回结果写入数据库并可在统一报告中心查看。

### 3. Allure 报告 `/allure/`

- 将六个模块的全部执行记录转换为 Allure2 兼容的 `*-result.json`，包含 status、labels、steps、description、statusDetails。
- 生成自包含 HTML 报告（无外部依赖，可直接打开）；若安装了 Allure CLI，会自动调用 `allure generate` 生成原生报告。
- 支持下载 Allure results ZIP（`allure serve <解压目录>` 可在本地启动原生 Allure 服务）、下载 HTML、历史报告管理与删除。
- 未安装 CLI 时：`pip install allure-pytest` 并另行安装 Allure 命令行工具即可启用原生报告。

### 4. 测试计划定时调度 `/scheduler/`

- 支持固定间隔（秒）与 5 字段 Cron 表达式（分 时 日 月 周，支持 `*`、步长 `*/n`、列表、范围）。
- 任务类型覆盖接口测试、UI 自动化、性能测试、AI 评测；后台守护线程每 5 秒检查到期任务并同步执行，结果写入执行日志。
- Web 界面提供创建、启停、立即执行、日志查看与删除；调度线程随 Django 进程自动启动（可用 `TESTDEV_NO_SCHEDULER=1` 禁用）。

## 四、与原项目的关系

- 原仓库的 `kdapp` / `funLife` / `KdTestApp` 三个应用的完整源码保留在 `legacy_src/` 与项目根目录，供查阅参考。
- 原因：原项目两个应用同时映射 `bookinfo` 表，迁移互相冲突；平台功能不依赖其数据模型，故未挂载其路由。如需恢复，需先解决表名冲突。
- 原 README.md 与 KDBIJI.MD 学习笔记已保留在 `legacy_src/KdDjango/`。

## 五、安全加固说明

原 `settings.py` 存在以下高危配置，已全部清除：

1. 公网 MySQL 地址与 root 明文密码 → 改为本地 SQLite（`db.sqlite3`）。
2. `DEBUG = True` → 通过环境变量 `TESTDEV_DEBUG` 控制，默认开发模式；生产置 0。
3. `ALLOWED_HOSTS = ['*']` → 开发环境限制为本机，生产通过 `TESTDEV_ALLOWED_HOSTS` 指定。
4. CSRF 中间件被注释 → 已恢复 `CsrfViewMiddleware`。
5. `SECRET_KEY` 硬编码 → 通过 `TESTDEV_SECRET_KEY` 环境变量注入。

生产部署前请设置上述环境变量，并创建管理员账号：`python manage.py createsuperuser`。

## 六、验证状态

- `python manage.py check`：通过（0 issues）。
- 数据库迁移：全部应用迁移成功，已写入演示数据。
- 页面连通性：全部关键页面（含统一报告中心、开放 API 文档）经 Django 测试客户端验证返回 200。
- 接口执行引擎：实测调用 httpbin.org 返回 200/pass，耗时约 1.3 秒。
- AI 相似度评分：实测 `similarity('北京','北京')=1.0`、`similarity('北京','上海')=0.0`。
- 开放 API：有效令牌调用 status / cases 返回 200，通过 API 触发接口用例执行成功；无令牌与错误令牌均返回 401。
- Allure 报告：生成 4 条结果（2 通过 / 2 跳过），results ZIP 含 5 个 JSON，详情与下载端点均 200。
- 定时调度：Cron 解析正确（`*/5 * * * *` 在 12:35 匹配、12:36 不匹配）；立即执行接口用例返回 pass，日志写入成功；创建任务返回 200 并计算下次执行时间。
- 兼容垫片补充 `cgi.valid_boundary`（bytes/str），解决 Python 3.13 下 multipart POST 解析失败问题。
