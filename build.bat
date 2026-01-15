@echo off
setlocal
chcp 65001 > nul
title Сборка Активисты ППОС ТОГУ

where python >nul 2>&1 || (
    echo Ошибка: Python не найден в PATH
    echo Установите Python 3.7+ и добавьте в переменные среды
    pause
    exit /b 1
)

echo [1/5] Установка зависимостей...
pip install --upgrade pip >nul
if errorlevel 1 (
    echo Ошибка обновления pip
    pause
    exit /b 1
)

pip install pyinstaller openpyxl PyQt5 reportlab python-docx xlrd >nul
if errorlevel 1 (
    echo Ошибка установки зависимостей
    pause
    exit /b 1
)

echo [2/5] Очистка предыдущих сборок...
if exist "build" rmdir /s /q "build" >nul 2>&1
if exist "dist" rmdir /s /q "dist" >nul 2>&1
if exist "Activists_PPOS_TOGU.spec" del "Activists_PPOS_TOGU.spec" >nul 2>&1

echo [3/5] Сборка приложения...
pyinstaller ^
--onefile ^
--windowed ^
--name "Activists_PPOS_TOGU" ^
--icon "assets\icon.ico" ^
--add-data "assets\*;assets" ^
--add-data "style.qss;." ^
--add-data "database.py;." ^
--add-data "models.py;." ^
--add-data "export_manager.py;." ^
--hidden-import openpyxl ^
--hidden-import reportlab ^
--hidden-import docx ^
--hidden-import xlrd ^
--hidden-import sqlite3 ^
--hidden-import PyQt5.QtWidgets ^
--hidden-import PyQt5.QtCore ^
--hidden-import PyQt5.QtGui ^
--runtime-tmpdir . ^
main.py

if errorlevel 1 (
    echo Ошибка сборки
    pause
    exit /b 1
)

echo [4/5] Финальная настройка...
if exist "dist\Activists_PPOS_TOGU.exe" (
    ren "dist\Activists_PPOS_TOGU.exe" "Активисты ППОС ТОГУ.exe"
    echo Сборка успешно завершена!
    echo Исполняемый файл: dist\Активисты ППОС ТОГУ.exe
) else (
    echo Ошибка: Исполняемый файл не создан
    pause
    exit /b 1
)

echo [5/5] Подготовка дистрибутива...
if not exist "dist\assets" mkdir "dist\assets"
copy /Y assets\*.* dist\assets\ >nul
curl -o dist\vcredist_x64.exe https://aka.ms/vs/17/release/vc_redist.x64.exe >nul 2>&1

echo.
echo Готово! Приложение собрано в папке dist.
echo.
echo Примечание: Для работы экспорта в PDF могут потребоваться
echo русские шрифты (Arial, Times New Roman) на системе пользователя.
pause