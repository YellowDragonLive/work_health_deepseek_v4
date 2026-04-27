"""System utilities: process management, UAC bypass, auto-start with Windows."""

import os
import sys
import subprocess
import socket
import logging
import winreg
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

SOCKET_PORT = 45678


def is_admin() -> bool:
    """Check if running with administrator privileges on Windows."""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return os.getenv("ADMIN_CHECK", "0") == "1"


def kill_existing_instances() -> int:
    """Scan and kill old python processes running main.py. Returns count killed."""
    killed = 0
    try:
        current_pid = os.getpid()
        import ctypes
        kernel32 = ctypes.windll.kernel32

        result = subprocess.run(
            ["wmic", "process", "where", "name='python.exe' or name='pythonw.exe'",
             "get", "ProcessId,CommandLine", "/format:csv"],
            capture_output=True, text=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW
        )
        for line in result.stdout.strip().split("\n"):
            if "main.py" not in line:
                continue
            parts = line.strip().split(",")
            if len(parts) < 2:
                continue
            try:
                pid = int(parts[-1])
            except (ValueError, IndexError):
                continue
            if pid == current_pid or pid == 0:
                continue
            try:
                handle = kernel32.OpenProcess(0x0001, False, pid)
                if handle:
                    kernel32.TerminateProcess(handle, 0)
                    kernel32.CloseHandle(handle)
                killed += 1
            except Exception:
                pass
    except Exception as e:
        logger.warning("kill_existing_instances failed: %s", e)
    return killed


def kill_port_owner(port: int = SOCKET_PORT) -> bool:
    """Kill the process holding the specified port using netstat + taskkill."""
    try:
        result = subprocess.run(
            ["netstat", "-ano"], capture_output=True, text=True,
            timeout=10, creationflags=subprocess.CREATE_NO_WINDOW
        )
        for line in result.stdout.split("\n"):
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                if parts:
                    pid = parts[-1]
                    if pid.isdigit() and pid != str(os.getpid()):
                        subprocess.run(
                            ["taskkill", "/F", "/PID", pid],
                            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW
                        )
                        return True
    except Exception as e:
        logger.warning("kill_port_owner failed: %s", e)
    return False


class SingleInstance:
    """Ensure only one instance runs using a socket lock."""

    def __init__(self, port: int = SOCKET_PORT):
        self.port = port
        self._sock: Optional[socket.socket] = None

    def acquire(self) -> bool:
        try:
            kill_port_owner(self.port)
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._sock.bind(("127.0.0.1", self.port))
            self._sock.listen(1)
            return True
        except OSError as e:
            logger.warning("SingleInstance acquire failed: %s", e)
            return False

    def release(self):
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None


def launch_nowindow(args: list) -> subprocess.Popen:
    """Launch pythonw.exe (no console window) with the given args."""
    cmd = [sys.executable.replace("python.exe", "pythonw.exe")] + args
    return subprocess.Popen(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW
    )


def set_auto_start(enable: bool):
    """Enable or disable automatic startup with Windows via registry."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_name = "WorkHealth"
    try:
        if enable:
            exe_path = sys.executable
            script_path = os.path.abspath(sys.argv[0])
            args = f'"{exe_path}" "{script_path}" --nowindow'
            key = winreg.HKEY_CURRENT_USER
            with winreg.OpenKey(key, key_path, 0, winreg.KEY_SET_VALUE) as reg_key:
                winreg.SetValueEx(reg_key, app_name, 0, winreg.REG_SZ, args)
        else:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as reg_key:
                try:
                    winreg.DeleteValue(reg_key, app_name)
                except FileNotFoundError:
                    pass
    except Exception as e:
        logger.warning("set_auto_start(%s) failed: %s", enable, e)
