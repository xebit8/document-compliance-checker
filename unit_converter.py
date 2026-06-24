import re


# Перевод внутренних единиц Word
def emu_to_pt(emu):
    return emu / 12700

def emu_to_mm(emu):
    return emu / 36000

def emu_to_cm(emu):
    return emu / 360000

# Перевод сантиметров и миллиметров
def cm_to_pt(cm):
    return cm * 28.346456693

def pt_to_cm(pt):
    return pt * 0.035278

def mm_to_pt(mm):
    return mm * 2.8346456693

def pt_to_mm(pt):
    return pt * 0.35278

def cm_to_mm(cm):
    return cm * 10

def mm_to_cm(mm):
    return mm / 10

# Разбор значения с единицей измерения
def parse_value_with_unit(value_str):

    # Пустые и логические значения не являются размерами
    if value_str is None or isinstance(value_str, bool):
        return None, None

    # Число без строки считается значением без единицы
    if isinstance(value_str, (int, float)):
        return float(value_str), None

    value_str = str(value_str).strip()

    # Поддержка русских, английских и поврежденных обозначений единиц
    match = re.fullmatch(r'([-+]?\d+(?:\.\d+)?)\s*(см|СЃРј|סל|cm|мм|РјРј|mm|пт|РїС‚|pt)?', value_str)

    if not match:
        return None, None

    value = float(match.group(1))
    unit = match.group(2)

    if not unit:
        return value, None

    # Приведение единиц к внутренним обозначениям
    if unit in ('см', 'СЃРј', 'סל', 'cm'):
        unit = 'см'
    elif unit in ('мм', 'РјРј', 'mm'):
        unit = 'мм'
    elif unit in ('пт', 'РїС‚', 'pt'):
        unit = 'пт'
    else:
        return value, None

    return value, unit

# Перевод пунктов в нужную единицу
def convert_pt_to_unit(value_pt, unit):
    # Выбор формулы по требуемой единице
    if unit == 'см':
        result = pt_to_cm(value_pt)
        return round(result, 3)
    elif unit == 'мм':
        result = pt_to_mm(value_pt)
        return round(result, 2)
    elif unit == 'пт':
        return round(value_pt, 2)
    else:
        return value_pt
