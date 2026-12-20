"""Bound waiting on external I/O even when DNS or a socket stalls."""
import os, queue, threading, time

# Bound the number of in-flight calls that can outlive a caller's deadline.
_SLOTS = threading.BoundedSemaphore(12)

def setting(name, default, low=1, high=90):
    try: v=float(os.getenv(name,str(default)))
    except (ValueError,TypeError): v=default
    return max(low,min(high,v))

def remaining(deadline):
    left=deadline-time.monotonic()
    if left<=0: raise TimeoutError('Network time budget exhausted')
    return left

def bounded(call, timeout):
    """One request, no implicit retries; worker may finish after timeout."""
    end=time.monotonic()+timeout
    if not _SLOTS.acquire(timeout=max(0,timeout)): raise TimeoutError('Network workers busy')
    result=queue.Queue(maxsize=1)
    def work():
        try: result.put((True,call()))
        except BaseException as exc: result.put((False,exc))
        finally: _SLOTS.release()
    threading.Thread(target=work,daemon=True).start()
    try: ok,value=result.get(timeout=remaining(end))
    except queue.Empty: raise TimeoutError('Network time budget exhausted') from None
    if not ok: raise value
    return value
