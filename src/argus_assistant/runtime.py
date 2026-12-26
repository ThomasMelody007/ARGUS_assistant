from dataclasses import dataclass
from .config import Config
from .logging_setup import configure_logging
from .storage import database
from .tasks import BackgroundTasks

@dataclass
class Runtime:
    config: Config
    tasks: BackgroundTasks

    @classmethod
    def start(cls, config=None):
        config = config or Config.default()
        logger = configure_logging(config.root)
        try:
            with database(config.database):
                pass
        except Exception:
            logger.error("Database initialisation failed")
            raise
        logger.info("Application started")
        return cls(config, BackgroundTasks())

    def close(self):
        self.tasks.close()
        configure_logging(self.config.root).info("Application stopped")
