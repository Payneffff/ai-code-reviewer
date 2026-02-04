import os
from multiprocessing import Process

from redis import Redis
from rq import Queue

from src.utils.log import logger

queue_driver = os.getenv('QUEUE_DRIVER', 'async')

if queue_driver == 'rq':
    queues = {}


def handle_queue(function: callable, data: any, token: str, url: str, url_slug: str):
    if queue_driver == 'rq':
        if url_slug not in queues:
            redis_host = os.getenv('REDIS_HOST', '127.0.0.1')
            redis_port = os.getenv('REDIS_PORT', 6379)
            redis_password = os.getenv('REDIS_PASSWORD', None)
            redis_db = os.getenv('REDIS_DB', 0)

            logger.info(f'REDIS_HOST: {redis_host}，REDIS_PORT: {redis_port}，REDIS_DB: {redis_db}')

            # 创建 Redis 连接，支持密码认证
            if redis_password:
                redis_conn = Redis(
                    host=redis_host,
                    port=int(redis_port),
                    password=redis_password,
                    db=int(redis_db),
                    decode_responses=False
                )
            else:
                redis_conn = Redis(
                    host=redis_host,
                    port=int(redis_port),
                    db=int(redis_db),
                    decode_responses=False
                )

            queues[url_slug] = Queue(url_slug, connection=redis_conn)

        queues[url_slug].enqueue(function, data, token, url, url_slug)
    else:
        process = Process(target=function, args=(data, token, url, url_slug))
        process.start()
