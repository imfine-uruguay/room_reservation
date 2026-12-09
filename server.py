import uvicorn

from core.config.config_manager import ConfigManager
from web_app import app


def main() -> None:
    uvicorn.run(
        app,
        host=ConfigManager.get_server_host(),
        port=ConfigManager.get_server_port(),
    )


if __name__ == "__main__":
    main()
