import os
# Disable macOS Objective-C fork safety check to prevent fork() crashing on macOS
os.environ["OBJC_DISABLE_INITIALIZE_FORK_SAFETY"] = "YES"

import redis
from rq import Queue, SimpleWorker
from app.core.config import settings

listen = ["default"]


def run_worker():
    conn = redis.from_url(settings.REDIS_URL)
    queues = [Queue(name, connection=conn) for name in listen]
    
    # SimpleWorker runs jobs in-process without macOS fork() crashes
    worker = SimpleWorker(queues, connection=conn)
    worker.work()


if __name__ == "__main__":
    run_worker()
