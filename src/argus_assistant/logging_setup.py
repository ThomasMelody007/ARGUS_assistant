import logging
from logging.handlers import RotatingFileHandler

def configure_logging(root):
    root.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("argus")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = RotatingFileHandler(root / "application.log", maxBytes=1000000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
    return logger
