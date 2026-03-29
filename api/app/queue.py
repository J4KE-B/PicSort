from redis import Redis
from rq import Queue

from .config import settings


def get_redis_conn() -> Redis:
    return Redis(host=settings.redis_host, port=settings.redis_port)


def get_queue(name: str = "picsort") -> Queue:
    return Queue(name=name, connection=get_redis_conn())
