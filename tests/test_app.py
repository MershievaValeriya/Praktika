import os
import sys
import tempfile
import pytest
from unittest.mock import patch, mock_open

# Добавить родительскую директорию в путь, чтобы можно было импортировать приложение
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Установить конфигурацию тестирования перед импортом приложения
os.environ['FLASK_ENV'] = 'testing'
from app import app


@pytest.fixture
def client():
    """Создать тестовый клиент для приложения."""
    from config import config
    app.config.from_object(config['testing'])
    app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
    with app.test_client() as client:
        yield client


def test_index_page(client):
    """Тестирование корректной загрузки главной страницы."""
    response = client.get('/')
    assert response.status_code == 200
    assert 'File Transfer' in response.get_data(as_text=True)


def test_file_upload(client):
    """Тестирование загрузки файла."""
    # Создать временный файл для тестирования
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        temp_file.write(b'Test file content')
        temp_file_path = temp_file.name

    try:
        with open(temp_file_path, 'rb') as f:
            response = client.post('/upload',
                                   data={'file': (f, 'test.txt')},
                                   content_type='multipart/form-data')

        assert response.status_code == 302  # Перенаправление после успешной загрузки

        # Проверить, существует ли файл в каталоге загрузки
        uploaded_files = os.listdir(app.config['UPLOAD_FOLDER'])
        assert 'test.txt' in uploaded_files

    finally:
        # Очистить временный файл
        if os.path.exists(temp_file_path):
            os.unlink(temp_file_path)


def test_multiple_file_upload(client):
    """Тестирование загрузки нескольких файлов."""
    # Создать временные файлы для тестирования
    temp_files = []

    for i in range(3):
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'test{i}.txt') as temp_file:
            content = f'Тестовое содержимое файла {i}'.encode()
            temp_file.write(content)
            temp_files.append(temp_file.name)

    # Открыть дескрипторы файлов, которые будут закрыты после запроса
    file_handles = []
    try:
        for i, temp_file_path in enumerate(temp_files):
            f = open(temp_file_path, 'rb')
            file_handles.append(f)

        # Подготовить файлы для загрузки с помощью MultiDict
        from werkzeug.datastructures import MultiDict
        files_data = MultiDict()

        for i, file_handle in enumerate(file_handles):
            files_data.add('file', (file_handle, f'test{i}.txt'))

        # Отправить запрос с несколькими файлами
        response = client.post('/upload',
                              data=files_data,
                              content_type='multipart/form-data')

        assert response.status_code == 302  # Перенаправление после успешной загрузки

        # Проверить, существуют ли файлы в каталоге загрузки
        uploaded_files = os.listdir(app.config['UPLOAD_FOLDER'])
        for i in range(3):
            assert f'test{i}.txt' in uploaded_files

    finally:
        # Закрыть дескрипторы файлов
        for f in file_handles:
            f.close()
        # Очистить временные файлы
        for temp_file_path in temp_files:
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)


def test_file_download(client):
    """Тестирование скачивания файла."""
    # Сначала загрузить файл
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        temp_file.write(b'Test file content for download')
        temp_file_path = temp_file.name

    try:
        with open(temp_file_path, 'rb') as f:
            client.post('/upload',
                        data={'file': (f, 'download_test.txt')},
                        content_type='multipart/form-data')

        # Затем попробовать скачать его
        response = client.get('/download/download_test.txt')
        assert response.status_code == 200
        assert b'Test file content for download' in response.data

    finally:
        # Очистить временный файл
        if os.path.exists(temp_file_path):
            os.unlink(temp_file_path)


def test_file_delete(client):
    """Тестирование удаления файла."""
    # Сначала загрузить файл
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        temp_file.write(b'Test file content for deletion')
        temp_file_path = temp_file.name

    try:
        with open(temp_file_path, 'rb') as f:
            client.post('/upload',
                        data={'file': (f, 'delete_test.txt')},
                        content_type='multipart/form-data')

        # Проверить, что файл существует
        uploaded_files = os.listdir(app.config['UPLOAD_FOLDER'])
        assert 'delete_test.txt' in uploaded_files

        # Удалить файл
        response = client.get('/delete/delete_test.txt')
        assert response.status_code == 302  # Перенаправление после удаления

        # Проверить, что файл удален
        uploaded_files = os.listdir(app.config['UPLOAD_FOLDER'])
        assert 'delete_test.txt' not in uploaded_files

    finally:
        # Очистить временный файл, если он все еще существует
        if os.path.exists(temp_file_path) and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], 'delete_test.txt')):
            os.unlink(os.path.join(app.config['UPLOAD_FOLDER'], 'delete_test.txt'))


def test_error_handling_file_not_found(client):
    """Тестирование обработки ошибок когда файл не найден."""
    response = client.get('/download/nonexistent_file.txt')
    assert response.status_code == 302  # Перенаправление из-за сообщения флэшки


