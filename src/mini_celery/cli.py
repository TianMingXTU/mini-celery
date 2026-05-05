import argparse
import importlib
import asyncio
from .worker import Worker


async def main():
    parse = argparse.ArgumentParser()
    parse.add_argument("-A", "--app", type=str, required=True)
    parse.add_argument("-c", "--concurrency", type=int, default=4)
    args = parse.parse_args()

    try:
        module_path, value = args.app.split(":")
        module_obj = importlib.import_module(module_path)
        my_app = getattr(module_obj, value)
    except (ValueError, ImportError, AttributeError) as e:
        raise ImportError(f"无法加载模块或属性: {e}")

    worker = Worker(args.concurrency)
    await worker.start()

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
