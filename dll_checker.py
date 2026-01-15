import ctypes
import sys
import platform
from PyQt5.QtWidgets import QApplication, QMessageBox


def check_system_requirements():
    requirements = {
        'DLLs': {
            'comctl32.dll': 'Библиотека элементов управления',
            'msvcrt.dll': 'Стандартная библиотека C',
            'vcruntime140.dll': 'Visual C++ Runtime'
        },
        'Python': (3, 7),
        'OS': 'Windows 10+'
    }

    errors = []

    for dll, desc in requirements['DLLs'].items():
        try:
            ctypes.WinDLL(dll)
        except OSError:
            errors.append(f"Не найдена {dll} ({desc})")

    if sys.version_info < requirements['Python']:
        errors.append(f"Требуется Python 3.7 или новее")

    if platform.system() != 'Windows' or int(platform.release()) < 10:
        errors.append(f"Требуется Windows 10+")

    if errors:
        error_msg = "Системные требования не выполнены:\n\n"
        error_msg += "\n".join(f"• {error}" for error in errors)
        error_msg += "\n\nУстановите необходимые компоненты и перезапустите приложение."

        app = QApplication([])
        QMessageBox.critical(None, "Проверка системных требований", error_msg)
        return False
    return True