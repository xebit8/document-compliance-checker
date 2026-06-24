import PySimpleGUI as sg
import os
from functools import partial

from gui_worker import run_validation
from instruction import INSTRUCTION_TEXT


# Цветовая схема интерфейса
mainColor = "#212121"
secondaryColor = "#ffffff"
textColor = "#000000"
buttonPressedColor = "#7A7A7A"


# Размеры элементов интерфейса
BUTTON_SIZE = (15, 1)
RESULT_SIZE = (45, 20)
VALIDATION_COMPLETE_EVENT = '-VALIDATION-COMPLETE-'


def flash_window_taskbar(window):
    if os.name != 'nt':
        return

    try:
        import ctypes
        from ctypes import wintypes

        class FlashWindowInfo(ctypes.Structure):
            _fields_ = [
                ('cbSize', wintypes.UINT),
                ('hwnd', wintypes.HWND),
                ('dwFlags', wintypes.DWORD),
                ('uCount', wintypes.UINT),
                ('dwTimeout', wintypes.DWORD),
            ]

        user32 = ctypes.windll.user32
        user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetAncestor.restype = wintypes.HWND
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.FlashWindowEx.argtypes = [ctypes.POINTER(FlashWindowInfo)]
        user32.FlashWindowEx.restype = wintypes.BOOL

        root_handle = wintypes.HWND(window.TKroot.winfo_id())
        window_handle = user32.GetAncestor(root_handle, 2) or root_handle
        if user32.GetForegroundWindow() == window_handle:
            return

        flash_info = FlashWindowInfo(
            ctypes.sizeof(FlashWindowInfo),
            window_handle,
            0x00000002 | 0x0000000C,
            0,
            0,
        )
        user32.FlashWindowEx(ctypes.byref(flash_info))
    except (AttributeError, OSError, TypeError):
        return


# Создание окна с инструкцией по использованию
def create_instruction_window():

    layout = [
        [sg.Text('Инструкция по использованию DOCX Validator',
                font=('SourceSansPro', 12, 'bold'))],
        [sg.Text('')],
        [sg.Multiline(INSTRUCTION_TEXT,
                     size=(80, 30),
                     key='instruction',
                     disabled=True,
                     font=('SourceSansPro', 12),
                     expand_x=True,
                     expand_y=True)],
        [sg.Text('')],
        [sg.Button('Закрыть', size=BUTTON_SIZE, key='close_instruction')],
    ]

    window = sg.Window(
        'Инструкция',
        layout,
        size=(900, 700),
        finalize=True,
        resizable=True
    )

    return window

# Создание главного окна программы
def create_main_window():

    # Левая сторона - выбор файлов
    left_side = [
        [sg.Text('Валидация документа', font=('SourceSansPro', 14, 'bold'))],
        [sg.Text('')],

        [sg.Text('1. Word документ (.DOCX):', font=('SourceSansPro', 10, 'bold'))],
        [sg.Input(key='docx_file', size=(35, 1)),
         sg.FileBrowse('Обзор...', file_types=(('Word Files', '*.docx'),))],

        [sg.Text('')],
        [sg.Text('2. Шаблон оформления (.XML):', font=('SourceSansPro', 10, 'bold'))],
        [sg.Input(key='config_file', size=(35, 1)),
         sg.FileBrowse('Обзор...', file_types=(('XML Files', '*.xml'),))],

        [sg.Text('')],
        [sg.Text('3. БНФ-файл (.TXT):', font=('SourceSansPro', 10, 'bold'))],
        [sg.Input(key='bnf_file', size=(35, 1)),
         sg.FileBrowse('Обзор...', file_types=(('Text Files', '*.txt'),))],

        [sg.Text('')],
        [sg.Checkbox('Сохранить JSON-данные', key='save_json')],
    ]

    # Левая сторона - кнопки
    buttons_row = [
        [sg.Text('')],
        [sg.Button('Запустить проверку', size=BUTTON_SIZE, key='validate'),
         sg.Button('Очистить', size=BUTTON_SIZE, key='clear'),
         sg.Button('Инструкция', size=BUTTON_SIZE, key='instruction'),
         sg.Button('Выход', size=BUTTON_SIZE, key='exit')],
    ]

    # Правая сторона c вывод результатов
    right_side = [
        [sg.Text('Результаты валидации:', font=('SourceSansPro', 10, 'bold'))],
        [sg.Multiline(size=(50, 30), key='output',
                     disabled=True, font=('Courier', 9),
                     expand_x=True, expand_y=True)],
    ]

    # Разметка главного окна
    layout = [
        [sg.Column(left_side, vertical_alignment='top'),
         sg.Column(right_side, vertical_alignment='top', expand_x=True, expand_y=True)],
        buttons_row,
    ]

    # Создание окна
    window = sg.Window(
        'DOCX Validator',
        layout,
        size=(1100, 700),
        finalize=True,
        resizable=True
    )

    return window

