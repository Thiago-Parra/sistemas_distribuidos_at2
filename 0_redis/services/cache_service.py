import pickle

import redis
from models import InvoiceModel

_CACHE_JOIN_KEY = "LARGE-JOIN-KEY"
_WRITE_BACK_QUEUE_KEY = "WRITE-BACK-QUEUE"
_LOCK_KEY_PREFIX = "lock:"


class CacheService:
    """
    A service to handle caching using Redis.
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis_client = redis_client
        self.redis_client.ping()

    def set_invoice(self, invoice: InvoiceModel, ttl_secs=30):
        """set invoice on cache"""
        self.redis_client.set(
            str(invoice.invoice_id), pickle.dumps(invoice), ex=ttl_secs
        )

    def get_invoice(self, invoide_id: int) -> InvoiceModel | None:
        """get invoice from cache, returns none on cache miss"""
        cached_value = self.redis_client.get(str(invoide_id))
        if cached_value is not None:
            return pickle.loads(cached_value)
        return None

    def set_join(self, val: str, ttl_secs=30):
        """set join on cache"""
        self.redis_client.set(_CACHE_JOIN_KEY, val, ex=ttl_secs)

    def get_join(self) -> str | None:
        """get join from cache, returns none on cache miss"""
        cached_value = self.redis_client.get(_CACHE_JOIN_KEY)
        return cached_value

    def set(self, key: str, val: str, ttl_secs: int):
        self.redis_client.set(key, val, ex=ttl_secs)

    def get(self, key: str) -> str | None:
        """get join from cache, returns none on cache miss"""
        return self.redis_client.get(key)

    def delete(self, key: str):
        self.redis_client.delete(key)

    def push_to_write_back_queue(self, invoice_id: int):
        """pushes an invoice id to the write-back queue"""
        self.redis_client.lpush(_WRITE_BACK_QUEUE_KEY, invoice_id)

    def pop_from_write_back_queue(self) -> int | None:
        """pops an invoice id from the write-back queue"""
        value = self.redis_client.rpop(_WRITE_BACK_QUEUE_KEY)
        if value:
            return int(value)
        return None

    def acquire_lock(self, invoice_id: int, timeout=10) -> bool:
        """acquires a lock for a given invoice id"""
        return self.redis_client.set(
            _LOCK_KEY_PREFIX + str(invoice_id), "locked", nx=True, ex=timeout
        )

    def release_lock(self, invoice_id: int):
        """releases a lock for a given invoice id"""
        self.redis_client.delete(_LOCK_KEY_PREFIX + str(invoice_id))
