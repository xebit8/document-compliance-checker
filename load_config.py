import xml.etree.ElementTree as ET
import json


# Нормализация текста заголовка
def normalize_heading_title(value):
    return " ".join((value or "").split()).upper()


# Чтение XML-конфигурации
def parse_config(filename):
    tree = ET.parse(filename)
    root = tree.getroot()
    styles = {}
    section_properties = {}
    figure_properties = {}
    section_properties_by_section = {}
    heading_styles_by_section = {}
    template_styles_by_section = {}

    # Чтение набора свойств
    def parse_properties(properties_node, convert_types=False):
        parsed_properties = {}
        if properties_node is None:
            return parsed_properties

        for property_node in properties_node.findall('Property'):
            property_name = property_node.attrib.get('name')
            if not property_name:
                continue
            value = property_node.text
            if convert_types and value:
                try:
                    if value.lower() in ('true', 'false'):
                        value = value.lower() == 'true'
                    elif '.' in value:
                        value = float(value)
                    else:
                        value = int(value)
                except (ValueError, AttributeError):
                    pass
            parsed_properties[property_name] = value

        return parsed_properties

    # Чтение стилей из XML
    def parse_styles(styles_node):
        parsed_styles = {}
        if styles_node is None:
            return parsed_styles

        for style in styles_node.findall('Style'):
            style_name = style.attrib.get("name")
            if not style_name:
                continue
            style_properties_node = style.find('StyleProperties')
            if style_properties_node is None:
                style_properties_node = style.find('Properties')
            parsed_styles[style_name] = parse_properties(style_properties_node)

        return parsed_styles

    # Обработка основного формата конфигурации
    if root.tag == 'Properties':
        sections_node = root.find('Sections')
        if sections_node is not None:
            for section in sections_node.findall('Section'):
                section_order = section.attrib.get('order')
                section_props = parse_properties(section.find('SectionProperties'))
                if section_order:
                    section_properties_by_section[section_order] = section_props
                if not section_properties and section_props:
                    section_properties = section_props
        else:
            section_properties = parse_properties(root.find('SectionProperties'))

        figure_properties_node = root.find('FigureProperties')
        if figure_properties_node is not None:
            figure_properties = parse_properties(figure_properties_node, convert_types=True)

        styles_node = root.find('Styles')
        if styles_node is None:
            raise ValueError("Missing <Styles> section in configuration file.")

        styles = parse_styles(styles_node)
    
    # Обработка старого формата конфигурации
    elif root.tag == 'ValidationSettings':
        sections_node = root.find('Sections')
        if sections_node is None:
            raise ValueError("Missing <Sections> section in validation settings file.")

        for section in sections_node.findall('Section'):
            section_name = section.attrib.get('name')
            current_section_properties = parse_properties(section.find('SectionProperties'))
            if section_name:
                section_properties_by_section[section_name] = current_section_properties

            if not section_properties and current_section_properties:
                section_properties = current_section_properties

            headings_node = section.find('Headings')
            if headings_node is None:
                continue

            section_heading_styles = {}
            section_template_styles = {}

            for heading in headings_node.findall('Heading'):
                heading_styles = parse_styles(heading.find('Styles'))
                heading_title = heading.attrib.get('title')

                if heading_title:
                    section_heading_styles[normalize_heading_title(heading_title)] = heading_styles
                else:
                    for style_name, style_properties in heading_styles.items():
                        if style_name not in section_template_styles:
                            section_template_styles[style_name] = style_properties

                for style_name, style_properties in heading_styles.items():
                    if style_name not in styles:
                        styles[style_name] = style_properties

            if section_name:
                heading_styles_by_section[section_name] = section_heading_styles
                template_styles_by_section[section_name] = section_template_styles
    else:
        raise ValueError(
            f"Unsupported config root '{root.tag}'. Expected 'Properties' or 'ValidationSettings'."
        )

    return {
        'styles': styles,
        'section_properties': section_properties,
        'figure_properties': figure_properties,
        'section_properties_by_section': section_properties_by_section,
        'heading_styles_by_section': heading_styles_by_section,
        'template_styles_by_section': template_styles_by_section,
    }
