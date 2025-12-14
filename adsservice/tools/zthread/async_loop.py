import threading
import asyncio
from asyncio import *
from threading import *

class Async_loop:
    _instance_lock = threading.Lock()
    _loop = None

    def __new__(cls, *args, **kwargs):
        if not hasattr(Async_loop, "_instance"):
            with Async_loop._instance_lock:
                if not hasattr(Async_loop, "_instance"):
                    Async_loop._instance = object.__new__(cls)
                    Async_loop._instance._loop = asyncio.new_event_loop()
                    Async_loop._instance.start()
        return Async_loop._instance

    def start(self):
        thread = Thread(target=self.run_loop, args=(self._loop,))
        thread.daemon = True
        thread.start()

    def run_loop(self, loop):
        set_event_loop(loop)
        self._loop.run_forever()

    def create_task(self, coro):
        return run_coroutine_threadsafe(coro, self._loop)

    @property
    def loop(self):
        return self._loop