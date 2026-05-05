### 📄 阶段一：Mini-Celery 工业级产品需求规格说明书 (PRD)

**产品名称：** `mini-celery`
**产品定位：** 一个基于 Python `asyncio` 原生构建的、极简、高吞吐、支持热插拔的分布式任务调度框架。

#### 1. 核心模块与物理边界 (Architecture Domains)

框架必须被严格拆分为以下 5 个物理隔离的子系统：

- **1. 核心调度主板 (`app` & `task`)**
  - **职责**：负责任务的元类注册（Metaclass）、配置管理以及对外提供 `@task` 装饰器 API。
  - **契约**：业务方只能通过 `app` 实例来配置 Redis 地址，通过 `delay()` 方法下发任务，绝不允许业务方直接触碰底层的 Worker。
- **2. 消息队列防腐层 (`brokers`)**
  - **职责**：剥离单机的 `asyncio.Queue`，将任务序列化（JSON）后推送到真正的中间件中。
  - **契约**：必须定义严格的 `BaseBroker` 协议类。包含 `enqueue()` 和 `dequeue()` 方法。首发版本必须实现基于 Redis 的 `RedisBroker`。
- **3. 结果存储防腐层 (`backends`)**
  - **职责**：剥离单机的内存字典，将任务的执行结果和异常状态持久化。
  - **契约**：必须定义 `BaseBackend` 协议类。包含 `store_result()` 和 `get_result()` 方法。首发版本实现 `RedisBackend`，并为每个结果设置 TTL（过期时间），防止撑爆 Redis 内存。
- **4. 消费者绞肉机 (`worker`)**
  - **职责**：从 Broker 消费数据，反压控制，利用 `run_in_executor` 剥离阻塞任务，以及处理操作系统的 `SIGINT/SIGTERM` 信号实现优雅停机。
- **5. 命令行交互引擎 (`cli`)**
  - **职责**：为业务方提供类似 `celery -A main worker` 的终端启动能力，接管日志初始化。

#### 2. 非功能性约束 (架构师死线)

- **零侵入性**：业务方的代码里除了写 `@task`，绝对不允许包含任何 `mini-celery` 的内部状态流转代码。
- **内存防线**：任何时候，Worker 进程的内存必须稳定，绝不允许发生内存泄漏（OOM）。
- **优雅停机闭环**：收到 `Ctrl+C` 后，哪怕天塌下来，也必须保证在途任务执行完毕并写入 Backend 后才允许进程死亡。
- **类型安全**：全仓库必须覆盖 100% 的 Type Hints（类型注解）。

---

### 📂 阶段二：工程目录结构与脚手架

为了让你以后能顺利将框架打包上传到 Python 官方仓库（PyPI），我们必须采用现代化的 **`src` 布局（src-layout）**。这种布局能彻底解决本地包导入时的各种诡异 Bug。

#### 1. 目录拓扑图览

```text
mini-celery/
├── pyproject.toml       # 现代 Python 项目构建配置（你的产品的身份证）
├── README.md            # 开源项目的门面说明
├── src/                 # 源码必须全部锁死在这个目录里
│   └── mini_celery/
│       ├── __init__.py  # 暴露给业务方的顶级 API (如 TaskEngine)
│       ├── app.py       # 核心引擎类 (接管之前的 TaskEngine)
│       ├── task.py      # 元类、BaseTask 与 @task 装饰器
│       ├── worker.py    # 消费者协程集群与优雅停机
│       ├── cli.py       # 命令行入口
│       ├── exceptions.py# 框架自定义的专属异常类
│       ├── brokers/     # 消息队列插件包
│       │   ├── __init__.py
│       │   ├── base.py  # 接口协议
│       │   └── redis_broker.py # Redis 具体实现
│       ├── backends/    # 结果存储插件包
│       │   ├── __init__.py
│       │   ├── base.py  # 接口协议
│       │   └── redis_backend.py # Redis 具体实现
│       └── utils/       # 基础设施
│           ├── __init__.py
│           └── logger.py# 工业级日志配置
├── tests/               # 单元测试与验尸法庭存放处
└── examples/            # 给小白用户准备的 Demo 目录
```
