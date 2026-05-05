import redis
import json


class RedisBackend:
    def __init__(self, redis_url, expire=86400):
        self.client = redis.asyncio.from_url(redis_url)
        self.prefix = "celery-task-meta-{}"
        self.expire = expire

    async def store_result(self, task_id: str, status: str, result: any):
        key = self.prefix.format(task_id)
        data = {"status": status, "result": result}
        json_data = json.dumps(data)

        await self.client.setex(name=key, value=json_data, time=self.expire)

    async def get_result(self, task_id: str):
        key = self.prefix.format(task_id)
        result = await self.client.get(key)
        if result != None:
            return json.loads(result)
