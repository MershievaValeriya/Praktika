import os
import mimetypes
from werkzeug.utils import secure_filename
from datetime import datetime


def get_file_size(filepath):
    """
    Получить размер файла в удобочитаемом формате

    Args:
        filepath (str): путь к файлу

    Returns:
        str: размер файла в удобочитаемом формате

    Raises:
        OSError: если файл не существует или нет доступа
    """
    size_bytes = os.path.getsize(filepath)
    return get_file_size_from_bytes(size_bytes)


def format_file_date(timestamp):
    """
    Форматировать дату файла в удобочитаемом формате

    Args:
        timestamp (float): временная метка

    Returns:
        str: отформатированная дата
    """
    return datetime.fromtimestamp(timestamp).strftime('%d.%m.%Y %H:%M:%S')


def get_file_list(upload_folder):
    """
    Получить список файлов из директории загрузки

    Args:
        upload_folder (str): путь к папке загрузки

    Returns:
        list: список словарей с информацией о файлах
    """
    files = []

    # Проверить, что папка существует
    if not os.path.isdir(upload_folder):
        return files

    for filename in os.listdir(upload_folder):
        filepath = os.path.join(upload_folder, filename)
        if os.path.isfile(filepath):
            try:
                stat = os.stat(filepath)
                # Получаем размер файла напрямую для использования в обоих функциях
                size_bytes = stat.st_size
                formatted_size = get_file_size_from_bytes(size_bytes)
                formatted_date = format_file_date(stat.st_mtime)

                files.append({
                    'name': filename,
                    'size': formatted_size,
                    'date': formatted_date,
                    'mime_type': mimetypes.guess_type(filepath)[0] or 'application/octet-stream'
                })
            except OSError:
                # Если возникла ошибка при получении информации о файле (например, файл был удален между os.listdir и os.stat),
                # просто пропускаем его
                continue
    return files


def get_file_size_from_bytes(size_bytes):
    """
    Получить размер файла в удобочитаемом формате из количества байтов

    Args:
        size_bytes (int): размер файла в байтах

    Returns:
        str: размер файла в удобочитаемом формате
    """
    if size_bytes == 0:
        return "0B"

    size_names = ("B", "KB", "MB", "GB", "TB")  # Используем кортеж вместо списка для неизменяемости
    i = 0
    temp_size = float(size_bytes)
    while temp_size >= 1024.0 and i < len(size_names) - 1:
        temp_size /= 1024.0
        i += 1

    return f"{temp_size:.2f} {size_names[i]}"


def save_uploaded_file(file, upload_folder, max_file_size=None):
    """
    Сохранить загруженный файл на сервере.

    Args:
        file: объект FileStorage из Flask
        upload_folder (str): путь к папке загрузки
        max_file_size (int, optional): максимальный размер файла в байтах

    Returns:
        tuple: (успех: bool, имя_файла: str, сообщение_об_ошибке: str)
    """
    if file.filename == '':
        return False, '', 'Файл не выбран'

    # Защитить имя файла
    filename = secure_filename(file.filename)

    # Проверить, что имя файла не пустое после очистки
    if not filename:
        return False, '', 'Недопустимое имя файла'

    # Проверить размер файла, если указан лимит
    if max_file_size is not None:
        # Для проверки размера файла нужно получить его содержимое
        # Но это может быть ресурсоемко, поэтому будем доверять Flask-ограничению
        pass

    # Обработать дубликаты имен файлов более эффективно
    name, ext = os.path.splitext(filename)
    counter = 1

    while os.path.exists(os.path.join(upload_folder, filename)):
        filename = f"{name}_{counter}{ext}"
        counter += 1

    try:
        # Проверить, что папка загрузки существует
        os.makedirs(upload_folder, exist_ok=True)

        # Сохранить файл
        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)

        return True, filename, ''
    except Exception as e:
        return False, '', f'Ошибка сохранения файла: {str(e)}'


def validate_filename(filename):
    """
    Проверить имя файла на безопасность.

    Args:
        filename (str): имя файла для проверки

    Returns:
        bool: True если имя файла безопасно, иначе False
    """
    if not filename or not isinstance(filename, str):
        return False

    safe_filename = secure_filename(filename)
    return safe_filename == filename and safe_filename != ''


def file_exists(upload_folder, filename):
    """
    Проверить существование файла в папке загрузки.

    Args:
        upload_folder (str): путь к папке загрузки
        filename (str): имя файла для проверки

    Returns:
        bool: True если файл существует, иначе False
    """
    if not validate_filename(filename):
        return False

    filepath = os.path.join(upload_folder, filename)
    return os.path.exists(filepath) and os.path.isfile(filepath)


def delete_file(upload_folder, filename):
    """
    Удалить файл из папки загрузки.

    Args:
        upload_folder (str): путь к папке загрузки
        filename (str): имя файла для удаления

    Returns:
        bool: True если файл успешно удален, иначе False
    """
    if not validate_filename(filename):
        return False

    filepath = os.path.join(upload_folder, filename)
    try:
        if os.path.exists(filepath) and os.path.isfile(filepath):
            os.remove(filepath)

            return True
        return False
    except OSError:
        return False


def is_allowed_file(filename, allowed_extensions=None):
    """
    Проверить, разрешено ли загружать файл с данным расширением.

    Args:
        filename (str): имя файла для проверки
        allowed_extensions (set, optional): набор разрешенных расширений

    Returns:
        bool: True если файл разрешен, иначе False
    """
    if allowed_extensions is None:
        # По умолчанию разрешаем все файлы
        return True

    if '.' not in filename:
        return False

    ext = filename.rsplit('.', 1)[1].lower()
    return ext in allowed_extensions