from .app import MiniCeleryApp
import asyncio
import signal
from concurrent.futures import ThreadPoolExecutor
from .task import GLOBAL_TASK_REGISTRY
import functools
from .utils.logger import get_logger

logger = get_logger("work")


class Worker:
    def __init__(self, concurrency=4):
        self.app = MiniCeleryApp()
        self.is_running = True
        self.concurrency = concurrency

        self.executor = ThreadPoolExecutor(
            max_workers=concurrency, thread_name_prefix="worker_task_"
        )

        self.loop = asyncio.get_event_loop()

        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda s=sig: asyncio.create_task(self.shutdown(s)))

    async def shutdown(self, sig):
        sig_name = sig.name if hasattr(sig, "name") else str(sig)
        logger.info(f"接收到信号 {sig_name}，正在启动停机程序...")
        self.is_running = False

        logger.info("正在关闭线程池，等待现有任务完成...")
        self.executor.shutdown(wait=True)

        logger.info("所有工作线程已安全退出。")
        tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        [task.cancel() for task in tasks]

        logger.info("Worker 已成功关闭。")
        self.loop.stop()

    async def start(self, queue_name="default"):
        logger.info(
            f"Worker 已启动，并发数: {self.concurrency}，监听队列: {queue_name}"
        )
        await self._consume(queue_name)

    async def _consume(self, queue_name):
        while self.is_running:
            try:
                payload = await self.app.broker.dequeue(queue_name)
                if payload:
                    asyncio.create_task(self._process_task(payload))
            except Exception as e:
                if self.is_running:
                    logger.error(f"消费循环异常: {e}")
                    await asyncio.sleep(1)

    async def _process_task(self, payload):
        task_id = payload.get("task_id")
        task_name = payload.get("task_name")
        kwargs = payload.get("kwargs", {})

        logger.info(f"开始执行任务 [{task_id}]: {task_name}")

        try:
            task_cls = GLOBAL_TASK_REGISTRY.get(task_name)
            if not task_cls:
                raise ValueError(f"任务 {task_name} 未在注册中心找到")

            task_instance = task_cls()

            func = functools.partial(task_instance.run, **kwargs)

            result = await self.loop.run_in_executor(self.executor, func)
            status = "SUCCESS"

        except Exception as e:
            result = str(e)
            status = "FAILED"

        try:
            await self.app.backend.store_result(task_id, status, result)
            logger.info(f"任务 [{task_id}] 结果已存入 Backend")
        except Exception as e:
            logger.error(f"Backend 写入异常: {e}")
