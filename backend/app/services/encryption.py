
from cryptography.fernet import Fernet
from app.core.config import settings


def get_fernet() -> Fernet:
    key = settings.tenant_encryption_key
    if not key:
        raise RuntimeError("TENANT_ENCRYPTION_KEY is not configured")
    return Fernet(key.encode())


def encrypt_secret(value: str) -> str:
    return get_fernet().encrypt(value.encode()).decode()


def decrypt_secret(value: str) -> str:
    return get_fernet().decrypt(value.encode()).decode()
