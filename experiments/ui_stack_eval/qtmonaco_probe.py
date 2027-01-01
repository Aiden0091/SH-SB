"""QTMonaco experiment using a portable pylsp process owner.

This probe does not copy or modify QTMonaco source. It replaces only the package's
module-level host lookup in this experiment process to avoid its POSIX supervisor.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time

os.environ.setdefault("QT_API", "pyside6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu --no-sandbox")
os.environ["PYLSP_REGISTER_SIGNAL_HANDLERS"] = "0"
os.environ["PYLSP_STOP_ON_EXIT"] = "0"

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication


class PortablePylspProcess:
    """Small experiment-only LSP process owner without POSIX process APIs."""

    def __init__(self) -> None:
        self.process: subprocess.Popen | None = None
        self.port: int | None = None

    @staticmethod
    def _free_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            return int(sock.getsockname()[1])

    def host(self) -> str:
        if self.process is None:
            self.port = self._free_port()
            kwargs = {}
            if os.name == "nt":
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self.process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "pylsp",
                    "--ws",
                    "--port",
                    str(self.port),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                **kwargs,
            )
            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise RuntimeError(
                        f"pylsp exited during startup with code {self.process.returncode}"
                    )
                try:
                    with socket.create_connection(("127.0.0.1", self.port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                self.stop()
                raise TimeoutError("pylsp did not start listening within 15 seconds")
        return f"127.0.0.1:{self.port}"

    def stop(self) -> None:
        process, self.process = self.process, None
        self.port = None
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def run_probe() -> dict:
    import qtmonaco.monaco as monaco_module

    provider = PortablePylspProcess()
    # This is an experiment-only integration hook, not an approved product patch.
    monaco_module.get_pylsp_host = provider.host

    app = QApplication.instance() or QApplication([])
    editor = monaco_module.Monaco()
    editor.resize(1000, 700)
    editor.set_language("python")

    loop = QEventLoop()
    timeout = QTimer()
    timeout.setSingleShot(True)
    timeout.timeout.connect(loop.quit)
    editor.initialized.connect(loop.quit)
    editor.show()
    timeout.start(20000)
    loop.exec()

    try:
        if not editor.bridge_initialized:
            raise TimeoutError("Monaco JavaScript bridge did not initialize")
        sample = "def hello(name: str) -> str:\n    return f'Hello, {name}'\n"
        editor.set_text(sample, language="python")
        app.processEvents()
        if editor.get_text() != sample:
            raise AssertionError("Monaco text round-trip did not preserve the source")
        from importlib.metadata import version

        return {
            "status": "PASS",
            "qtmonaco_version": version("qtmonaco"),
            "qt_binding": "PySide6",
            "webengine_bridge_initialized": True,
            "python_text_round_trip": True,
            "lsp_provider": "SH-SB experiment-only portable subprocess",
            "upstream_posix_supervisor": "not used",
        }
    finally:
        editor.close()
        app.processEvents()
        provider.stop()


if __name__ == "__main__":
    print(json.dumps(run_probe(), indent=2))
