import docx
import os
import re
from copy import deepcopy
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.font import Font
from docx.text.parfmt import ParagraphFormat
from defaults import (
    NORMAL_PARAGRAPH_DEFAULTS,
    NORMAL_RUN_DEFAULTS,
    HEADING1_PARAGRAPH_DEFAULTS,
    HEADING1_RUN_DEFAULTS,
    HEADING2_PARAGRAPH_DEFAULTS,
    HEADING2_RUN_DEFAULTS,
)


# Чтение обязательных заголовков из BNF
def load_h1_const_titles_from_bnf(bnf_file):
    if not os.path.lexists(bnf_file):
        return []

    h1_rule = ""
    current_rule = None
    with open(bnf_file, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue

            match = re.match(r"^<([^>]+)>\s*::=\s*(.+)$", line)
            if match:
                current_rule = match.group(1).strip()
                if current_rule == "h1_const":
                    h1_rule = match.group(2).strip()
                continue

            if current_rule == "h1_const" and line.startswith("|"):
                h1_rule = f"{h1_rule} {line}"

    titles = re.findall(r'"([^"]*)"', h1_rule)
    result = []
    seen = set()
    for title in titles:
        normalized = " ".join((title or "").split()).upper()
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(title)
    return result


# Обязательные заголовки
H1_CONST_TITLES = []
H1_CONST_TITLE_INDEX = {
    " ".join((title or "").split()).upper(): idx for idx, title in enumerate(H1_CONST_TITLES)
}


# Нормализация пробелов в тексте
def normalize_text(text):
    return " ".join((text or "").split())


# Классификация абзаца по содержимому
def classify_paragraph_token(paragraph):
    paragraph_text = normalize_text(paragraph.text)
    paragraph_text_normalized = paragraph_text.upper()

    if not paragraph_text:
        return {
            "type": "EMPTY",
            "text": "",
            "level": 0,
        }

    if paragraph_text_normalized in H1_CONST_TITLE_INDEX:
        token_type_by_index = {
            0: "H1_INTRO",
            1: "H1_CONCLUSION",
            2: "H1_REFERENCES",
        }
        token_type = token_type_by_index.get(H1_CONST_TITLE_INDEX[paragraph_text_normalized], "H1_CONST")
        return {
            "type": token_type,
            "text": paragraph_text,
            "level": 1,
        }

    heading_1_match = re.match(r"^(\d+)\.\s+(.+)$", paragraph_text)
    heading_2_match = re.match(r"^(\d+)\.(\d+)\.\s+(.+)$", paragraph_text)
    heading_3_match = re.match(r"^(\d+)\.(\d+)\.(\d+)\.\s+(.+)$", paragraph_text)

    if heading_3_match:
        return {
            "type": "H3_NUMBERED",
            "text": paragraph_text,
            "level": 3,
            "number": ".".join(heading_3_match.groups()[:3]),
            "title": heading_3_match.group(4),
        }

    if heading_2_match:
        return {
            "type": "H2_NUMBERED",
            "text": paragraph_text,
            "level": 2,
            "number": ".".join(heading_2_match.groups()[:2]),
            "title": heading_2_match.group(3),
        }

    if heading_1_match:
        return {
            "type": "H1_NUMBERED",
            "text": paragraph_text,
            "level": 1,
            "number": heading_1_match.group(1),
            "title": heading_1_match.group(2),
        }

    return {
        "type": "PARAGRAPH",
        "text": paragraph_text,
        "level": 0,
    }


# Разбор DOCX файла
def parse_docx(filename):
    document = docx.Document(filename)
    document_dict = {
        "sections": [],
        "tokens": [],
    }

    page_number = 1
    odd_even_pages = document.settings.odd_and_even_pages_header_footer
    numbering_format_cache = {}
    doc_default_paragraph_format = None
    doc_default_font = None

    # Получение дефолтных свойств документа
    # Получение узла docDefaults из styles.xml
    def get_doc_defaults_element():
        return document.styles.element.find(qn("w:docDefaults"))

    # Подготовка дефолтного формата абзаца
    def get_doc_default_paragraph_format():
        nonlocal doc_default_paragraph_format
        if doc_default_paragraph_format is not None:
            return doc_default_paragraph_format

        doc_defaults = get_doc_defaults_element()
        paragraph_properties = (
            doc_defaults.find(qn("w:pPrDefault")).find(qn("w:pPr"))
            if doc_defaults is not None and doc_defaults.find(qn("w:pPrDefault")) is not None
            else None
        )
        if paragraph_properties is None:
            return None

        temporary_paragraph = OxmlElement("w:p")
        temporary_paragraph.append(deepcopy(paragraph_properties))
        doc_default_paragraph_format = ParagraphFormat(temporary_paragraph)
        return doc_default_paragraph_format

    # Подготовка дефолтного формата текста
    def get_doc_default_font():
        nonlocal doc_default_font
        if doc_default_font is not None:
            return doc_default_font

        doc_defaults = get_doc_defaults_element()
        run_properties = (
            doc_defaults.find(qn("w:rPrDefault")).find(qn("w:rPr"))
            if doc_defaults is not None and doc_defaults.find(qn("w:rPrDefault")) is not None
            else None
        )
        if run_properties is None:
            return None

        temporary_run = OxmlElement("w:r")
        temporary_run.append(deepcopy(run_properties))
        doc_default_font = Font(temporary_run, None)
        return doc_default_font

    def to_pt_rounded(value):
        if value is None:
            return None
        return value / 12700

    def serialize_property_value(value):
        return value

    def get_default_style_key(style_name):
        normalized = (style_name or "").strip().lower()
        if normalized == "heading 1":
            return "heading1"
        if normalized == "heading 2":
            return "heading2"
        return "normal"

    def get_paragraph_defaults(style_name):
        key = get_default_style_key(style_name)
        if key == "heading1":
            return HEADING1_PARAGRAPH_DEFAULTS
        if key == "heading2":
            return HEADING2_PARAGRAPH_DEFAULTS
        return NORMAL_PARAGRAPH_DEFAULTS

    def get_run_defaults(style_name):
        key = get_default_style_key(style_name)
        if key == "heading1":
            return HEADING1_RUN_DEFAULTS
        if key == "heading2":
            return HEADING2_RUN_DEFAULTS
        return NORMAL_RUN_DEFAULTS

    # Получение свойств нумерации абзаца
    # Поиск параметров нумерации абзаца
    def get_numbering_properties(paragraph):
        paragraph_properties = paragraph._p.pPr
        if paragraph_properties is not None and paragraph_properties.numPr is not None:
            return paragraph_properties.numPr

        style = paragraph.style
        while style is not None:
            style_properties = style.element.pPr
            if style_properties is not None and style_properties.numPr is not None:
                return style_properties.numPr
            style = style.base_style

        return None

    # Получение формата уровня списка
    def get_numbering_paragraph_format(paragraph):
        numbering_properties = get_numbering_properties(paragraph)
        if numbering_properties is None or numbering_properties.numId is None:
            return None

        num_id = str(numbering_properties.numId.val)
        level_id = str(numbering_properties.ilvl.val if numbering_properties.ilvl is not None else 0)
        cache_key = (num_id, level_id)
        if cache_key in numbering_format_cache:
            return numbering_format_cache[cache_key]

        try:
            numbering_root = document.part.numbering_part.element
        except (AttributeError, KeyError):
            numbering_format_cache[cache_key] = None
            return None

        numbering_definition = next((node for node in numbering_root.findall(qn("w:num")) if node.get(qn("w:numId")) == num_id), None,)
        if numbering_definition is None:
            numbering_format_cache[cache_key] = None
            return None

        numbering_level = None
        for level_override in numbering_definition.findall(qn("w:lvlOverride")):
            if level_override.get(qn("w:ilvl")) != level_id:
                continue
            numbering_level = level_override.find(qn("w:lvl"))
            if numbering_level is not None:
                break

        if numbering_level is None:
            abstract_id_node = numbering_definition.find(qn("w:abstractNumId"))
            abstract_id = (abstract_id_node.get(qn("w:val")) if abstract_id_node is not None else None)
            abstract_definition = next((node for node in numbering_root.findall(qn("w:abstractNum")) if node.get(qn("w:abstractNumId")) == abstract_id), None,)
            if abstract_definition is not None:
                numbering_level = next((node for node in abstract_definition.findall(qn("w:lvl")) if node.get(qn("w:ilvl")) == level_id), None,)

        level_properties = (numbering_level.find(qn("w:pPr")) if numbering_level is not None else None)
        if level_properties is None:
            numbering_format_cache[cache_key] = None
            return None

        temporary_paragraph = OxmlElement("w:p")
        temporary_paragraph.append(deepcopy(level_properties))
        numbering_format = ParagraphFormat(temporary_paragraph)
        numbering_format_cache[cache_key] = numbering_format
        return numbering_format

    # Чтение свойства из нумерации
    def resolve_numbering_format_value(paragraph, attr_name):
        numbering_format = get_numbering_paragraph_format(paragraph)
        if numbering_format is None:
            return None

        return getattr(numbering_format, attr_name, None)

    # Вычисление фактического свойства абзаца
    def resolve_paragraph_format_value(paragraph, attr_name):
        paragraph_format = paragraph.paragraph_format
        value = getattr(paragraph_format, attr_name, None)
        if value is not None:
            return value

        numbering_value = resolve_numbering_format_value(paragraph, attr_name)
        if numbering_value is not None:
            return numbering_value

        style = paragraph.style
        if style and style.paragraph_format:
            style_value = getattr(style.paragraph_format, attr_name, None)
            if style_value is not None:
                return style_value

        base_style = style.base_style if style else None
        if base_style and base_style.paragraph_format:
            base_style_value = getattr(base_style.paragraph_format, attr_name, None)
            if base_style_value is not None:
                return base_style_value

        doc_default_format = get_doc_default_paragraph_format()
        doc_default_value = getattr(doc_default_format, attr_name, None) if doc_default_format else None
        if doc_default_value is not None:
            return doc_default_value

        paragraph_defaults = get_paragraph_defaults(style.name if style else None)
        if attr_name in paragraph_defaults:
            return paragraph_defaults[attr_name]

        return None

    def resolve_first_line_indent(paragraph):
        return resolve_paragraph_format_value(paragraph, "first_line_indent")

    def normalize_left_indent(left_indent, first_line_indent):
        if (
            left_indent is not None
            and first_line_indent is not None
            and first_line_indent < 0
        ):
            return left_indent + first_line_indent
        return left_indent

    # Вычисление фактического свойства текста
    def resolve_run_font_value(paragraph_style, run, paragraph_style_name, attr_name):
        run_font = run.font
        value = getattr(run_font, attr_name, None) if run_font else None
        if value is not None:
            return value
        
        paragraph_style_font = paragraph_style.font if paragraph_style and paragraph_style.font else None
        style_value = getattr(paragraph_style_font, attr_name, None) if paragraph_style_font else None
        if style_value is not None:
            return style_value

        paragraph_style_base = paragraph_style.base_style if paragraph_style else None
        paragraph_style_base_font = paragraph_style_base.font if paragraph_style_base and paragraph_style_base.font else None
        base_style_value = getattr(paragraph_style_base_font, attr_name, None) if paragraph_style_base_font else None
        if base_style_value is not None:
            return base_style_value

        doc_default_font = get_doc_default_font()
        doc_default_value = getattr(doc_default_font, attr_name, None) if doc_default_font else None
        if doc_default_value is not None:
            return doc_default_value

        return get_run_defaults(paragraph_style_name).get(attr_name)

    # Вычисление фактического имени шрифта
    def resolve_run_font_name(paragraph_style, run, paragraph_style_name):
        run_font = run.font
        if run_font and run_font.name is not None:
            return run_font.name

        paragraph_style_font = paragraph_style.font if paragraph_style and paragraph_style.font else None
        if paragraph_style_font and paragraph_style_font.name is not None:
            return paragraph_style_font.name

        paragraph_style_base = paragraph_style.base_style if paragraph_style else None
        paragraph_style_base_font = paragraph_style_base.font if paragraph_style_base and paragraph_style_base.font else None
        if paragraph_style_base_font and paragraph_style_base_font.name is not None:
            return paragraph_style_base_font.name

        doc_default_font = get_doc_default_font()
        if doc_default_font and doc_default_font.name is not None:
            return doc_default_font.name

        return get_run_defaults(paragraph_style_name).get("font_name")

    # Вычисление фактического цвета текста
    def resolve_run_color(paragraph_style, run, paragraph_style_name):
        run_font = run.font
        if run_font and run_font.color and run_font.color.rgb is not None:
            return f"{run_font.color.rgb}"
        if paragraph_style and paragraph_style.font and paragraph_style.font.color and paragraph_style.font.color.rgb is not None:
            return f"{paragraph_style.font.color.rgb}"
        if paragraph_style and paragraph_style.base_style and paragraph_style.base_style.font and paragraph_style.base_style.font.color and paragraph_style.base_style.font.color.rgb is not None:
            return f"{paragraph_style.base_style.font.color.rgb}"
        doc_default_font = get_doc_default_font()
        if doc_default_font and doc_default_font.color and doc_default_font.color.rgb is not None:
            return f"{doc_default_font.color.rgb}"
        default_color = get_run_defaults(paragraph_style_name).get("color")
        return str(default_color) if default_color is not None else None

    # Поиск фактического разрыва страницы перед текстом
    def has_rendered_break_before_text(run):
        xml = run.element.xml
        break_pos = xml.find("<w:lastRenderedPageBreak")
        if break_pos == -1:
            return False
        text_pos = xml.find("<w:t")
        if text_pos == -1:
            return False
        return break_pos < text_pos

    # Обход разделов документа Word
    for section_index, section in enumerate(document.sections):
        section_dict = {
            "properties": [],
            "paragraphs": [],
        }

        section_properties = {
            "section_number": section_index + 1,
            "start_type": f"{section.start_type}".split(" ")[0] if section.start_type else None,
            "orientation": f"{section.orientation}".split(" ")[0] if section.orientation else None,
            "left_margin": section.left_margin / 12700 if section.left_margin else None,
            "right_margin": section.right_margin / 12700 if section.right_margin else None,
            "top_margin": section.top_margin / 12700 if section.top_margin else None,
            "bottom_margin": section.bottom_margin / 12700 if section.bottom_margin else None,
            "header_distance": section.header_distance / 12700 if section.header_distance else None,
            "footer_distance": section.footer_distance / 12700 if section.footer_distance else None,
            "gutter": section.gutter / 12700 if section.gutter else None,
            "page_height": section.page_height / 12700 if section.page_height else None,
            "page_width": section.page_width / 12700 if section.page_width else None,
            "different_first_page_header_footer": section.different_first_page_header_footer,
            "odd_and_even_pages_header_footer": odd_even_pages,
        }

        for key, value in section_properties.items():
            section_dict["properties"].append({key: serialize_property_value(value)})

        # Обход содержимого раздела в исходном порядке
        for sinum, section_item in enumerate(section.iter_inner_content()):
            # Представление таблицы как отдельного элемента
            if isinstance(section_item, docx.table.Table):
                section_dict["paragraphs"].append({
                    "element_type": "table",
                    "properties": [
                        {"section_number": section_index + 1},
                        {"page_number": page_number},
                        {"style": "Table"},
                        {"parent_style": None},
                    ],
                    "token": {
                        "type": "TABLE",
                        "text": "[TABLE]",
                        "level": 0,
                    },
                    "runs": [],
                })
                table_breaks = 0
                previous_row_had_break = False
                for row in section_item.rows:
                    row_has_break = "<w:lastRenderedPageBreak" in row._tr.xml
                    if row_has_break and not previous_row_had_break:
                        table_breaks += 1
                    previous_row_had_break = row_has_break
                if table_breaks > 0:
                    page_number += table_breaks
                continue

            if not isinstance(section_item, docx.text.paragraph.Paragraph):
                continue

            paragraph = section_item
            paragraph_dict = {
                "properties": [],
                "runs": [],
            }
            paragraph_format = paragraph.paragraph_format
            paragraph_token = classify_paragraph_token(paragraph)
            if any("w:drawing" in run.element.xml for run in paragraph.runs):
                paragraph_token = {
                    "type": "FIGURE",
                    "text": "[FIGURE]",
                    "level": 0,
                }

            if paragraph_format.page_break_before:
                page_number += 1

            paragraph_style = paragraph.style
            paragraph_page_number = page_number
            if paragraph.runs:
                first_run = paragraph.runs[0]
                if has_rendered_break_before_text(first_run):
                    paragraph_page_number = page_number + 1
            first_line_indent_value = resolve_first_line_indent(paragraph)
            alignment_value = resolve_paragraph_format_value(paragraph, "alignment")
            line_spacing_value = resolve_paragraph_format_value(paragraph, "line_spacing")
            left_indent_value = resolve_paragraph_format_value(paragraph, "left_indent")
            left_indent_value = normalize_left_indent(
                left_indent_value,
                first_line_indent_value,
            )
            right_indent_value = resolve_paragraph_format_value(paragraph, "right_indent")
            page_break_before_value = resolve_paragraph_format_value(paragraph, "page_break_before")
            space_before_value = resolve_paragraph_format_value(paragraph, "space_before")
            space_after_value = resolve_paragraph_format_value(paragraph, "space_after")
            keep_together_value = resolve_paragraph_format_value(paragraph, "keep_together")
            keep_with_next_value = resolve_paragraph_format_value(paragraph, "keep_with_next")
            widow_control_value = resolve_paragraph_format_value(paragraph, "widow_control")
            paragraph_properties = {
                "section_number": section_index + 1,
                "page_number": paragraph_page_number,
                "style": paragraph_style.name if paragraph_style else None,
                "parent_style": paragraph_style.base_style.name if paragraph_style and paragraph_style.base_style else None,
                "alignment": f"{alignment_value}".split(' ')[0] if alignment_value is not None else None,
                "line_spacing": line_spacing_value,
                "first_line_indent": to_pt_rounded(first_line_indent_value),
                "left_indent": to_pt_rounded(left_indent_value),
                "right_indent": to_pt_rounded(right_indent_value),
                "page_break_before": page_break_before_value,
                "space_before": to_pt_rounded(space_before_value),
                "space_after": to_pt_rounded(space_after_value),
                "keep_together": keep_together_value,
                "keep_with_next": keep_with_next_value,
                "widow_control": widow_control_value,
            }

            paragraph_defaults = {}

            for key, default_value in paragraph_defaults.items():
                if paragraph_properties.get(key) is None:
                    paragraph_properties[key] = default_value

            paragraph_dict["token"] = paragraph_token
            document_dict["tokens"].append({
                "section_number": section_index + 1,
                "page_number": paragraph_page_number,
                "style": paragraph_properties.get("style"),
                "parent_style": paragraph_properties.get("parent_style"),
                **paragraph_token,
            })

            paragraph_rendered_breaks = len(re.findall(r"<w:lastRenderedPageBreak\b[^>]*/>", paragraph._element.xml))

            run_breaks_total = 0
            for j, run in enumerate(paragraph.runs):
                run_dict = {
                    "properties": [],
                }
                run_style = run.style
                run_rendered_breaks = len(re.findall(r"<w:lastRenderedPageBreak\b[^>]*/>", run.element.xml))
                run_has_page_break = run.contains_page_break
                if run_rendered_breaks == 0 and run_has_page_break:
                    run_rendered_breaks = 1
                run_breaks_total += run_rendered_breaks

                if run_rendered_breaks > 0:
                    run_page_number = f"{page_number}-{page_number + run_rendered_breaks}"
                    page_number += run_rendered_breaks
                else:
                    run_page_number = page_number

                paragraph_style_name = paragraph.style.name if paragraph.style else None
                paragraph_font_name = resolve_run_font_name(paragraph_style, run, paragraph_style_name)
                size_value = resolve_run_font_value(paragraph_style, run, paragraph_style_name, "size")
                size_pt = size_value.pt if hasattr(size_value, "pt") else size_value
                paragraph_style = paragraph.style

                run_properties = {
                    "style": paragraph_style.name if paragraph_style else None,
                    "parent_style": paragraph_style.base_style.name if paragraph_style and paragraph_style.base_style else None,
                    "page_number": run_page_number,
                    "size": size_pt,
                    "font_name": paragraph_font_name,
                    "color": resolve_run_color(paragraph_style, run, paragraph_style_name),
                    "bold": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "bold"),
                    "strike": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "strike"),
                    "double_strike": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "double_strike"),
                    "underline": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "underline"),
                    "italic": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "italic"),
                    "subscript": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "subscript"),
                    "superscript": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "superscript"),
                    "highlight_color": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "highlight_color"),
                    "all_caps": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "all_caps"),
                    "hidden": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "hidden"),
                    "emboss": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "emboss"),
                    "complex_script": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "complex_script"),
                    "math": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "math"),
                    "imprint": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "imprint"),
                    "outline": resolve_run_font_value(paragraph_style, run, paragraph_style_name, "outline"),
                }

                run_defaults = {}

                for key, default_value in run_defaults.items():
                    if run_properties.get(key) is None:
                        run_properties[key] = default_value

                has_drawing = "w:drawing" in run.element.xml
                if has_drawing:
                    try:
                        drawing_extent = run.element.xpath(".//w:drawing//wp:inline//wp:extent")[0]
                        cx = int(drawing_extent.get('cx')) / 360000
                        cy = int(drawing_extent.get('cy')) / 360000
                        paragraph_properties['width'] = round(cx, 2)
                        paragraph_properties['height'] = round(cy, 2)
                    except (IndexError, ValueError, AttributeError):
                        pass

                    next_items = list(section.iter_inner_content())
                    aftertext = ""
                    if sinum + 1 < len(next_items) and hasattr(next_items[sinum + 1], "runs"):
                        aftertext = "".join([x.text for x in next_items[sinum + 1].runs])

                    paragraph_properties['aftertext'] = aftertext
                    continue

                run_words = [word for word in run.text.split() if word]

                if not run_words and not has_drawing:
                    continue

                properties = []
                for key, value in run_properties.items():
                    properties.append({key: serialize_property_value(value)})

                if j > 0 and paragraph_dict["runs"] and not has_drawing:
                    prev_run_dict = paragraph_dict["runs"][-1]
                    if prev_run_dict["properties"] == properties:
                        prev_words = prev_run_dict.get("text", [])
                        if isinstance(prev_words, list):
                            prev_words.extend(run_words)
                            prev_run_dict["text"] = prev_words
                        else:
                            prev_run_dict["text"] = [str(prev_words)] + run_words
                        continue

                run_dict["properties"] = properties
                run_dict["text"] = run_words
                paragraph_dict["runs"].append(run_dict)

            for key, value in paragraph_properties.items():
                paragraph_dict["properties"].append({key: serialize_property_value(value)})

            section_dict["paragraphs"].append(paragraph_dict)

            if run_breaks_total == 0:
                if paragraph_rendered_breaks > 0:
                    page_number += paragraph_rendered_breaks
                elif paragraph.contains_page_break:
                    page_number += 1

            if "w:sectPr" in paragraph._element.xml:
                page_number += 1

        document_dict["sections"].append(section_dict)

    return document_dict
