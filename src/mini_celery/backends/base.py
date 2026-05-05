from typing import Protocol


class BaseBackend(Protocol):
    def store_result(self, task_id: str, status: str, result: any): ...

    async def get_result(self, task_id: str): ...
