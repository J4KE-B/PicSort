import os

from redis import Redis
from rq import Connection, Worker

from api.app.config import settings


def main():
    conn = Redis(host=settings.redis_host, port=settings.redis_port)
    with Connection(conn):
        worker = Worker(["picsort"])
        worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
