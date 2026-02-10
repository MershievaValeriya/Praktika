import os
from dotenv import load_dotenv

# Загрузка переменных окружения из .env файла
load_dotenv()

class Config:
    """Класс конфигурации приложения"""
    
    # Секретный ключ для сессий
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'резервный-секретный-ключ-для-разработки'
    
    # Конфигурация загрузки файлов
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'uploads'
    
    # Максимальный размер файла (по умолчанию 100 МБ)
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_FILE_SIZE', 100 * 1024 * 1024))
    
    # Дополнительные настройки безопасности
    PERMANENT_SESSION_LIFETIME = 3600  # 1 час
    
    # Режим отладки (не рекомендуется включать в продакшене)
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    
    # Разрешенные расширения файлов (если нужно ограничить)
    ALLOWED_EXTENSIONS = os.environ.get('ALLOWED_EXTENSIONS', '').split(',') if os.environ.get('ALLOWED_EXTENSIONS') else None
    
    @staticmethod
    def init_app(app):
        """Метод для инициализации приложения с этой конфигурацией"""
        pass


class DevelopmentConfig(Config):
    """Конфигурация для разработки"""
    DEBUG = True


class ProductionConfig(Config):
    """Конфигурация для продакшена"""
    DEBUG = False


class TestingConfig(Config):
    """Конфигурация для тестирования"""
    TESTING = True
    UPLOAD_FOLDER = 'test_uploads'


# Словарь доступных конфигураций
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}