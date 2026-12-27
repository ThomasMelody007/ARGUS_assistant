"""Render an empty development workspace for visual regression review."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.ui import MainWindow

def main():
    app=QApplication([])
    target=Path("ui-preview")
    target.mkdir(exist_ok=True)
    with TemporaryDirectory() as temp:
        runtime=Runtime.start(Config(Path(temp)))
        window=MainWindow(runtime)
        try:
            window.resize(1280,800)
            window.show()
            for section,name in [("Dashboard","dashboard"),("AI Chat","ai-chat"),("Finance","finance"),("Voice Assistant","voice"),("Global Intelligence","global-intelligence"),("System","system"),("Settings","settings")]:
                window.open_section(section)
                app.processEvents()
                if not window.grab().save(str(target/(name+".png"))):
                    raise RuntimeError("Failed to render "+section)
            from argus_assistant.unified_map_ui import UnifiedHazardDialog
            globe=UnifiedHazardDialog(runtime,window)
            globe.globe_toggle.setChecked(True)
            globe.show()
            app.processEvents()
            if not globe.grab().save(str(target/"global-globe.png")):
                raise RuntimeError("Failed to render local globe")
            globe.close()
            window.theme.setCurrentText("light")
            window.open_section("Dashboard")
            app.processEvents()
            if not window.grab().save(str(target/"dashboard-light.png")):
                raise RuntimeError("Failed to render light theme")
            window.theme.setCurrentText("dark")
            window.resize(950,650)
            window.open_section("AI Chat")
            app.processEvents()
            if not window.grab().save(str(target/"ai-chat-compact.png")):
                raise RuntimeError("Failed to render compact chat")
        finally:
            window.close()
            runtime.close()
            # Release the rotating log handler before removing the temporary Windows workspace.
            import logging
            for handler in list(logging.getLogger("argus").handlers):
                logging.getLogger("argus").removeHandler(handler)
                handler.close()

if __name__=="__main__":
    main()
