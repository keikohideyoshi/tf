import threading
import time

class Control:
    def __init__(self):
        self.stop = threading.Event()
        self.paused = threading.Event()
    def checkpoint(self):
        while self.paused.is_set() and not self.stop.wait(.1):
            pass
        return not self.stop.is_set()
    def delay(self, seconds):
        remaining = seconds
        while self.checkpoint():
            if remaining <= 0: return True
            step = min(.1, remaining)
            if self.stop.wait(step): return False
            remaining -= step
        return False