# Главное окно с event loop
def main_interface():
    window = create_main_window()
    instruction_win = None
    validation_in_progress = False

    while True:
        event, values = window.read(timeout=100)

        # Кнопки выхода из программы
        if event == sg.WINDOW_CLOSED or event == 'exit':
            if instruction_win:
                try:
                    instruction_win.close()
                except:
                    pass
            break

        # Кнопка для очистки содержимого полей
        if event == 'clear':
            window['docx_file'].update('')
            window['bnf_file'].update('')
            window['config_file'].update('')
            window['save_json'].update(False)
            window['output'].update('')

        # Кнопка для перехода на окно с инструкцией
        if event == 'instruction':
            if instruction_win is None:
                instruction_win = create_instruction_window()

        # Обработка окна инструкции
        if instruction_win is not None:
            try:
                instr_event, instr_values = instruction_win.read(timeout=0)
                if instr_event == sg.WINDOW_CLOSED or instr_event == 'close_instruction':
                    instruction_win.close()
                    instruction_win = None
            except:
                instruction_win = None

        if event == VALIDATION_COMPLETE_EVENT:
            validation_in_progress = False
            window['validate'].update(disabled=False)
            window['clear'].update(disabled=False)
            result = values[VALIDATION_COMPLETE_EVENT]

            if result['error']:
                output_text = f"{result['message']}\n\nДетали ошибки:\n{result['error']}"
            elif result['success']:
                output_text = f"{result['message']}"
            else:
                output_text = f"{result['message']}\n\n{result['mismatches_text']}"

            window['output'].update(output_text)
            flash_window_taskbar(window)
            continue

        # Кнопка запуска работы программы
        if event == 'validate':
            if validation_in_progress:
                continue

            docx_file = values['docx_file'].strip()
            config_file = values['config_file'].strip()
            bnf_file = values['bnf_file'].strip() or None
            save_json = values['save_json']

            # Обработка входных файла
            if not docx_file:
                window['output'].update('Ошибка: выберите Word документ (.DOCX)!')
                continue

            if not config_file:
                window['output'].update('Ошибка: выберите шаблон требований по оформлению (.XML)!')
                continue

            if not bnf_file:
                window['output'].update('Ошибка: выберите БНФ-файл (.TXT)!')
                continue

            if not os.path.exists(docx_file):
                window['output'].update(f'Ошибка: файл не найден:\n{docx_file}')
                continue

            if not os.path.exists(config_file):
                window['output'].update(f'Ошибка: файл не найден:\n{config_file}')
                continue

            if bnf_file is not None:
                if not os.path.exists(bnf_file):
                    window['output'].update(f'Ошибка: файл не найден:\n{bnf_file}')
                    continue

            # Запуск валидации
            window['output'].update('Выполняется анализ содержимого документа...')
            window['validate'].update(disabled=True)
            window['clear'].update(disabled=True)
            validation_in_progress = True
            window.perform_long_operation(
                partial(
                    run_validation,
                    docx_file=docx_file,
                    bnf_file=bnf_file,
                    config_file=config_file,
                    save_json=save_json,
                ),
                VALIDATION_COMPLETE_EVENT,
            )

    window.close()


if __name__ == '__main__':
    main_interface()
