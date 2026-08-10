import logging
import redis
from rq import Queue
from app.core.config import settings

logger = logging.getLogger("omnidoc.queue")

redis_conn = None
task_queue = None


def get_redis_connection():
    global redis_conn
    if redis_conn is None:
        redis_conn = redis.from_url(settings.REDIS_URL)
    return redis_conn


def get_task_queue():
    global task_queue
    if task_queue is None:
        task_queue = Queue("default", connection=get_redis_connection())
    return task_queue


def check_redis_connection() -> bool:
    try:
        r = get_redis_connection()
        return r.ping()
    except Exception as e:
        logger.warning(f"Redis ping failed: {e}")
        return False
