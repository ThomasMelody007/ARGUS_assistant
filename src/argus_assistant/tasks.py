from concurrent.futures import ThreadPoolExecutor

class BackgroundTasks:
    def __init__(self, workers=2):
        self._pool = ThreadPoolExecutor(max_workers=workers)
    def submit(self, function, *args, **kwargs):
        return self._pool.submit(function, *args, **kwargs)
    def close(self):
        self._pool.shutdown(wait=True, cancel_futures=True)
