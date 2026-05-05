import asyncio
from mini_celery.app import MiniCeleryApp

# 1. 实例化我们的框架，确保你的本地 Redis 已经启动在 6379 端口
app = MiniCeleryApp(
    broker_url="redis://127.0.0.1:6379/0", backend_url="redis://127.0.0.1:6379/1"
)


# 2. 注册一个测试任务
@app.task(queue="default")
def calculate_order(order_id: int, amount: float):
    print(f"💰 正在处理订单 {order_id}，金额: {amount}...")
    import time

    time.sleep(2)  # 模拟耗时操作
    return {"order_id": order_id, "status": "paid", "amount": amount}


# 3. 编写一个客户端脚本来发送任务并等待结果
async def run_client():
    print("🚀 客户端：准备发送任务...")

    # 因为我们改成了纯异步架构，所以 delay 现在需要 await
    async_result = await calculate_order.delay(order_id=1001, amount=99.8)

    print(f"📦 客户端：任务已发送！拿到了凭证 ID: {async_result.task_id}")
    print("⏳ 客户端：开始通过网络轮询等待结果...")

    # 这里会触发你刚才重构的 AsyncResult.get() 进行 Redis 轮询
    final_result = await async_result

    print(f"🎉 客户端：拿到最终结果！{final_result}")


if __name__ == "__main__":
    asyncio.run(run_client())
