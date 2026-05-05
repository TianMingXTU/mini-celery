import uuid
from functools import update_wrapper
from inspect import signature
import asyncio

from .utils.logger import get_logger

logger = get_logger("task")
GLOBAL_TASK_REGISTRY = {}


class TaskRegistryMeta(type):
    def __new__(mcs, name, bases, namespace):
        """
        mcs: 元类本身 (MyMeta)
        name: 正在创建的类名 (字符串)
        bases: 正在创建的类的父类集合 (元组)
        attrs: 正在创建的类的属性/方法字典
        """
        if name == "BaseTask":
            return super().__new__(mcs, name, bases, namespace)

        new_class = super().__new__(mcs, name, bases, namespace)
        key = new_class.__name__
        GLOBAL_TASK_REGISTRY[key] = new_class
        print(GLOBAL_TASK_REGISTRY)
        return new_class


import asyncio


class AsyncResult:
    def __init__(self, task_id):
        self.task_id = str(task_id)
        self.status = "PENDING"
        self.data = None

    async def get(self, timeout=10.0, interval=0.5):
        from .app import context

        if context is None:
            raise RuntimeError("MiniCeleryApp context 未初始化，无法连接 Backend！")

        start_time = asyncio.get_event_loop().time()

        while True:
            meta = await context.backend.get_result(self.task_id)

            if meta:
                self.status = meta.get("status")
                self.data = meta.get("result")

                if self.status in ("SUCCESS", "FAILED"):
                    return self.data

            if (asyncio.get_event_loop().time() - start_time) > timeout:
                self.status = "TIMEOUT"
                raise TimeoutError(f"等待任务 {self.task_id} 结果超时！")

            await asyncio.sleep(interval)

    def __await__(self):
        return self.get().__await__()


class TypedField:
    def __init__(self, name, expected_type):
        self.name = name
        self.expected_type = expected_type

    def __set__(self, instance, value):
        if self.expected_type is not signature(lambda: None).empty and not isinstance(
            value, self.expected_type
        ):
            print(f"self.expected_type:{self.expected_type}")
            print(f"value:{value}")
            raise TypeError(
                f"TypeError: 参数 '{self.name}' 类型不匹配！期望 {self.expected_type.__name__}, 实际是 {type(value).__name__}"
            )

        instance.__dict__[self.name] = value


class BaseTask(metaclass=TaskRegistryMeta):
    pass


def task(queue: str, retries: int = 3):
    def decorate(func: function):
        sig = signature(func)

        descriptor_attrs = {
            "__doc__": func.__doc__,
            "__module__": func.__module__,
            "queue": queue,
            "retries": retries,
            "run": func,
        }

        for name, param in sig.parameters.items():
            descriptor_attrs[name] = TypedField(name, param.annotation)

        ValidatorClass = type(f"{func.__name__}", (BaseTask,), descriptor_attrs)

        class TaskWrapper:
            def __init__(self, original_func):
                self.original_func = original_func

                update_wrapper(self, original_func)

            async def delay(self, *args, **kwargs):
                task_id = uuid.uuid4()
                bound_args = sig.bind(*args, **kwargs)
                bound_args.apply_defaults()

                validator_instance = ValidatorClass()

                for name, value in bound_args.arguments.items():
                    setattr(validator_instance, name, value)

                task_payload = {
                    "task_id": str(task_id),
                    "task_name": self.__name__,
                    "args": args,
                    "kwargs": kwargs,
                    "queue_name": queue,
                }

                from .app import context

                if context is not None:
                    await context.send_task(**task_payload)

                return AsyncResult(task_id)

            def __call__(self, *args, **kwargs):
                return self.original_func(*args, **kwargs)

        return TaskWrapper(func)

    return decorate
