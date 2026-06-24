import PyInstaller.__main__
import os
import sys


# Сборка исполняемого файла
def build():
    # Пути для сборки приложения
    script_dir = os.path.dirname(os.path.abspath(__file__))
    gui_file = os.path.join(script_dir, 'gui.py')

    print("="*60)
    print("Сборка валидатора")
    print("="*60)

    # Параметры PyInstaller
    pyinstaller_args = [
        gui_file,
        '--onefile',
        '--windowed',
        '--name=DocxValidator',
        f'--distpath={os.path.join(script_dir, "dist")}',
        f'--workpath={os.path.join(script_dir, "build")}',
        f'--specpath={script_dir}',
        '--hidden-import=docx',
        '--hidden-import=PySimpleGUI',
    ]

    print(f"\nПараметры сборки:")
    print(f"GUI файл: {gui_file}")
    print(f"Одноэкземплярный: Да")
    print(f"Без окна консоли: Да")
    print(f"Имя: DocxValidator\n")

    # Запуск сборки
    try:
        PyInstaller.__main__.run(pyinstaller_args)
        print("\n" + "="*60)
        print("Сборка успешна!")
        print("="*60)
        print(f"\nИсполняемый файл находится в:")
        print(f"  {os.path.join(script_dir, 'dist', 'DocxValidator.exe')}")
        return
    except Exception as e:
        print("\n" + "="*60)
        print(f"Ошибка при сборке: {e}")
        print("="*60)
        return


if __name__ == '__main__':
    sys.exit(build())
