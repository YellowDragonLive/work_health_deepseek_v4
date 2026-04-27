"""Work Health entry point — process manager with single-instance enforcement.

Usage:
    python main.py              # Launches the app (kills old instances, starts in background)
    python main.py --nowindow   # Internal: runs the actual app without console
    python main.py --test       # Test mode: full cycle in ~15s (6s work → prompt → 5s break)
"""

import os
import sys
import logging
import argparse
import traceback
import tempfile

_ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)


def _setup_logging():
    log_path = os.path.join(_ROOT_DIR, "app.log")
    handlers = [logging.FileHandler(log_path, encoding="utf-8")]
    if "pythonw" not in sys.executable.lower():
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def _install_excepthook():
    """Install global exception handlers to capture silent crashes in pythonw.exe."""
    crash_log = os.path.join(_ROOT_DIR, "app.log")
    logger = logging.getLogger("crash")

    def _excepthook(exc_type, exc_value, exc_tb):
        msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logger.critical("Unhandled exception:\n%s", msg)
        try:
            with open(crash_log, "a", encoding="utf-8") as f:
                f.write(f"\n=== CRASH ===\n{msg}\n")
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _excepthook
    threading_excepthook = getattr(sys, "unraisablehook", None)


def _run_foreground(test_mode: bool = False):
    """Run the application with full GUI (tray + monitor + reminders)."""
    _setup_logging()
    _install_excepthook()
    logger = logging.getLogger("main")
    logger.info("Starting Work Health... root=%s test_mode=%s", _ROOT_DIR, test_mode)

    from src.utils import SingleInstance, kill_existing_instances
    from src.view import View

    kill_existing_instances()
    instance_lock = SingleInstance()
    if not instance_lock.acquire():
        logger.error("Another instance is already running. Exiting.")
        return

    try:
        view = View(_ROOT_DIR, test_mode=test_mode)
        view.run()
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.exception("Fatal error: %s", e)
        traceback.print_exc()
    finally:
        instance_lock.release()
        logger.info("Work Health exited")


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--nowindow", action="store_true")
    parser.add_argument("--test", action="store_true")
    args, _ = parser.parse_known_args()

    if args.nowindow:
        _run_foreground(test_mode=args.test)
        return

    from src.utils import kill_existing_instances, launch_nowindow
    kill_existing_instances()
    script_path = os.path.abspath(__file__)
    extra_args = []
    if args.test:
        extra_args.append("--test")
    launch_nowindow([script_path, "--nowindow"] + extra_args)
    sys.exit(0)


if __name__ == "__main__":
    main()
