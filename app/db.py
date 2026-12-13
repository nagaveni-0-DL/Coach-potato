import mysql.connector
from flask import current_app, g


def get_db():
    """Open one connection on demand and reuse it during the request."""
    if "db" not in g:
        config = current_app.config
        required_settings = ("DB_USER", "DB_PASSWORD", "DB_NAME")
        missing_settings = [name for name in required_settings if not config[name]]
        if missing_settings:
            raise RuntimeError(
                "Missing database configuration: " + ", ".join(missing_settings)
            )
        if config["DB_USER"].strip().lower() == "root":
            raise RuntimeError("Configure a dedicated MySQL application user.")

        g.db = mysql.connector.connect(
            host=config["DB_HOST"],
            port=config["DB_PORT"],
            user=config["DB_USER"],
            password=config["DB_PASSWORD"],
            database=config["DB_NAME"],
            time_zone="+00:00",
        )
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app):
    app.teardown_appcontext(close_db)
