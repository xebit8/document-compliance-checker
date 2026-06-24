import argparse
import json
import logging
import os
import sys
import time

from validate_complete import validate_complete
from parser import parse_docx

CONSOLE_LOG_FORMAT = '\n%(levelname)s: %(message)s'


# Проверка существования входного файла
def get_file_path(file_path):
    if not os.path.lexists(file_path):
        raise argparse.ArgumentTypeError(f"File '{file_path}' does not exist!")
    return file_path

# Создание парсера аргументов командной строки
def create_parser():
    parser = argparse.ArgumentParser(description="docx-file validation CLI.")
    parser.add_argument(
        '-f', '--file',
        required=True,
        type=get_file_path,
        help='DOCX file to be validated.'
    )
    parser.add_argument(
        '-c', '--config',
        required=True,
        type=get_file_path,
        help='XML configuration file with validation rules.'
    )
    parser.add_argument(
        '-b', '--bnf',
        required=True,
        type=get_file_path,
        metavar='BNF_FILE',
        help='BNF file for structural validation.'
    )
    parser.add_argument(
        '-s', '--save-json',
        action='store_true',
        help='Save parsed document structure and mismatches to JSON files for debugging.'
    )
    return parser


# Разбор аргументов командной строки
def parse_args(args):
    parser = create_parser()
    parsed_args = vars(parser.parse_args(args=args))
    return parsed_args


# Запуск проверки через CLI
def run(arguments):
    time_start = time.perf_counter()
    logging.basicConfig(level=logging.INFO, format=CONSOLE_LOG_FORMAT)
    root_logger = logging.getLogger()

    root_logger.info("Документ - \"%s\"", arguments['file'])
    root_logger.info("Конфигурация - \"%s\"", arguments['config'])

    if arguments.get('save_json'):
        parsed_doc = parse_docx(filename=arguments['file'])
        json_output_file = arguments['file'].rsplit('.', 1)[0] + '.json'
        with open(json_output_file, 'w', encoding='utf-8') as f:
            json.dump(parsed_doc, f, ensure_ascii=False, indent=2, default=str)
        root_logger.info(f"Структура документа сохранена в: {json_output_file}")

    mismatches = validate_complete(
        docx_file=arguments['file'],
        config_file=arguments['config'],
        bnf_file=arguments.get('bnf')
    )

    for mismatch in mismatches:
        run_text = mismatch['run_text'][:50] if 'run_text' in mismatch and mismatch['run_text'] else ""
        page_number = mismatch['page_number'] if 'page_number' in mismatch else "?"
        root_logger.warning(
            "\n%s: Страница = %s,\nСтиль = %s,\nСвойство = \"%s\",\nОжидание = %s,\nРеальность = %s,\nТекст = \"%s\"",
            mismatch['context'], page_number, mismatch['style'], mismatch['property'], mismatch['expected'], mismatch['actual'], run_text)

    if not mismatches:
        root_logger.info("Валидация завершена: не обнаружено несоответствий.")

    if arguments.get('save_json') and mismatches:
        json_mismatches_file = arguments['file'].rsplit('.', 1)[0] + '_mismatches.json'
        with open(json_mismatches_file, 'w', encoding='utf-8') as f:
            json.dump(mismatches, f, ensure_ascii=False, indent=2, default=str)
        root_logger.info(f"Несоответствия сохранены в: {json_mismatches_file}")

    warnings = len(mismatches)
    elapsed_time = time.perf_counter() - time_start
    root_logger.info(
        "Результат: Количество несоответствий - %s. Время выполнения: %.2f с.",
        warnings,
        elapsed_time,
    )


# Точка входа для консольного запуска
def main(args=sys.argv[1:]):
    sys.exit(run(arguments=parse_args(args=args)))


if __name__ == "__main__":
    main()
