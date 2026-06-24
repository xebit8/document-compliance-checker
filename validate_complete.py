import os
import re
from functools import lru_cache

import parser as parser_module
from load_config import parse_config
from unit_converter import cm_to_mm, cm_to_pt, convert_pt_to_unit, parse_value_with_unit


# Общие параметры проверки
INTRO_TITLE = None
PARAGRAPH_PROPERTY_NAMES = {
    "alignment",
    "line_spacing",
    "first_line_indent",
    "left_indent",
    "right_indent",
    "page_break_before",
    "space_before",
    "space_after",
    "keep_together",
    "keep_with_next",
    "widow_control",
    "width",
    "height",
}
FIGURE_PROPERTY_NAMES = {
    "width",
    "height",
}
RUN_PROPERTY_NAMES = {
    "size",
    "font_name",
    "color",
    "bold",
    "strike",
    "double_strike",
    "underline",
    "italic",
    "subscript",
    "superscript",
    "highlight_color",
    "all_caps",
    "hidden",
    "emboss",
    "complex_script",
    "math",
    "imprint",
    "outline",
}


# Преобразование списка свойств в словарь
def list_of_dicts_to_dict(items):
    result = {}
    for item in items or []:
        for key, value in item.items():
            result[key] = value
    return result


# Нормализация текста для сравнения
def normalize_text(value):
    return " ".join((value or "").split())


def normalize_text_upper(value):
    return normalize_text(value).upper()


# Определение уровня заголовка по свойствам
def detect_heading_level_from_paragraph_properties(paragraph_properties):
    style_name = (paragraph_properties.get("style") or "").lower()
    parent_style_name = (paragraph_properties.get("parent_style") or "").lower()
    if "heading 3" in style_name or "heading 3" in parent_style_name:
        return 3
    if "heading 2" in style_name or "heading 2" in parent_style_name:
        return 2
    if "heading 1" in style_name or "heading 1" in parent_style_name:
        return 1
    return 0


def is_intro_heading(paragraph_token, paragraph_properties):
    token_type = paragraph_token.get("type")
    token_text = normalize_text_upper(paragraph_token.get("text"))
    heading_level = detect_heading_level_from_paragraph_properties(paragraph_properties)
    if heading_level != 1:
        return False
    return token_type == "H1_INTRO" or (INTRO_TITLE is not None and token_text == INTRO_TITLE)


# Проверка свойств рисунка
def validate_figure(run_properties, figure_properties_config, context, page_number):
    mismatches = []
    if not figure_properties_config:
        return mismatches
    width = run_properties.get("width")
    height = run_properties.get("height")
    aftertext = run_properties.get("aftertext", "")
    width_min = figure_properties_config.get("width_min")
    width_max = figure_properties_config.get("width_max")
    height_min = figure_properties_config.get("height_min")
    height_max = figure_properties_config.get("height_max")
    require_caption = figure_properties_config.get("require_caption")
    if width is not None and width_min is not None and float(width) < float(width_min):
        mismatches.append({"context": context, "style": "Figure", "property": "width", "expected": f">= {width_min} см", "actual": f"{width} см", "page_number": page_number})
    if width is not None and width_max is not None and float(width) > float(width_max):
        mismatches.append({"context": context, "style": "Figure", "property": "width", "expected": f"<= {width_max} см", "actual": f"{width} см", "page_number": page_number})
    if height is not None and height_min is not None and float(height) < float(height_min):
        mismatches.append({"context": context, "style": "Figure", "property": "height", "expected": f">= {height_min} см", "actual": f"{height} см", "page_number": page_number})
    if height is not None and height_max is not None and float(height) > float(height_max):
        mismatches.append({"context": context, "style": "Figure", "property": "height", "expected": f"<= {height_max} см", "actual": f"{height} см", "page_number": page_number})
    if require_caption and not aftertext:
        mismatches.append({"context": context, "style": "Figure", "property": "caption", "expected": "Должна быть подпись", "actual": "Подпись отсутствует", "page_number": page_number})
    return mismatches


