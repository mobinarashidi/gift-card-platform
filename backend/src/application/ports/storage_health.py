from typing import Protocol


class StorageHealth(Protocol):
    def is_available(self) -> bool:
        ...
