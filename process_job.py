"""Keep a Windows worker and its converter children in one cancellable job."""
import ctypes
from ctypes import wintypes
from contextlib import contextmanager
from threading import Lock

kernel = ctypes.WinDLL('kernel32', use_last_error=True)


def api(name, result, *args):
    fn = getattr(kernel, name)
    fn.restype = result
    fn.argtypes = args
    return fn


create = api('CreateJobObjectW', wintypes.HANDLE, wintypes.LPVOID, wintypes.LPCWSTR)
assign = api('AssignProcessToJobObject', wintypes.BOOL, wintypes.HANDLE, wintypes.HANDLE)
terminate = api('TerminateJobObject', wintypes.BOOL, wintypes.HANDLE, wintypes.UINT)
close = api('CloseHandle', wintypes.BOOL, wintypes.HANDLE)


class Job:
    def __init__(self):
        self.lock = Lock()
        self.handle = None

    @contextmanager
    def attach(self, proc):
        handle = create(None, None)
        if not handle or not assign(handle, int(proc._handle)):
            error = ctypes.WinError(ctypes.get_last_error())
            if handle:
                close(handle)
            proc.kill()
            raise error
        with self.lock:
            self.handle = handle
        try:
            yield
        finally:
            with self.lock:
                self.handle = None
                close(handle)

    def cancel(self):
        with self.lock:
            if self.handle and not terminate(self.handle, 1):
                raise ctypes.WinError(ctypes.get_last_error())