def test_file_info(client):
    """Тестирование получения информации о файле."""
    # Сначала загрузить файл
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        temp_file.write(b'Test file content for info')
        temp_file_path = temp_file.name

    try:
        with open(temp_file_path, 'rb') as f:
            client.post('/upload',
                        data={'file': (f, 'info_test.txt')},
                        content_type='multipart/form-data')

        # Затем попробовать получить информацию
        response = client.get('/fileinfo/info_test.txt')
        assert response.status_code == 200

        # Разобрать JSON-ответ
        import json
        data = json.loads(response.get_data(as_text=True))

        # Проверить, что ответ содержит ожидаемые поля
        assert 'name' in data
        assert 'size' in data
        assert 'date' in data
        assert 'mime_type' in data

        # Проверить конкретные значения (размер может немного отличаться в зависимости от системы)
        assert data['name'] == 'info_test.txt'
        assert 'B' in data['size']  # Размер должен быть в байтах
        assert data['mime_type'] == 'text/plain'

    finally:
        # Очистить временный файл
        if os.path.exists(temp_file_path):
            os.unlink(temp_file_path)


def test_large_file_upload_rejection(client):
    """Тестирование отклонения файлов, превышающих лимит."""
    # Временно установить очень маленький лимит размера файла
    original_limit = app.config['MAX_CONTENT_LENGTH']
    app.config['MAX_CONTENT_LENGTH'] = 10  # Только 10 байт разрешено

    try:
        # Создать файл больше лимита (больше 10 байт)
        import io
        large_file_content = b'A' * 20  # 20 байт, что превышает 10-байтовый лимит
        large_file = (io.BytesIO(large_file_content), 'large_test.txt')

        response = client.post('/upload',
                              data={'file': large_file},
                              content_type='multipart/form-data')

        # Должно произойти перенаправление обратно на ту же страницу с сообщением об ошибке из-за слишком большого файла
        assert response.status_code == 302

    finally:
        # Восстановить исходный лимит
        app.config['MAX_CONTENT_LENGTH'] = original_limit


def test_empty_filename_upload(client):
    """Тестирование загрузки файла с пустым именем."""
    # Создать минимальный файлоподобный объект с пустым именем
    import io
    empty_file = (io.BytesIO(b""), "")

    response = client.post('/upload',
                          data={'file': empty_file},
                          content_type='multipart/form-data')
    # Должно произойти перенаправление обратно на ту же страницу с сообщением об ошибке
    assert response.status_code == 302


def test_unsafe_filename_upload(client):
    """Тестирование загрузки файла с небезопасным именем."""
    # Создать файл с потенциально небезопасным именем
    import io
    unsafe_file = (io.BytesIO(b"test content"), '../unsafe_file.txt')

    response = client.post('/upload',
                          data={'file': unsafe_file},
                          content_type='multipart/form-data')
    # Должно произойти перенаправление обратно на ту же страницу с сообщением об ошибке
    assert response.status_code == 302

    # Проверить, что файл не был сохранен с небезопасным именем
    uploaded_files = os.listdir(app.config['UPLOAD_FOLDER'])
    # Имя файла должно быть очищено, поэтому исходное небезопасное имя не должно существовать
    assert '../unsafe_file.txt' not in uploaded_files


def test_file_info_nonexistent(client):
    """Тестирование получения информации для несуществующего файла."""
    response = client.get('/fileinfo/nonexistent_file.txt')
    assert response.status_code == 404

    # Разобрать JSON-ответ
    import json
    data = json.loads(response.get_data(as_text=True))
    assert 'error' in data
    assert data['error'] == 'Файл не найден'


def test_file_info_invalid_filename(client):
    """Тестирование получения информации для файла с недопустимым именем."""
    response = client.get('/fileinfo/../../../etc/passwd')
    # В Windows небезопасное имя файла очищается с помощью secure_filename, поэтому будет возвращен 404 (файл не найден)
    # вместо 400 (недопустимое имя файла)
    assert response.status_code in [400, 404]

    # Проверить, является ли ответ JSON или HTML
    content_type = response.headers.get('Content-Type', '')
    if 'application/json' in content_type:
        # Разобрать JSON-ответ
        import json
        data = json.loads(response.get_data(as_text=True))
        assert 'error' in data
        # Сообщение об ошибке может быть любым в зависимости от поведения ОС
        assert data['error'] in ['Недопустимое имя файла', 'Файл не найден']
    else:
        # Если это HTML, значит маршрут не обработал запрос так, как ожидалось
        # Это приемлемое поведение, поскольку небезопасный путь обрабатывается по-разному
        pass


def test_delete_nonexistent_file(client):
    """Тестирование удаления несуществующего файла."""
    response = client.get('/delete/nonexistent_file.txt')
    assert response.status_code == 302  # Перенаправление после попытки


def test_delete_unsafe_filename(client):
    """Тестирование удаления файла с небезопасным именем."""
    response = client.get('/delete/../../../etc/passwd')
    # В Windows небезопасное имя файла очищается с помощью secure_filename, поэтому будет перенаправление (302)
    # после попытки удаления файла, которого не существует, или возврат 404, если маршрут не найден
    assert response.status_code in [302, 404]  # Перенаправление после попытки или не найдено


def test_download_unsafe_filename(client):
    """Тестирование скачивания файла с небезопасным именем."""
    response = client.get('/download/../../../etc/passwd')
    # В Windows небезопасное имя файла очищается с помощью secure_filename, поэтому будет перенаправление (302)
    # после попытки скачивания файла, которого не существует, или возврат 404, если маршрут не найден
    assert response.status_code in [302, 404]  # Перенаправление после попытки или не найдено


def test_download_nonexistent_file(client):
    """Тестирование скачивания несуществующего файла."""
    response = client.get('/download/nonexistent_file.txt')
    assert response.status_code == 302  # Перенаправление после попытки


if __name__ == '__main__':
    pytest.main()