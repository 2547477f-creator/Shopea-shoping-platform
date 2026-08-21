import os


class Config:
    """Base configuration class."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'super_secret_shopea_key')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    MONGODB_HOST = os.environ.get(
        'DEV_MONGO_URI',
        'mongodb://localhost:27017/shopea'
    )


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    MONGODB_HOST = os.environ.get(
        'MONGO_URI',
        'mongodb://localhost:27017/shopea_prod'
    )


# Config mapping
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