# Загрузка текстовых правил BNF
def load_bnf_rules_text(bnf_file):
    if not os.path.lexists(bnf_file):
        raise FileNotFoundError(f"BNF file '{bnf_file}' does not exist")
    rules = {}
    current_rule_name = None
    with open(bnf_file, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            match = re.match(r"^<([^>]+)>\s*::=\s*(.+)$", line)
            if match:
                current_rule_name = match.group(1).strip()
                rules[current_rule_name] = match.group(2).strip()
                continue
            if current_rule_name and line.startswith("|"):
                rules[current_rule_name] = f"{rules[current_rule_name]} {line}"
    return rules


# Разделение альтернатив правила
def split_alternatives(rhs_text):
    alternatives, current, in_quotes, i = [], [], False, 0
    while i < len(rhs_text):
        ch = rhs_text[i]
        if ch == '"':
            in_quotes = not in_quotes
            current.append(ch)
            i += 1
            continue
        if not in_quotes and rhs_text[i:i + 1] == "|":
            alternatives.append("".join(current).strip())
            current = []
            i += 1
            continue
        current.append(ch)
        i += 1
    tail = "".join(current).strip()
    if tail:
        alternatives.append(tail)
    return alternatives


# Разбор элементов правой части BNF
def parse_sequence_symbols(sequence_text):
    symbols = []
    i = 0
    while i < len(sequence_text):
        if sequence_text[i].isspace():
            i += 1
            continue
        if sequence_text[i] == "<":
            j = sequence_text.find(">", i + 1)
            if j == -1:
                raise ValueError(f"Malformed nonterminal in sequence: {sequence_text}")
            symbols.append(("nonterminal", sequence_text[i + 1:j].strip()))
            i = j + 1
            continue
        if sequence_text[i] == '"':
            j = i + 1
            literal_chars = []
            while j < len(sequence_text) and sequence_text[j] != '"':
                literal_chars.append(sequence_text[j])
                j += 1
            if j >= len(sequence_text):
                raise ValueError(f"Unterminated literal in sequence: {sequence_text}")
            symbols.append(("literal", "".join(literal_chars)))
            i = j + 1
            continue
        raise ValueError(f"Unsupported token in sequence: {sequence_text[i:]} (full: {sequence_text})")
    return symbols


# Построение внутренней модели правил
def parse_bnf_rules(bnf_file):
    raw_rules = load_bnf_rules_text(bnf_file)
    parsed = {}
    for rule_name, rhs in raw_rules.items():
        parsed[rule_name] = [parse_sequence_symbols(alt) for alt in split_alternatives(rhs)]
    return parsed


def extract_quoted_literals(rule_rhs):
    return re.findall(r'"([^"]*)"', rule_rhs or "")


def extract_h1_fixed_titles(raw_rules):
    fixed_titles = []
    for title in extract_quoted_literals(raw_rules.get("h1_const", "")):
        normalized = normalize_text_upper(title)
        if normalized and normalized not in {normalize_text_upper(t) for t in fixed_titles}:
            fixed_titles.append(title)
    return fixed_titles


# Сопоставление текста с BNF-правилами
class BnfMatcher:
    def __init__(self, rules):
        self.rules = rules

    # Проверка служебных предикатов BNF
    def evaluate_predicate(self, literal, context):
        if not literal.startswith("@"):
            return False
        if literal.startswith("@style:"):
            return style_predicate_matches(literal, context)
        return False

    # Проверка текста по правилу BNF
    def matches(self, rule_name, text, context):
        if rule_name not in self.rules:
            return False

        @lru_cache(maxsize=None)
        def match_nonterminal(name, pos):
            if name not in self.rules:
                return frozenset()
            end_positions = set()
            for sequence in self.rules[name]:
                positions = {pos}
                for symbol_type, symbol_value in sequence:
                    next_positions = set()
                    for current_pos in positions:
                        if symbol_type == "literal":
                            if symbol_value == "":
                                next_positions.add(current_pos)
                            elif symbol_value.startswith("@"):
                                if self.evaluate_predicate(symbol_value, context):
                                    next_positions.add(current_pos)
                            elif text.startswith(symbol_value, current_pos):
                                next_positions.add(current_pos + len(symbol_value))
                        else:
                            next_positions.update(match_nonterminal(symbol_value, current_pos))
                    positions = next_positions
                    if not positions:
                        break
                end_positions.update(positions)
            return frozenset(end_positions)

        return len(text) in match_nonterminal(rule_name, 0)


# Построение потока элементов для BNF
def build_paragraph_items(data, config_styles=None):
    items = []
    paragraph_index = 0
    for section_index, section in enumerate(data.get("sections", []), 1):
        for paragraph in section.get("paragraphs", []):
            paragraph_index += 1
            items.append(
                build_paragraph_item(
                    paragraph=paragraph,
                    section_index=section_index,
                    paragraph_index=paragraph_index,
                    config_styles=config_styles,
                )
            )
    return items


# Формирование элемента для потока BNF
def build_paragraph_item(
    paragraph,
    section_index,
    paragraph_index,
    config_styles=None,
):
    properties = list_of_dicts_to_dict(paragraph.get("properties", []))
    return {
        "section_index": section_index,
        "paragraph_index": paragraph_index,
        "page_number": properties.get("page_number", "?"),
        "text": normalize_text((paragraph.get("token") or {}).get("text", "")),
        "style": properties.get("style"),
        "parent_style": properties.get("parent_style"),
        "matched_style": get_matched_style_name_for_bnf(
            properties,
            config_styles,
        ),
        "style_level": detect_heading_level_from_paragraph_properties(
            properties,
        ),
    }


def get_matched_style_name_for_bnf(paragraph_properties, config_styles=None):
    if not config_styles:
        return None

    if has_figure_properties(paragraph_properties):
        matched_style_name, _ = match_figure_style_by_properties(
            paragraph_properties=paragraph_properties,
            config_styles=config_styles,
        )
        if matched_style_name:
            return matched_style_name

    matched_style_name, _ = match_style_by_properties(
        paragraph_properties=paragraph_properties,
        config_styles=config_styles,
        allowed_properties=PARAGRAPH_PROPERTY_NAMES,
    )
    return matched_style_name


# Запуск полной проверки документа
def validate_complete(docx_file, config_file=None, bnf_file=None):
    mismatches, _ = validate_complete_with_properties(
        docx_file=docx_file,
        config_file=config_file,
        bnf_file=bnf_file,
    )
    return mismatches


def validate_complete_with_properties(docx_file, config_file=None, bnf_file=None):
    if not config_file:
        raise ValueError("config_file is required for formatting validation")
    if not bnf_file:
        raise ValueError("bnf_file is required for structure validation")

    configure_bnf_titles(bnf_file)
    file_properties = parser_module.parse_docx(docx_file)

    mismatches = []
    mismatches.extend(validate_formatting(file_properties, config_file, bnf_file))
    mismatches.extend(validate_bnf_structure(file_properties, bnf_file, config_file))

    return mismatches, file_properties


def configure_bnf_titles(bnf_file):
    global INTRO_TITLE
    if not bnf_file or not os.path.exists(bnf_file):
        return

    titles = parser_module.load_h1_const_titles_from_bnf(bnf_file)
    parser_module.H1_CONST_TITLES = titles
    parser_module.H1_CONST_TITLE_INDEX = {
        " ".join((title or "").split()).upper(): index
        for index, title in enumerate(titles)
    }
    INTRO_TITLE = " ".join((titles[0] or "").split()).upper() if titles else None


# Проверка оформления по XML и BNF
def validate_formatting(file_properties, config_file, bnf_file=None):
    config_data = parse_config(config_file)
    config_styles = config_data.get("styles", {})
    section_properties_config = config_data.get("section_properties", {})
    figure_properties_config = config_data.get("figure_properties", {})
    semantic_rules, semantic_matcher = build_semantic_style_matcher(bnf_file)
    bnf_routing = build_bnf_routing(semantic_rules)

    mismatches = []
    sections = file_properties.get("sections", [])
    paragraph_count = 0
    validation_started = False
    previous_bnf_item = None
    active_scopes = []
    start_rule_name, start_matcher = build_validation_start_matcher(bnf_file)
    if not start_rule_name:
        validation_started = True

    for section_index, section in enumerate(sections):
        paragraphs = section.get("paragraphs", [])

        if start_rule_name and not validation_started:
            section_has_start = any(
                is_validation_start_paragraph(
                    paragraph=paragraph,
                    start_rule_name=start_rule_name,
                    start_matcher=start_matcher,
                )
                for paragraph in paragraphs
            )
            if not section_has_start:
                continue

        section_properties = list_of_dicts_to_dict(section.get("properties", []))
        mismatches.extend(
            compare_expected_properties(
                actual_dict=section_properties,
                expected_dict=section_properties_config,
                context=f"Секция {section_index + 1}",
                style_name="Section",
                page_number="?",
            )
        )

        for paragraph_index, paragraph in enumerate(paragraphs, 1):
            current_bnf_item = build_paragraph_item(
                paragraph=paragraph,
                section_index=section_index + 1,
                paragraph_index=paragraph_index,
                config_styles=config_styles,
            )
            preceding_bnf_item = previous_bnf_item
            previous_bnf_item = current_bnf_item
            active_scopes, started_scopes = advance_active_scopes(
                item=current_bnf_item,
                active_scopes=active_scopes,
                scope_rules=bnf_routing["scope_rules"],
                matcher=semantic_matcher,
            )

            if paragraph.get("element_type") == "table":
                continue
            paragraph_count += 1
            paragraph_token = paragraph.get("token", {})
            paragraph_properties = list_of_dicts_to_dict(paragraph.get("properties", []))

            if not validation_started:
                if is_validation_start_paragraph(
                    paragraph=paragraph,
                    start_rule_name=start_rule_name,
                    start_matcher=start_matcher,
                ):
                    validation_started = True
                else:
                    continue

            semantic_style_name = (
                get_scope_semantic_style_name(
                    active_scopes=active_scopes,
                    started_scopes=started_scopes,
                    parsed_rules=semantic_rules,
                    config_styles=config_styles,
                )
                or get_follow_semantic_style_name(
                    previous_item=preceding_bnf_item,
                    parsed_rules=semantic_rules,
                    matcher=semantic_matcher,
                    config_styles=config_styles,
                    follow_transitions=bnf_routing["follow_transitions"],
                )
                or get_semantic_style_name_from_bnf(
                    text=paragraph_token.get("text", ""),
                    parsed_rules=semantic_rules,
                    matcher=semantic_matcher,
                    config_styles=config_styles,
                    item_rule_names=bnf_routing["global_item_rules"],
                )
            )
            if semantic_style_name:
                expected_paragraph, expected_run = get_expected_properties_for_style(
                    semantic_style_name,
                    config_styles,
                )
                style_name = semantic_style_name
            else:
                expected_paragraph, expected_run, style_name = get_expected_properties_by_values(
                    paragraph_properties,
                    config_styles,
                )
            if expected_paragraph is None:
                continue

            page_number = paragraph_properties.get("page_number", "?")
            paragraph_filtered = {
                key: value
                for key, value in paragraph_properties.items()
                if key not in {"style", "parent_style", "section_number", "page_number", "aftertext"}
            }
            mismatches.extend(
                compare_expected_properties(
                    actual_dict=paragraph_filtered,
                    expected_dict=expected_paragraph,
                    context=f"Секция {section_index + 1}, Параграф {paragraph_count}",
                    style_name=style_name,
                    page_number=page_number,
                    run_text=paragraph_token.get("text", ""),
                )
            )
            if "width" in paragraph_properties or "height" in paragraph_properties:
                mismatches.extend(
                    validate_figure(
                        run_properties=paragraph_properties,
                        figure_properties_config=figure_properties_config,
                        context=f"Секция {section_index + 1}, Параграф {paragraph_count}",
                        page_number=page_number,
                    )
                )

            for run_index, run in enumerate(paragraph.get("runs", [])):
                run_properties = list_of_dicts_to_dict(run.get("properties", []))
                run_text_parts = run.get("text", [])
                run_text = " ".join(run_text_parts)
                run_page_number = run_properties.get("page_number", page_number)

                if "[FIGURE]" in run_text_parts:
                    mismatches.extend(
                        validate_figure(
                            run_properties=run_properties,
                            figure_properties_config=figure_properties_config,
                            context=(
                                f"Секция {section_index + 1}, "
                                f"Параграф {paragraph_count}, "
                                f"фрагмент {run_index + 1}"
                            ),
                            page_number=run_page_number,
                        )
                    )
                    continue

                run_filtered = {
                    key: value
                    for key, value in run_properties.items()
                    if key
                    not in {"style", "parent_style", "page_number", "width", "height", "aftertext"}
                }
                if semantic_style_name:
                    run_style_name = semantic_style_name
                    run_expected = expected_run
                else:
                    run_style_name, run_expected = get_run_expected_properties(
                        run_properties=run_properties,
                        paragraph_expected_style=style_name,
                        paragraph_expected_run=expected_run,
                        config_styles=config_styles,
                    )
                run_style_label = run_style_name or style_name

                mismatches.extend(
                    compare_expected_properties(
                        actual_dict=run_filtered,
                        expected_dict=run_expected,
                        context=(
                            f"Секция {section_index + 1}, "
                            f"Параграф {paragraph_count}, "
                            f"Фрагмент {run_index + 1}"
                        ),
                        style_name=run_style_label,
                        page_number=run_page_number,
                        run_text=run_text,
                    )
                )

    return mismatches


def build_validation_start_matcher(bnf_file):
    if not bnf_file:
        return None, None
    try:
        parsed_rules = parse_bnf_rules(bnf_file)
    except Exception:
        return None, None

    if "validation_start_item" in parsed_rules:
        return "validation_start_item", BnfMatcher(parsed_rules)
    if "validation_start" in parsed_rules:
        return "validation_start", BnfMatcher(parsed_rules)
    return None, None


def build_semantic_style_matcher(bnf_file):
    if not bnf_file:
        return {}, None
    try:
        parsed_rules = parse_bnf_rules(bnf_file)
    except Exception:
        return {}, None
    return parsed_rules, BnfMatcher(parsed_rules)


def get_semantic_style_name_from_bnf(
    text,
    parsed_rules,
    matcher,
    config_styles,
    item_rule_names=None,
):
    if not text or not parsed_rules or matcher is None:
        return None

    matched_style_names = set()
    if item_rule_names is None:
        item_rule_names = [
            rule_name
            for rule_name in parsed_rules
            if rule_name.endswith("_item") and not is_control_item_rule(rule_name)
        ]
    for item_rule_name in item_rule_names:
        base_rule_name = item_rule_name[:-5]
        if base_rule_name not in parsed_rules:
            continue
        if not matcher.matches(base_rule_name, text, {}):
            continue

        predicates = collect_style_predicates_for_rule(
            item_rule_name,
            parsed_rules,
        )
        for predicate in predicates:
            style_name = get_config_style_name_for_predicate(
                predicate,
                config_styles,
            )
            if style_name:
                matched_style_names.add(style_name)

    if len(matched_style_names) == 1:
        return next(iter(matched_style_names))
    return None


def get_follow_semantic_style_name(
    previous_item,
    parsed_rules,
    matcher,
    config_styles,
    follow_transitions=None,
):
    if previous_item is None or not parsed_rules or matcher is None:
        return None

    matched_style_names = set()
    for previous_rule, expected_rule in (
        follow_transitions or collect_follow_transitions(parsed_rules)
    ):
        if not item_matches_rule(previous_item, previous_rule, matcher):
            continue

        style_name = get_xml_style_name_for_rule(
            expected_rule,
            parsed_rules,
            config_styles,
        )
        if style_name:
            matched_style_names.add(style_name)

    if len(matched_style_names) == 1:
        return next(iter(matched_style_names))
    return None


def get_scope_semantic_style_name(
    active_scopes,
    started_scopes,
    parsed_rules,
    config_styles,
):
    if started_scopes:
        return None

    matched_style_names = {
        style_name
        for active_scope in active_scopes
        if (
            style_name := get_xml_style_name_for_rule(
                active_scope["content_rule"],
                parsed_rules,
                config_styles,
            )
        )
    }
    if len(matched_style_names) == 1:
        return next(iter(matched_style_names))
    return None


# Построение контекстной маршрутизации
def build_bnf_routing(parsed_rules):
    item_rules = {
        rule_name
        for rule_name in parsed_rules or {}
        if rule_name.endswith("_item") and not is_control_item_rule(rule_name)
    }
    scope_rules = collect_scope_rules(parsed_rules)
    scoped_item_rules = set()
    for scope_rule in scope_rules:
        scoped_item_rules.update(
            collect_referenced_item_rules(
                scope_rule["content_rule"],
                parsed_rules,
            )
        )

    follow_transitions = collect_follow_transitions(parsed_rules)
    follow_target_rules = {
        expected_rule
        for _, expected_rule in follow_transitions
        if expected_rule in item_rules
    }

    return {
        "scope_rules": scope_rules,
        "follow_transitions": follow_transitions,
        "global_item_rules": sorted(
            item_rules - scoped_item_rules - follow_target_rules
        ),
        "scoped_item_rules": scoped_item_rules,
        "follow_target_rules": follow_target_rules,
    }


def collect_follow_transitions(parsed_rules):
    transitions = []
    for rule_name, alternatives in (parsed_rules or {}).items():
        if not rule_name.endswith("_follow"):
            continue
        for sequence in alternatives:
            if len(sequence) < 2:
                continue
            if any(symbol_type != "nonterminal" for symbol_type, _ in sequence):
                continue
            transitions.append((sequence[0][1], sequence[1][1]))
    return transitions


def collect_referenced_item_rules(
    rule_name,
    parsed_rules,
    visited=None,
):
    if visited is None:
        visited = set()
    if rule_name in visited:
        return set()
    visited.add(rule_name)

    matched_rules = set()
    if rule_name.endswith("_item") and not is_control_item_rule(rule_name):
        matched_rules.add(rule_name)

    for sequence in (parsed_rules or {}).get(rule_name, []):
        for symbol_type, symbol_value in sequence:
            if symbol_type != "nonterminal":
                continue
            matched_rules.update(
                collect_referenced_item_rules(
                    symbol_value,
                    parsed_rules,
                    visited.copy(),
                )
            )
    return matched_rules


def get_config_style_name_for_predicate(predicate, config_styles):
    if not predicate or not predicate.startswith("@style:"):
        return None

    expected_name = predicate.split(":", 1)[1]
    expected_key = normalize_style_identifier(expected_name)
    for style_name in config_styles or {}:
        if normalize_style_identifier(style_name) == expected_key:
            return style_name
    return None


def get_xml_style_name_for_rule(rule_name, parsed_rules, config_styles):
    matched_style_names = {
        style_name
        for predicate in collect_style_predicates_for_rule(
            rule_name,
            parsed_rules,
        )
        if (
            style_name := get_config_style_name_for_predicate(
                predicate,
                config_styles,
            )
        )
    }
    if len(matched_style_names) == 1:
        return next(iter(matched_style_names))
    return None


def normalize_style_identifier(value):
    return re.sub(r"[^a-zа-яё0-9]+", "", str(value or "").lower())


def is_validation_start_paragraph(paragraph, start_rule_name, start_matcher):
    paragraph_token = paragraph.get("token", {})
    paragraph_properties = list_of_dicts_to_dict(paragraph.get("properties", []))

    if start_rule_name and start_matcher:
        text = paragraph_token.get("text", "")
        context = {
            "style_level": detect_heading_level_from_paragraph_properties(paragraph_properties),
            "style": paragraph_properties.get("style"),
            "parent_style": paragraph_properties.get("parent_style"),
        }
        return bool(text) and start_matcher.matches(start_rule_name, text, context)

    return False


def get_expected_properties_by_values(paragraph_properties, config_styles):
    if has_figure_properties(paragraph_properties):
        matched_style_name, matched_style_properties = match_figure_style_by_properties(
            paragraph_properties=paragraph_properties,
            config_styles=config_styles,
        )
        if matched_style_name:
            expected_paragraph = {
                key: value
                for key, value in matched_style_properties.items()
                if key in PARAGRAPH_PROPERTY_NAMES
            }
            expected_run = {
                key: value
                for key, value in matched_style_properties.items()
                if key in RUN_PROPERTY_NAMES
            }
            return expected_paragraph, expected_run, matched_style_name

    matched_style_name, matched_style_properties = match_style_by_properties(
        paragraph_properties=paragraph_properties,
        config_styles=config_styles,
        allowed_properties=PARAGRAPH_PROPERTY_NAMES,
    )
    if matched_style_name:
        expected_paragraph = {
            key: value
            for key, value in matched_style_properties.items()
            if key in PARAGRAPH_PROPERTY_NAMES
        }
        expected_run = {
            key: value
            for key, value in matched_style_properties.items()
            if key in RUN_PROPERTY_NAMES
        }
        return expected_paragraph, expected_run, matched_style_name

    normal_style = config_styles.get("Normal")
    if isinstance(normal_style, dict) and normal_style:
        expected_paragraph = {
            key: value
            for key, value in normal_style.items()
            if key in PARAGRAPH_PROPERTY_NAMES
        }
        expected_run = {
            key: value
            for key, value in normal_style.items()
            if key in RUN_PROPERTY_NAMES
        }
        return expected_paragraph, expected_run, "Normal"

    return None, None, None


def get_expected_properties_for_style(style_name, config_styles):
    style_properties = (config_styles or {}).get(style_name)
    if not isinstance(style_properties, dict) or not style_properties:
        return None, None

    expected_paragraph = {
        key: value
        for key, value in style_properties.items()
        if key in PARAGRAPH_PROPERTY_NAMES
    }
    expected_run = {
        key: value
        for key, value in style_properties.items()
        if key in RUN_PROPERTY_NAMES
    }
    return expected_paragraph, expected_run


def has_figure_properties(paragraph_properties):
    return any(property_name in paragraph_properties for property_name in FIGURE_PROPERTY_NAMES)


def style_has_figure_properties(style_properties):
    return any(property_name in (style_properties or {}) for property_name in FIGURE_PROPERTY_NAMES)


def match_figure_style_by_properties(paragraph_properties, config_styles):
    matches = []
    ignored_properties = {
        "style",
        "parent_style",
        "section_number",
        "page_number",
        "width",
        "height",
    }

    for style_name, style_properties in (config_styles or {}).items():
        if not isinstance(style_properties, dict) or not style_has_figure_properties(style_properties):
            continue

        matched_count = 0
        mismatched_count = 0
        for property_name, expected_value in style_properties.items():
            if property_name in ignored_properties or property_name not in PARAGRAPH_PROPERTY_NAMES:
                continue
            actual_value = paragraph_properties.get(property_name)
            actual_text, expected_text = normalize_values_for_compare(
                actual_value,
                expected_value,
                property_name=property_name,
            )
            if actual_text == expected_text:
                matched_count += 1
            else:
                mismatched_count += 1

        name_priority = 1 if "figure" in (style_name or "").lower() else 0
        matches.append((name_priority, matched_count, -mismatched_count, style_name, style_properties))

    if not matches:
        return None, None

    matches.sort(reverse=True)
    return matches[0][3], matches[0][4]


def match_style_by_properties(paragraph_properties, config_styles, allowed_properties=None):
    ignored_properties = {"style", "parent_style", "section_number", "page_number"}
    matches = []

    for style_name, style_properties in (config_styles or {}).items():
        if not isinstance(style_properties, dict) or not style_properties:
            continue

        is_full_match = True
        matched_count = 0
        for property_name, expected_value in style_properties.items():
            if property_name in ignored_properties:
                continue
            if allowed_properties is not None and property_name not in allowed_properties:
                continue
            if (
                style_name == "List Paragraph"
                and property_name == "left_indent"
                and list_left_indent_matches(paragraph_properties, style_properties)
            ):
                matched_count += 1
                continue
            actual_value = paragraph_properties.get(property_name)
            actual_text, expected_text = normalize_values_for_compare(
                actual_value,
                expected_value,
                property_name=property_name,
            )
            if actual_text == expected_text:
                matched_count += 1
            else:
                is_full_match = False
                break

        if is_full_match and matched_count > 0:
            matches.append((matched_count, style_name, style_properties))
    

    if not matches:
        return None, None

    matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return matches[0][1], matches[0][2]


def get_run_expected_properties(run_properties, paragraph_expected_style, paragraph_expected_run, config_styles):
    matched_style_name, matched_style_properties = match_style_by_properties(
        paragraph_properties=run_properties,
        config_styles=config_styles,
        allowed_properties=RUN_PROPERTY_NAMES,
    )
    if matched_style_name:
        expected_run = {
            key: value
            for key, value in matched_style_properties.items()
            if key in RUN_PROPERTY_NAMES
        }
        return matched_style_name, expected_run

    return paragraph_expected_style, paragraph_expected_run


def is_control_item_rule(rule_name):
    return (
        rule_name in {"validation_start_item"}
        or rule_name.endswith("_scope_start_item")
        or rule_name.endswith("_scope_content_item")
    )


# Проверка структуры документа по BNF
def validate_bnf_structure(file_properties, bnf_file="bnf.txt", config_file=None):
    try:
        raw_rules = load_bnf_rules_text(bnf_file)
        parsed_rules = parse_bnf_rules(bnf_file)
    except Exception as exc:
        return [
            {
                "context": "BNF файл",
                "style": "BNF",
                "property": "bnf_load",
                "expected": "Корректно загруженный файл BNF",
                "actual": str(exc),
                "page_number": "?",
            }
        ]

    matcher = BnfMatcher(parsed_rules)
    bnf_routing = build_bnf_routing(parsed_rules)
    config_styles = {}
    if config_file:
        try:
            config_styles = parse_config(config_file).get("styles", {})
        except Exception:
            config_styles = {}
    items = build_paragraph_items(file_properties, config_styles=config_styles)
    mismatches = []

    if not items:
        return [
            {
                "context": "Документ",
                "style": "-",
                "property": "document_non_empty",
                "expected": "Документ содержит структурные элементы",
                "actual": "Пустой поток параграфов",
                "page_number": "?",
            }
        ]

    mismatches.extend(
        validate_required_rule_literals(
            items=items,
            rule_name="h1_const",
            raw_rules=raw_rules,
            parsed_rules=parsed_rules,
            config_styles=config_styles,
        )
    )

    item_rules = bnf_routing["global_item_rules"]

    previous_item = None
    for item in items:
        text = item["text"]
        if not text:
            previous_item = item
            continue

        routed_item_rules = set(item_rules)
        for previous_rule, expected_rule in bnf_routing["follow_transitions"]:
            if expected_rule not in bnf_routing["follow_target_rules"]:
                continue
            if previous_item is not None and item_matches_rule(
                previous_item,
                previous_rule,
                matcher,
            ):
                routed_item_rules.add(expected_rule)

        routed_base_to_item_rules = {
            rule_name[:-5]: rule_name
            for rule_name in routed_item_rules
            if rule_name[:-5] in parsed_rules
        }
        context = {
            "style_level": item["style_level"],
            "style": item["style"],
            "parent_style": item["parent_style"],
            "matched_style": item.get("matched_style"),
        }

        matched_item_rules = [
            rule_name
            for rule_name in routed_item_rules
            if matcher.matches(rule_name, text, context)
        ]
        matched_base_rules = [
            base_rule
            for base_rule, item_rule in routed_base_to_item_rules.items()
            if matcher.matches(base_rule, text, context)
        ]

        if matched_base_rules and not matched_item_rules:
            expected_item_rule_name = routed_base_to_item_rules[matched_base_rules[0]]
            expected_item_rule = f"<{expected_item_rule_name}>"
            mismatches.append(
                {
                    "context": (
                        f"Секция {item['section_index']}, "
                        f"Параграф {item['paragraph_index']}"
                    ),
                    "style": (
                        get_xml_style_name_for_rule(
                            expected_item_rule_name,
                            parsed_rules,
                            config_styles,
                        )
                        or item.get("matched_style")
                        or item["style"]
                        or item["parent_style"]
                        or "BNF"
                    ),
                    "property": "style_mismatch_for_rule",
                    "expected": f"Стиль, удовлетворяющий {expected_item_rule}",
                    "actual": item["style"] or item["parent_style"] or "Normal",
                    "page_number": item["page_number"],
                    "run_text": text,
                }
            )

        expected_item_rules_by_style = get_expected_item_rules_for_style(
            parsed_rules,
            context,
            routed_item_rules,
        )
        for rule_name in expected_item_rules_by_style:
            if not matcher.matches(rule_name, text, context):
                mismatches.append(
                    {
                        "context": (
                            f"Секция {item['section_index']}, "
                            f"Параграф {item['paragraph_index']}"
                        ),
                        "style": (
                            get_xml_style_name_for_rule(
                                rule_name,
                                parsed_rules,
                                config_styles,
                            )
                            or item.get("matched_style")
                            or item["style"]
                            or item["parent_style"]
                            or "BNF"
                        ),
                        "property": "style_without_matching_text",
                        "expected": f"Текст, соответствующий правилу <{rule_name}>",
                        "actual": text,
                        "page_number": item["page_number"],
                        "run_text": text,
                    }
                )
                break
        previous_item = item

    mismatches.extend(
        validate_scope_rules(
            items,
            parsed_rules,
            matcher,
            config_styles,
        )
    )
    mismatches.extend(
        validate_follow_rules(
            items,
            parsed_rules,
            matcher,
            config_styles,
        )
    )

    return mismatches


# Проверка обязательных фиксированных заголовков
def validate_required_rule_literals(
    items,
    rule_name,
    raw_rules,
    parsed_rules,
    config_styles,
):
    required_values = extract_quoted_literals(raw_rules.get(rule_name, ""))
    if not required_values:
        return []

    actual_values = {
        normalize_text_upper(item.get("text", ""))
        for item in items
        if item.get("text")
    }
    style_name = (
        get_xml_style_name_for_dependent_item_rule(
            rule_name,
            parsed_rules,
            config_styles,
        )
        or "BNF"
    )

    mismatches = []
    for required_value in required_values:
        normalized_value = normalize_text_upper(required_value)
        if not normalized_value or normalized_value in actual_values:
            continue
        mismatches.append(
            {
                "context": "Документ",
                "style": style_name,
                "property": "required_heading_missing",
                "expected": f"Наличие заголовка «{required_value}»",
                "actual": "Заголовок отсутствует",
                "page_number": "?"
            }
        )
    return mismatches


def get_xml_style_name_for_dependent_item_rule(
    source_rule_name,
    parsed_rules,
    config_styles,
):
    matched_style_names = {
        style_name
        for rule_name in parsed_rules or {}
        if rule_name.endswith("_item")
        and rule_references_rule(
            rule_name,
            source_rule_name,
            parsed_rules,
        )
        if (
            style_name := get_xml_style_name_for_rule(
                rule_name,
                parsed_rules,
                config_styles,
            )
        )
    }
    if len(matched_style_names) == 1:
        return next(iter(matched_style_names))
    return None


def rule_references_rule(
    rule_name,
    target_rule_name,
    parsed_rules,
    visited=None,
):
    if rule_name == target_rule_name:
        return True
    if visited is None:
        visited = set()
    if rule_name in visited:
        return False
    visited.add(rule_name)

    return any(
        symbol_type == "nonterminal"
        and rule_references_rule(
            symbol_value,
            target_rule_name,
            parsed_rules,
            visited.copy(),
        )
        for sequence in (parsed_rules or {}).get(rule_name, [])
        for symbol_type, symbol_value in sequence
    )


# Проверка правил областей действия
def validate_scope_rules(items, parsed_rules, matcher, config_styles):
    mismatches = []
    scope_rules = collect_scope_rules(parsed_rules)
    if not scope_rules:
        return mismatches

    active_scopes = []

    for item in items:
        text = item.get("text", "")
        if not text:
            continue

        active_scopes, started_scopes = advance_active_scopes(
            item=item,
            active_scopes=active_scopes,
            scope_rules=scope_rules,
            matcher=matcher,
        )

        if started_scopes:
            continue

        for active_scope in active_scopes:
            if not item_matches_rule(item, active_scope["content_rule"], matcher):
                mismatches.append(
                    build_scope_content_mismatch(
                        item,
                        active_scope,
                        parsed_rules,
                        config_styles,
                    )
                )

    return mismatches


def advance_active_scopes(item, active_scopes, scope_rules, matcher):
    active_scopes = [
        active_scope
        for active_scope in active_scopes
        if not item_ends_scope(item, active_scope)
    ]

    started_scopes = []
    for scope_rule in scope_rules:
        if not item_matches_rule(item, scope_rule["start_rule"], matcher):
            continue
        started_scope = {
            **scope_rule,
            "start_level": item.get("style_level", 0),
            "start_item": item,
        }
        active_scopes.append(started_scope)
        started_scopes.append(started_scope)

    return active_scopes, started_scopes


def collect_scope_rules(parsed_rules):
    scope_rules = []
    start_suffix = "_scope_start_item"
    content_suffix = "_scope_content_item"

    for rule_name in parsed_rules or {}:
        if not rule_name.endswith(start_suffix):
            continue
        scope_name = rule_name[:-len(start_suffix)]
        content_rule_name = f"{scope_name}{content_suffix}"
        if content_rule_name not in parsed_rules:
            continue
        scope_rules.append({
            "name": scope_name,
            "start_rule": rule_name,
            "content_rule": content_rule_name,
        })

    return scope_rules


def item_ends_scope(item, active_scope):
    start_level = active_scope.get("start_level", 0)
    item_level = item.get("style_level", 0)
    return start_level > 0 and item_level > 0 and item_level <= start_level


def build_scope_content_mismatch(item, active_scope, parsed_rules, config_styles):
    return {
        "context": (
            f"Секция {item['section_index']}, "
            f"Параграф {item['paragraph_index']}"
        ),
        "style": (
            get_xml_style_name_for_rule(
                active_scope["content_rule"],
                parsed_rules,
                config_styles,
            )
            or item.get("matched_style")
            or item.get("style")
            or item.get("parent_style")
            or "BNF"
        ),
        "property": "scope_content_mismatch",
        "expected": (
            f"В области <{active_scope['start_rule']}> "
            f"ожидается <{active_scope['content_rule']}>"
        ),
        "actual": item.get("text", ""),
        "page_number": item["page_number"],
        "run_text": item.get("text", ""),
    }


def build_scope_location_mismatch(item, scope_rule, parsed_rules, config_styles):
    return {
        "context": (
            f"Секция {item['section_index']}, "
            f"Параграф {item['paragraph_index']}"
        ),
        "style": (
            get_xml_style_name_for_rule(
                scope_rule["content_rule"],
                parsed_rules,
                config_styles,
            )
            or item.get("matched_style")
            or item.get("style")
            or item.get("parent_style")
            or "BNF"
        ),
        "property": "scope_location_mismatch",
        "expected": (
            f"<{scope_rule['content_rule']}> находится внутри области, "
            f"начатой <{scope_rule['start_rule']}>"
        ),
        "actual": item.get("text", ""),
        "page_number": item["page_number"],
        "run_text": item.get("text", ""),
    }


# Проверка правил следования элементов
def validate_follow_rules(items, parsed_rules, matcher, config_styles):
    mismatches = []
    follow_rules = {
        rule_name: alternatives
        for rule_name, alternatives in (parsed_rules or {}).items()
        if rule_name.endswith("_follow")
    }
    if not follow_rules:
        return mismatches

    for rule_name, alternatives in follow_rules.items():
        for sequence in alternatives:
            if not sequence or any(symbol_type != "nonterminal" for symbol_type, _ in sequence):
                continue

            expected_rules = [symbol_value for _, symbol_value in sequence]
            if len(expected_rules) < 2:
                continue

            for item_index in range(len(items)):
                if not item_matches_rule(items[item_index], expected_rules[0], matcher):
                    continue

                next_index = item_index + 1
                if next_index >= len(items):
                    mismatches.append(
                        build_follow_mismatch(
                            item=items[item_index],
                            rule_name=rule_name,
                            expected_rule=expected_rules[1],
                            actual_text="Конец документа",
                            parsed_rules=parsed_rules,
                            config_styles=config_styles,
                        )
                    )
                    continue

                next_item = items[next_index]
                if not item_matches_rule(next_item, expected_rules[1], matcher):
                    mismatches.append(
                        build_follow_mismatch(
                            item=items[item_index],
                            rule_name=rule_name,
                            expected_rule=expected_rules[1],
                            actual_text=next_item.get("text") or next_item.get("style") or "Пустой элемент",
                            parsed_rules=parsed_rules,
                            config_styles=config_styles,
                        )
                    )

    return mismatches


def item_matches_rule(item, rule_name, matcher):
    context = {
        "style_level": item.get("style_level", 0),
        "style": item.get("style"),
        "parent_style": item.get("parent_style"),
        "matched_style": item.get("matched_style"),
    }
    return matcher.matches(rule_name, item.get("text", ""), context)


def build_follow_mismatch(
    item,
    rule_name,
    expected_rule,
    actual_text,
    parsed_rules,
    config_styles,
):
    return {
        "context": (
            f"Секция {item['section_index']}, "
            f"Параграф {item['paragraph_index']}"
        ),
        "style": (
            get_xml_style_name_for_rule(
                expected_rule,
                parsed_rules,
                config_styles,
            )
            or item.get("matched_style")
            or item.get("style")
            or item.get("parent_style")
            or "BNF"
        ),
        "property": "sequence_mismatch",
        "expected": f"После <{rule_name}> ожидается <{expected_rule}>",
        "actual": actual_text,
        "page_number": item["page_number"],
        "run_text": item.get("text", ""),
    }


def normalize_style_slug(style_name):
    if not style_name:
        return ""
    return " ".join(str(style_name).lower().split())


def style_predicate_matches(predicate, context):
    expected = (predicate or "").split(":", 1)[1].strip().lower()
    style_level = context.get("style_level", 0)
    style_slug = normalize_style_slug(context.get("style"))
    parent_style_slug = normalize_style_slug(context.get("parent_style"))
    matched_style_slug = normalize_style_slug(context.get("matched_style"))

    if expected == "heading1":
        return style_level == 1
    if expected == "heading2":
        return style_level == 2
    if expected == "heading3":
        return style_level == 3
    if expected == "nonheading":
        return style_level == 0

    expected_style_slug = expected.replace("_", " ")
    return (
        style_slug == expected_style_slug
        or parent_style_slug == expected_style_slug
        or matched_style_slug == expected_style_slug
    )


def get_expected_item_rules_for_style(
    parsed_rules,
    context,
    rule_names=None,
):
    matched_rules = []
    if rule_names is None:
        rule_names = parsed_rules or {}
    for rule_name in rule_names:
        if not rule_name.endswith("_item") or is_control_item_rule(rule_name):
            continue
        predicates = collect_style_predicates_for_rule(rule_name, parsed_rules)
        if predicates and any(style_predicate_matches(predicate, context) for predicate in predicates):
            matched_rules.append(rule_name)
    return matched_rules


def collect_style_predicates_for_rule(rule_name, parsed_rules, visited=None):
    if visited is None:
        visited = set()
    if rule_name in visited:
        return []
    visited.add(rule_name)

    predicates = []
    for sequence in (parsed_rules or {}).get(rule_name, []):
        for symbol_type, symbol_value in sequence:
            if symbol_type == "literal" and symbol_value.startswith("@style:"):
                predicates.append(symbol_value)
            elif symbol_type == "nonterminal":
                predicates.extend(
                    collect_style_predicates_for_rule(
                        symbol_value,
                        parsed_rules,
                        visited.copy(),
                    )
                )
    return predicates


# Сравнение фактических и эталонных свойств
def compare_expected_properties(actual_dict, expected_dict, context, style_name, page_number, run_text=""):
    mismatches = []
    for property_name, expected_value in (expected_dict or {}).items():
        actual_value = actual_dict.get(property_name)

        if style_name == "List Paragraph" and property_name == "left_indent":
            if list_left_indent_matches(actual_dict, expected_dict):
                continue
            actual_text, expected_text = normalize_list_left_indent_for_compare(
                actual_dict,
                expected_dict,
            )
        else:
            actual_text, expected_text = normalize_values_for_compare(
                actual_value,
                expected_value,
                property_name=property_name,
            )
        if actual_text == expected_text:
            continue

        mismatch = {
            "context": context,
            "style": style_name,
            "property": property_name,
            "expected": expected_text,
            "actual": actual_text,
            "page_number": page_number,
        }
        if run_text:
            mismatch["run_text"] = run_text
        mismatches.append(mismatch)

    return mismatches


def list_property_matches(property_name, actual_value, actual_properties, expected_properties):
    if property_name == "left_indent":
        return list_left_indent_matches(actual_properties, expected_properties)

    actual_text, expected_text = normalize_values_for_compare(
        actual_value,
        expected_properties[property_name],
        property_name=property_name,
    )
    return actual_text == expected_text


def list_left_indent_matches(actual_properties, expected_properties):
    actual_left = actual_properties.get("left_indent")
    expected_left = expected_properties.get("left_indent")

    actual_number, actual_unit = parse_comparable_number_with_unit(actual_left)
    expected_left_number, expected_unit = parse_comparable_number_with_unit(expected_left)

    if actual_number is None or expected_left_number is None:
        return False

    if expected_unit:
        actual_value = convert_actual_number_to_expected_unit(
            actual_number,
            expected_unit,
            property_name="left_indent",
        )
        tolerance = unit_tolerance(expected_unit) or 0
        return actual_value + tolerance >= expected_left_number

    if actual_unit:
        return False

    return actual_number >= expected_left_number


def normalize_list_left_indent_for_compare(actual_properties, expected_properties):
    actual_left = actual_properties.get("left_indent")
    expected_left = expected_properties.get("left_indent")
    actual_number, actual_unit = parse_comparable_number_with_unit(actual_left)
    expected_number, expected_unit = parse_comparable_number_with_unit(expected_left)

    if actual_number is None or expected_number is None:
        return normalize_scalar(actual_left), f">= {normalize_scalar(expected_left)}"

    if expected_unit:
        actual_value = convert_actual_number_to_expected_unit(
            actual_number,
            expected_unit,
            property_name="left_indent",
        )
        return (
            f"{format_number(actual_value)} {expected_unit}",
            f">= {format_number(expected_number)} {expected_unit}",
        )

    if actual_unit:
        return f"{format_number(actual_number)} {actual_unit}", f">= {format_number(expected_number)}"

    return format_number(actual_number), f">= {format_number(expected_number)}"


# Нормализация значений перед сравнением
def normalize_values_for_compare(actual_value, expected_value, property_name=None):
    expected_range = parse_comparable_range_with_unit(expected_value)
    actual_number, actual_unit = parse_comparable_number_with_unit(actual_value)

    if expected_range and actual_number is not None:
        min_expected, max_expected, expected_unit = expected_range
        actual_converted = convert_actual_number_for_expected_unit(
            actual_number,
            expected_unit,
            property_name,
        )
        expected_text = format_range(min_expected, max_expected, expected_unit)
        if value_within_inclusive_range(actual_converted, min_expected, max_expected, expected_unit):
            return expected_text, expected_text
        return format_number(actual_converted), expected_text

    expected_number, expected_unit = parse_comparable_number_with_unit(expected_value)

    if expected_unit and actual_number is not None:
        actual_converted = convert_actual_number_to_expected_unit(
            actual_number,
            expected_unit,
            property_name,
        )
        if values_within_unit_tolerance(actual_converted, expected_number, expected_unit):
            return format_number(expected_number), format_number(expected_number)
        return format_number(actual_converted), format_number(expected_number)

    if expected_number is not None and actual_number is not None and not expected_unit and not actual_unit:
        return format_number(actual_number), format_number(expected_number)

    return normalize_scalar(actual_value), normalize_scalar(expected_value)


def parse_comparable_range_with_unit(value):
    if is_missing_value(value) or isinstance(value, bool):
        return None

    if not isinstance(value, str):
        return None

    text = value.strip()
    match = re.fullmatch(
        r"([-+]?\d+(?:\.\d+)?)\s*-\s*([-+]?\d+(?:\.\d+)?)\s*(см|СЃРј|סל|cm|мм|РјРј|mm|пт|РїС‚|pt)?",
        text,
    )
    if not match:
        return None

    min_value = float(match.group(1))
    max_value = float(match.group(2))
    if min_value > max_value:
        return None
    unit = normalize_unit(match.group(3))
    return min_value, max_value, unit


def normalize_unit(unit):
    if not unit:
        return None
    if unit in ("см", "СЃРј", "סל", "cm"):
        return "см"
    if unit in ("мм", "РјРј", "mm"):
        return "мм"
    if unit in ("пт", "РїС‚", "pt"):
        return "пт"
    return None


def convert_actual_number_for_expected_unit(actual_number, expected_unit, property_name=None):
    if expected_unit:
        return convert_actual_number_to_expected_unit(actual_number, expected_unit, property_name)
    return actual_number


def value_within_inclusive_range(actual_value, min_expected, max_expected, unit):
    tolerance = unit_tolerance(unit) if unit else 0
    if tolerance is None:
        tolerance = 0
    return float(min_expected) - tolerance <= float(actual_value) <= float(max_expected) + tolerance


def format_range(min_value, max_value, unit):
    text = f"{format_number(min_value)}-{format_number(max_value)}"
    if unit:
        text = f"{text} {unit}"
    return text


def parse_comparable_number_with_unit(value):
    if is_missing_value(value) or isinstance(value, bool):
        return None, None

    return parse_value_with_unit(value)


def convert_actual_number_to_expected_unit(actual_number, expected_unit, property_name=None):
    if property_name in {"width", "height"}:
        if expected_unit == "см":
            return round(actual_number, 3)
        if expected_unit == "мм":
            return round(cm_to_mm(actual_number), 2)
        if expected_unit == "пт":
            return round(cm_to_pt(actual_number), 2)

    return convert_pt_to_unit(actual_number, expected_unit)


def normalize_scalar(value):
    if is_missing_value(value):
        return "None"
    return str(value).strip()


def is_missing_value(value):
    if value is None:
        return True
    if isinstance(value, str) and value.strip().lower() == "nothing":
        return True
    return False


def normalize_text_upper(value):
    return " ".join((value or "").split()).upper()


def format_number(value):
    rounded = round(float(value), 6)
    if rounded.is_integer():
        return str(int(rounded))
    return str(rounded).rstrip("0").rstrip(".")


def unit_tolerance(unit):
    tolerances = {
        "см": 0.01,
        "мм": 0.1,
    }
    return tolerances.get(unit)


def values_within_unit_tolerance(actual_value, expected_value, unit):
    tolerance = unit_tolerance(unit)
    if tolerance is None:
        return False
    return abs(float(actual_value) - float(expected_value)) < tolerance

