import redis
import json


class RedisBroker:
    def __init__(self, redis_url):
        self.client = redis.asyncio.from_url(redis_url)

    async def enqueue(self, payload, queue_name):
        await self.client.lpush(queue_name, json.dumps(payload))

    async def dequeue(self, queue_name):
        result = await self.client.brpop(queue_name)
        return json.loads(result[1])
