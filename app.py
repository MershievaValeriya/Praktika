import os
import logging
import mimetypes
from flask import Flask, request, redirect, url_for, render_template, flash, send_from_directory, jsonify

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Загрузка конфигурации
from config import config
app.config.from_object(config['default'])

# Создать директорию загрузки, если она не существует
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Импорт утилит
from utils import (
    get_file_size,
    format_file_date,
    get_file_list as get_file_list_util,
    save_uploaded_file as save_uploaded_file_util,
    validate_filename,
    file_exists,
    delete_file,
    is_allowed_file
)

@app.route('/')
def index():
    """Главная страница со списком файлов"""
    files = get_file_list_util(app.config['UPLOAD_FOLDER'])
    return render_template('index.html', files=files)

@app.route('/upload', methods=['POST'])
def upload_file():
    """Маршрут загрузки файлов"""
    uploaded_files = request.files.getlist('file')
    
    if not uploaded_files or all(f.filename == '' for f in uploaded_files):
        flash('Файлы не найдены')
        return redirect(request.url)

    success_count = 0
    error_messages = []
    
    # Получить разрешенные расширения из конфигурации
    allowed_extensions = app.config.get('ALLOWED_EXTENSIONS')
    
    for file in uploaded_files:
        if file.filename != '':  # Пропустить файлы с пустыми именами
            # Проверить, разрешено ли расширение файла
            if allowed_extensions is not None and not is_allowed_file(file.filename, set(ext.lower() for ext in allowed_extensions if ext)):
                error_messages.append(f'Файл "{file.filename}" имеет недопустимое расширение')
                continue
                
            success, filename, error_msg = save_uploaded_file_util(
                file, 
                app.config['UPLOAD_FOLDER'],
                max_file_size=app.config.get('MAX_CONTENT_LENGTH')
            )
            if success:
                success_count += 1
            else:
                error_messages.append(error_msg)
    
    if success_count > 0:
        flash(f'{success_count} файл(ов) успешно загружено!')
    
    if error_messages:
        for msg in error_messages:
            flash(msg)
    
    return redirect(url_for('index'))

@app.route('/download/<filename>')
def download_file(filename):
    """Маршрут скачивания файла"""
    try:
        # Проверить, что имя файла безопасно
        if not validate_filename(filename):
            flash('Недопустимое имя файла')
            logger.warning(f"Попытка доступа к файлу с недопустимым именем: {filename}")
            return redirect(url_for('index'))

        # Проверить, существует ли файл
        if not file_exists(app.config['UPLOAD_FOLDER'], filename):
            flash('Файл не найден')
            logger.warning(f"Файл не найден для скачивания: {filename}")
            return redirect(url_for('index'))

        return send_from_directory(
            app.config['UPLOAD_FOLDER'],
            filename,
            as_attachment=True
        )
    except Exception as e:
        flash(f'Ошибка при скачивании файла: {str(e)}')
        logger.error(f"Ошибка скачивания файла {filename}: {str(e)}")
        return redirect(url_for('index'))

@app.route('/delete/<filename>')
def delete_file_route(filename):
    """Маршрут удаления файла"""
    try:
        # Проверить, что имя файла безопасно
        if not validate_filename(filename):
            flash('Недопустимое имя файла')
            logger.warning(f"Попытка удаления файла с недопустимым именем: {filename}")
            return redirect(url_for('index'))

        if not file_exists(app.config['UPLOAD_FOLDER'], filename):
            flash('Файл не найден')
            logger.warning(f"Файл не найден для удаления: {filename}")
            return redirect(url_for('index'))

        if delete_file(app.config['UPLOAD_FOLDER'], filename):
            flash(f'Файл {filename} удален')
            logger.info(f"Файл удален: {filename}")
        else:
            flash(f'Ошибка при удалении файла {filename}')
            logger.error(f"Ошибка удаления файла {filename}")

        return redirect(url_for('index'))
    except Exception as e:
        flash(f'Ошибка при удалении файла: {str(e)}')
        logger.error(f"Ошибка удаления файла {filename}: {str(e)}")
        return redirect(url_for('index'))

@app.route('/fileinfo/<filename>')
def file_info(filename):
    """Маршрут получения информации о файле"""
    try:
        # Проверить, что имя файла безопасно
        if not validate_filename(filename):
            logger.warning(f"Попытка получения информации о файле с недопустимым именем: {filename}")
            return jsonify({'error': 'Недопустимое имя файла'}), 400

        if not file_exists(app.config['UPLOAD_FOLDER'], filename):
            logger.warning(f"Файл не найден для запроса информации: {filename}")
            return jsonify({'error': 'Файл не найден'}), 404

        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        stat = os.stat(filepath)
        info = {
            'name': filename,
            'size': get_file_size(filepath),
            'date': format_file_date(stat.st_mtime),
            'mime_type': mimetypes.guess_type(filepath)[0] or 'application/octet-stream'
        }
        logger.info(f"Запрошена информация о файле: {filename}")
        return jsonify(info)
    except Exception as e:
        logger.error(f"Ошибка получения информации о файле {filename}: {str(e)}")
        return jsonify({'error': f'Ошибка получения информации: {str(e)}'}), 500

@app.errorhandler(413)
def too_large(e):
    """Обработка ошибки слишком большого файла"""
    flash('Файл слишком большой (максимум 100MB)')
    logger.warning("Загрузка файла отклонена из-за превышения лимита размера")
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)