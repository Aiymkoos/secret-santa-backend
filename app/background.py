"""Run exactly one Telegram bot and one notification worker in a service."""
import logging
import signal
import subprocess
import sys
import time

log = logging.getLogger("background")
stopping = False


def request_stop(signum, frame):
    global stopping
    stopping = True


def main():
    global stopping
    stopping = False
    logging.basicConfig(level=logging.INFO)
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    children = []
    try:
        for module in ("app.bot", "app.worker"):
            children.append(subprocess.Popen([sys.executable, "-m", module]))
        while not stopping:
            for child in children:
                if child.poll() is not None:
                    log.error("Background process exited; restarting the service")
                    return 1
            time.sleep(1)
        return 0
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    sys.exit(main())
