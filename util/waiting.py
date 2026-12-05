import time
from typing import Callable


def interactive_sleep_for(condition: Callable[[], bool]):
    """
    Sleep for a while until the given condition is met.
    """
    interval = 10
    print(f"Waiting for condition `{condition.__name__}` to be met. Checking every {interval}s:")
    i = 0
    while True:
        if (i % (interval * 5)) == 0:
            # do a line break
            print("")
        if (i % interval) == 0:
            if condition():
                print("✅", end='', flush=True)
                break
            else:
                print("❌", end='', flush=True)
        else:
            print(".", end='', flush=True)
        i = i + 1
        time.sleep(1)
