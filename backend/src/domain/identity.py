import re
from dataclasses import dataclass


class InvalidUsername(ValueError):
    pass


def normalize_username(username: str) -> str:
    return username.strip().casefold()


@dataclass(frozen=True)
class UserAccount:
    id: str
    username: str

    @classmethod
    def register(cls, user_id: str, username: str) -> "UserAccount":
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username.strip()):
            raise InvalidUsername(
                "Username must be 3 to 30 letters, digits, or underscores."
            )
        return cls(user_id, normalize_username(username))
