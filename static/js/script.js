// File Transfer - JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Показать зону drag-and-drop
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('file');
    const dragDropFile = document.getElementById('dragDropFile');
    const browseBtn = document.getElementById('browseBtn');

    // Показываем зону drag-and-drop вместо обычного поля
    dropZone.style.display = 'block';
    fileInput.parentElement.style.display = 'none';

    // Устанавливаем атрибут multiple для возможности выбора нескольких файлов
    fileInput.setAttribute('multiple', '');
    dragDropFile.setAttribute('multiple', '');

    // Обработчик для кнопки просмотра
    browseBtn.addEventListener('click', function() {
        dragDropFile.click();
    });

    // Обработчик изменения файла через drag-and-drop
    dragDropFile.addEventListener('change', function() {
        if (this.files.length > 0) {
            // Копируем файлы в основное поле формы
            const dataTransfer = new DataTransfer();
            for (let i = 0; i < this.files.length; i++) {
                dataTransfer.items.add(this.files[i]);
            }
            fileInput.files = dataTransfer.files;

            // Обновляем текст рядом с полем
            updateButtonText(this.files);
        }
    });

    // Обработчики для drag-and-drop
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, highlight, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, unhighlight, false);
    });

    function highlight() {
        dropZone.classList.add('dragover');
    }

    function unhighlight() {
        dropZone.classList.remove('dragover');
    }

    // Обработка события drop
    dropZone.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;

        if (files.length > 0) {
            // Устанавливаем файл в основное поле формы
            const dataTransfer = new DataTransfer();
            for (let i = 0; i < files.length; i++) {
                dataTransfer.items.add(files[i]);
            }
            fileInput.files = dataTransfer.files;

            // Обновляем текст кнопки
            updateButtonText(files);
        }
    }

    // Функция для обновления текста кнопки выбора файлов
    function updateButtonText(files) {
        if (files.length === 1) {
            browseBtn.textContent = files[0].name;
        } else {
            browseBtn.textContent = `${files.length} файлов выбрано`;
        }
    }

    // Подтверждение удаления
    window.confirmDelete = function(filename) {
        document.getElementById('fileNameToDelete').textContent = filename;
        document.getElementById('confirmDeleteBtn').href = `/delete/${filename}`;

        // Показываем модальное окно
        const modal = new bootstrap.Modal(document.getElementById('confirmModal'));
        modal.show();
    };
});