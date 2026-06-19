from flask import Flask

from parenting_ai.api.routes import api_blueprint
from parenting_ai.config import AppConfig
from parenting_ai.extensions import build_app_state


def create_app(config: AppConfig | None = None) -> Flask:
    app = Flask(__name__)
    app_config = config or AppConfig.from_env()
    app.config["APP_CONFIG"] = app_config
    app.state = build_app_state(app_config)
    app.register_blueprint(api_blueprint)
    return app