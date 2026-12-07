import os

from dotenv import load_dotenv
from flask import Flask, render_template
from mysql.connector import Error as MySQLError

from . import db
from .csrf import csrf_token
from .modules.accounts import bp as accounts_bp
from .modules.activity import bp as activity_bp
from .modules.catalogue import bp as catalogue_bp
from .modules.social import bp as social_bp


def create_app():
    load_dotenv()

    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "true").strip().lower()
        != "false",
        PERMANENT_SESSION_LIFETIME=8 * 60 * 60,
        DB_HOST=os.getenv("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.getenv("DB_PORT", "3306")),
        DB_USER=os.getenv("DB_USER"),
        DB_PASSWORD=os.getenv("DB_PASSWORD"),
        DB_NAME=os.getenv("DB_NAME"),
    )
    if (
        not app.config["SECRET_KEY"]
        or not app.config["SECRET_KEY"].strip()
        or app.config["SECRET_KEY"].strip() == "replace-with-a-generated-secret"
    ):
        raise RuntimeError("Set SECRET_KEY to a generated secret before starting Flask.")

    db.init_app(app)
    app.add_template_global(csrf_token)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(catalogue_bp)
    app.register_blueprint(social_bp)
    app.register_blueprint(activity_bp)

    @app.errorhandler(MySQLError)
    def database_unavailable(_error):
        app.logger.error("A database operation failed.")
        return "Database temporarily unavailable. Please try again.", 503

    @app.get("/")
    def home():
        return render_template("home.html")

    return app
