import os

from dotenv import load_dotenv
from flask import Flask, render_template

from . import db
from .modules.accounts import bp as accounts_bp
from .modules.activity import bp as activity_bp
from .modules.catalogue import bp as catalogue_bp
from .modules.social import bp as social_bp


def create_app():
    load_dotenv(override=True)

    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        DB_HOST=os.getenv("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.getenv("DB_PORT", "3306")),
        DB_USER=os.getenv("DB_USER"),
        DB_PASSWORD=os.getenv("DB_PASSWORD"),
        DB_NAME=os.getenv("DB_NAME"),
    )

    db.init_app(app)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(catalogue_bp)
    app.register_blueprint(social_bp)
    app.register_blueprint(activity_bp)

    @app.get("/")
    def home():
        return render_template("home.html")

    return app
