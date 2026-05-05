from .backends.redis_backend import RedisBackend
from .brokers.redis_broker import RedisBroker
from .task import task

context = None


class MiniCeleryApp:
    def __init__(
        self,
        broker_url="redis://127.0.0.1:6379/0",
        backend_url="redis://127.0.0.1:6379/1",
    ):
        global context
        context = self
        self.broker = RedisBroker(broker_url)
        self.backend = RedisBackend(backend_url)

    async def send_task(self, task_name, task_id, args, kwargs, queue_name="default"):
        payload = {
            "task_id": task_id,
            "task_name": task_name,
            "args": args,
            "kwargs": kwargs,
        }
        await self.broker.enqueue(payload, queue_name)

    def task(self, queue: str, retries: int = 3):
        return task(queue, retries)
