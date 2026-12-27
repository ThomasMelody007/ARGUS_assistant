import sys
import traceback
import logging
import time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from .runtime import Runtime
from .ui import MainWindow

def main():
    # Packaged read-only probe: a missing audio dependency is a build failure,
    # while a machine without default speakers is a supported unavailable state.
    if "--audio-smoke-test" in sys.argv:
        from .windows_volume import read_volume,VolumeUnavailable
        try:
            from pycaw.pycaw import AudioUtilities
            import comtypes
            if not callable(AudioUtilities.GetSpeakers):
                return 1
        except Exception:
            return 1
        try:
            read_volume()
        except VolumeUnavailable:
            pass
        return 0
    smoke = "--smoke-test" in sys.argv
    app = QApplication([arg for arg in sys.argv if arg != "--smoke-test"])
    started=time.monotonic()
    splash=None
    if not smoke:
        try:
            from .startup_ui import startup_splash,startup_status
            splash=startup_splash()
            splash.show()
            startup_status(splash,"Opening local workspace…")
        except Exception:
            if splash is not None:splash.close()
            splash=None
    try:
        runtime = Runtime.start()
    except Exception:
        traceback.print_exc()
        if splash is not None:splash.close()
        if not smoke:
            QMessageBox.critical(None, "ARGUS Assistant", "Could not start local storage. Check application.log and available disk space.")
        return 1
    try:
        if splash is not None:startup_status(splash,"Preparing desktop tools…")
        window = MainWindow(runtime)
        window.show()
        if splash is not None:splash.finish(window)
        logging.getLogger("argus").info("Desktop startup completed in %.2f seconds",time.monotonic()-started)
        if smoke:
            QTimer.singleShot(200, app.quit)
        return app.exec()
    except Exception as exc:
        if splash is not None:splash.close()
        logging.getLogger("argus").error("Desktop startup or execution failed (%s)", type(exc).__name__)
        traceback.print_exc()
        if not smoke:
            QMessageBox.critical(None, "ARGUS Assistant", "The desktop could not start. Check application.log or .argus-logs/run.log in the source folder.")
        return 1
    finally:
        runtime.close()

if __name__ == "__main__":
    sys.exit(main())
