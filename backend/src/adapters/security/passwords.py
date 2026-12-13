from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes
from typing import Optional


class PBKDF2PasswordHasher:
    _ITERATIONS = 600_000

    def hash_password(self, password: str) -> str:
        salt = token_bytes(16)
        digest = self._derive(password, salt, self._ITERATIONS)
        return f"{self._ITERATIONS}${salt.hex()}${digest.hex()}"

    def verify(self, password: str, password_hash: Optional[str]) -> bool:
        if password_hash is None:
            salt, expected, iterations = bytes(16), bytes(32), self._ITERATIONS
        else:
            rounds, salt_hex, digest_hex = password_hash.split("$")
            salt, expected, iterations = (
                bytes.fromhex(salt_hex), bytes.fromhex(digest_hex), int(rounds)
            )

        matches = compare_digest(self._derive(password, salt, iterations), expected)
        return matches and password_hash is not None

    @staticmethod
    def _derive(password: str, salt: bytes, iterations: int) -> bytes:
        return pbkdf2_hmac("sha256", password.encode(), salt, iterations)
