from validate_complete import validate_complete_with_properties
import json
import os
import time


# Форматируем несоотвествие для GUI
def format_mismatch(mismatch):
    context = mismatch.get('context', 'Unknown')
    page = mismatch.get('page_number', '?')
    style = mismatch.get('style', 'N/A')
    prop = mismatch.get('property', 'N/A')
    expected = mismatch.get('expected', 'N/A')
    actual = mismatch.get('actual', 'N/A')
    text = mismatch.get('run_text', '')
    text_line = f"           Текст: {text}\n" if text else ""

    return f"[Стр. {page}] {context} | Стиль: {style} | Свойство: {prop}\n" \
           f"           Ожидание: {expected} | Реальность: {actual}\n" \
           f"{text_line}"


# Форматирование времени выполнения
def format_elapsed_time(start_time):
    return f"{time.perf_counter() - start_time:.2f} с."


# Фоновый запуск проверки документа
def run_validation(docx_file, bnf_file=None, config_file=None, save_json=False):
    start_time = time.perf_counter()
    try:
        mismatches, file_properties = validate_complete_with_properties(
            docx_file=docx_file,
            config_file=config_file,
            bnf_file=bnf_file,
        )

        # Сохранение промежуточного представления
        if save_json:
            base_name = os.path.splitext(docx_file)[0]
            json_file = f"{base_name}.json"
            try:
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(file_properties, f, indent=2, ensure_ascii=False)
            except Exception as e:
                pass

        if save_json and mismatches:
            base_name = os.path.splitext(docx_file)[0]
            mismatches_json_file = f"{base_name}_mismatches.json"
            try:
                with open(mismatches_json_file, 'w', encoding='utf-8') as f:
                    json.dump(mismatches, f, indent=2, ensure_ascii=False)
            except Exception as e:
                pass

        # Формирование успешного результата
        if not mismatches:
            elapsed_time = format_elapsed_time(start_time)
            return {
                'success': True,
                'message': (
                    'Валидация завершена: не обнаружено несоответствий.\n'
                    f'Время выполнения: {elapsed_time}.'
                ),
                'mismatch_count': 0,
                'mismatches_text': '',
                'error': None,
                'elapsed_time': elapsed_time,
            }

        # Формирование сообщения о несоответствиях
        mismatches_text = '\n'.join(format_mismatch(m) for m in mismatches)

        if save_json:
            base_name = os.path.splitext(docx_file)[0]
            docx_dir = os.path.dirname(docx_file)
            json_file_rel = os.path.basename(f"{base_name}.json")
            mismatches_json_file_rel = os.path.basename(f"{base_name}_mismatches.json")

            saved_msg = f"\n\nJSON файлы сохранены в папке документа:\n - {json_file_rel}\n - {mismatches_json_file_rel}"
            mismatches_text += saved_msg

        elapsed_time = format_elapsed_time(start_time)
        return {
            'success': False,
            'message': (
                f'Найдено {len(mismatches)} несоответствий.\n'
                f'Время выполнения: {elapsed_time}.'
            ),
            'mismatch_count': len(mismatches),
            'mismatches_text': mismatches_text,
            'error': None,
            'elapsed_time': elapsed_time,
        }

    # Обработка отсутствующего файла
    except FileNotFoundError as e:
        elapsed_time = format_elapsed_time(start_time)
        return {
            'success': False,
            'message': (
                f'Файл не найден: {str(e)}\n'
                f'Время выполнения: {elapsed_time}.'
            ),
            'error': str(e),
            'mismatch_count': 0,
            'mismatches_text': '',
            'elapsed_time': elapsed_time,
        }
    # Обработка остальных ошибок проверки
    except Exception as e:
        elapsed_time = format_elapsed_time(start_time)
        return {
            'success': False,
            'message': (
                f'Ошибка при валидации: {type(e).__name__}\n'
                f'Время выполнения: {elapsed_time}.'
            ),
            'error': str(e),
            'mismatch_count': 0,
            'mismatches_text': '',
            'elapsed_time': elapsed_time,
        }

