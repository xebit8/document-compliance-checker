import docx
from lxml import etree


document = docx.Document(r"PATH")

text = ""
pb_counter = 1
for document_element in document.iter_inner_content():
    if isinstance(document_element, docx.text.paragraph.Paragraph):
        paragraph = document_element
        run_text = ""
        for run in paragraph.runs:
            if "<w:lastRenderedPageBreak/>" in run.element.xml:
                pb_counter += 1
                run_text += f"\n{50*'='}PageBreak No {pb_counter}{50*'='}\n"
            run_text += run.text
        
        if "w:sectPr" in paragraph._element.xml:
            pb_counter += 1
            run_text += f"\n{50*'='}PageBreak{50*'='}\n"
        run_text = run_text.strip()
        text += run_text + "\n"
    elif isinstance(document_element, docx.table.Table):
        table = document_element
        previous_row_had_break = False
        for row in table.rows:
            run_text = ""
            row_has_break = "<w:lastRenderedPageBreak" in row._tr.xml
            if row_has_break and not previous_row_had_break:
                pb_counter += 1
                run_text += f"\n{50*'='}PageBreak{50*'='}\n"
            previous_row_had_break = row_has_break
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    if "w:sectPr" in paragraph._element.xml:
                        pb_counter += 1
                        run_text += f"\n{50*'='}PageBreak{50*'='}\n"
            text += run_text + "\n"
print(text)
print(pb_counter)

# document = docx.Document(r"PATH")
# for section_index, section in enumerate(document.sections):
#     for sinum, section_item in enumerate(section.iter_inner_content()):
#         if isinstance(section_item, docx.table.Table):
#             continue

#         if not isinstance(section_item, docx.text.paragraph.Paragraph):
#             continue

#         paragraph = section_item
#         # print(f"pnum={pnum}")
#         for rnum, run in enumerate(paragraph.runs):
#             #print(f"rnum = {rnum}")
#             if "w:drawing" in run.element.xml:
#                 print(f"\n<w:drawing>")
#                 drawing_size = run.element.xpath(".//w:drawing//wp:inline//wp:extent")[0]
#                 print("size_x:", round(int(drawing_size.get('cx'))/360000, 2), "см")
#                 print("size_y:", round(int(drawing_size.get('cy'))/360000, 2), "см")
#                 print([x.text for x in document.paragraphs[sinum+1].runs])

# document = docx.Document(r"PATH")
# for section_index, section in enumerate(document.sections):
#     for sinum, section_item in enumerate(section.iter_inner_content()):
#         if isinstance(section_item, docx.table.Table):
#             continue

#         if not isinstance(section_item, docx.text.paragraph.Paragraph):
#             continue

#         paragraph = section_item

#         style = paragraph.style.name
#         base_style = paragraph.style.base_style.name if paragraph.style.base_style else None

#         style_first_line_indent = paragraph.style.paragraph_format.first_line_indent / 360000 if paragraph.style.paragraph_format.first_line_indent else None
#         base_style_first_line_indent = paragraph.style.base_style.paragraph_format.first_line_indent / 360000 if paragraph.style.base_style else None

#         first_line_indent = paragraph.paragraph_format.first_line_indent
#         left_indent = paragraph.paragraph_format.left_indent

#         print("".join([run.text for run in paragraph.runs]))
#         print("style:", style)
#         print("base style:", base_style)
#         print("style first line indent:", style_first_line_indent)
#         print("base style first line indent:", style_first_line_indent)
#         print("first line indent:", first_line_indent / 12700 if first_line_indent else 0)
#         print("left indent:", left_indent / 360000 if left_indent else 0)
#         print("\n")
        # print(f"pnum={pnum}")
        # for rnum, run in enumerate(paragraph.runs):
            #print(f"rnum = {rnum}")



    



# document = docx.Document(r"PATH")

# for section in document.sections:
#     for section_child in section.iter_inner_content():
#         if isinstance(section_child, docx.text.paragraph.Paragraph):
#             if section_child.style.base_style is not None:
#                 print("\nстиль: ", section_child.style.name, 
#                       "\nbase стиль", section_child.style.base_style.name, 
#                       "\nшрифт по base стилю: ", section_child.style.base_style.font.name, 
#                       "\nразмер шрифта по стилю: ", section_child.style.font.size.pt if section_child.style.font.size else None, 
#                       "\nразмер шрифта по base стилю: ", section_child.style.base_style.font.size.pt, 
#                       "\nвыравнивание: ", section_child.paragraph_format.alignment 
#                       if section_child.paragraph_format.alignment is not None else section_child.style.base_style.paragraph_format.alignment)
#             else:
#                 print("\nстиль: ", section_child.style.name, 
#                       "\nшрифт по стилю: ", section_child.style.font.name, 
#                       "\nразмер шрифта по стилю: ", section_child.style.font.size.pt,
#                       "\nвыравнивание: ", section_child.paragraph_format.alignment if section_child.paragraph_format.alignment is not None else section_child.style.paragraph_format.alignment)
#             for paragraph_child in section_child.iter_inner_content():
#                 if isinstance(paragraph_child, docx.text.run.Run):
#                     print("\nтекст: ", paragraph_child.text, "\nстиль: ", section_child.style.name, "\nшрифт по стилю: ", section_child.style.font.name, "\nшрифт: ", paragraph_child.font.name)

# style = document.styles["Default Paragraph Font"]
# print([style.name for style in document.styles])
# print(style.font.name)

# sections = document.sections
# for section in sections:
#     print(section.)
# count = 1
# print(f"!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!  Page №{count}  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
# for paragraph in paragraphs:
    
#     if paragraph.contains_page_break:
#         count += 1
#         print(f"!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!  Page №{count}  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
#     for run in paragraph.runs:
#         print(run.text)
# root = etree.fromstring(document.element.xml)
# sdt = root.xpath("//w:body/w:sdt", namespaces={ 'w': "http://schemas.openxmlformats.org/wordprocessingml/2006/main"})[0]
# listing = [sdt.xpath("w:sdtContent/w:p/w:r/w:t", namespaces={ 'w': "http://schemas.openxmlformats.org/wordprocessingml/2006/main"})[0].text]
# listing.extend([child.text for child in sdt.xpath("w:sdtContent/w:p/w:hyperlink/w:r/w:t", namespaces={ 'w': "http://schemas.openxmlformats.org/wordprocessingml/2006/main"})])
# for el in listing:
#     print(el)
# print("\n")


# sections = document.sections
# section_count = 1
# section_item_count = 1
# page_count = 1
# print(f"!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!  Page №{page_count}  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
# for section in sections:
#     print(f"{section_count} {type(section)}")
#     section_count += 1
    
    # for section_item in section.iter_inner_content():
    #     print(f"{section_item_count} {type(section_item)}")
    #     section_item_count += 1
    #     if isinstance(section_item, docx.text.paragraph.Paragraph):
    #         for paragraph_item in section_item.iter_inner_content():
    #             if isinstance(paragraph_item, Run):
    #                 if section_item.contains_page_break:
    #                     page_count += 1
    #                     print(f"!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!  Page №{page_count}  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    #                 if paragraph_item.text not in ["", " "]:
    #                     print(paragraph_item.text)
    #             elif isinstance(paragraph_item, Hyperlink):
    #                 if section_item.contains_page_break:
    #                     page_count += 1
    #                     print(f"!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!  Page №{page_count}  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    #                 print(paragraph_item.text)
    #             else:
    #                 print(type(paragraph_item))
    #     else:
    #         print(type(section_item))
        







# '''
# 125 = <number>
# <number> = <digit> | <digit> <number>
# 125 = <digit> | <digit> <number>
#             ↓↓↓↓↓
# recursive check_on_ors() -> "125" == <digit> | <digit> <number>
#                             "125" == <digit>               ↳ <digit> | <digit>(x2) <number>
#                             "125" == <digit> <digit>                                   ↳ <digit> | <digit>(x3) <number>
#             ↓↓↓↓↓
# 125 = <digit> <digit> <digit>
# 1 = <digit>
# 2 = <digit>
# 5 = <digit>
# [1,2,5] = [<digit>, <digit>, <digit>]
# '''




# ВВЕДЕНИЕ                                                          <-- Heading1
# 1. АНАЛИТИЧЕСКИЙ РАЗДЕЛ                                           <-- Heading1
# 1.1. Анализ предметной области                                    <-- Heading2
# 1.2. Анализ существующих решений                                  <-- Heading2
# 1.3. Анализ методов проверки корректности оформления документа    <-- Heading2
# 1.3.1. Анализ методов валидации                                   <-- Heading3
# 1.3.2. Анализ реализации методов валидации                        <-- Heading3
# 2. СПЕЦИАЛЬНЫЙ РАЗДЕЛ                                             <-- Heading1
# 2.1. Архитектура проекта                                          <-- Heading2
# 2.2. Структура объектов Word документа                            <-- Heading2
# 2.3. Структура собираемых данных                                  <-- Heading2
# 2.4. Выводы                                                       <-- Heading2
# 3. ТЕХНОЛОГИЧЕСКИЙ РАЗДЕЛ                                         <-- Heading1
# 3.1. Выбор технологических решений                                <-- Heading2
# 3.2. Разработка программного обеспечения                          <-- Heading2
# 3.2.1. Реализация сбора данных документа                          <-- Heading3
# 3.2.2. Разработка валидатора                                      <-- Heading3
# 3.2.3. Разработка интерфейса                                      <-- Heading3
# 3.3. Тестирование программного обеспечения                        <-- Heading2
# 3.4. Выводы                                                       <-- Heading2
# 4. ЭКОНОМИЧЕСКИЙ РАЗДЕЛ                                           <-- Heading1
# ЗАКЛЮЧЕНИЕ                                                        <-- Heading1
# СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ                                  <-- Heading1
# ПРИЛОЖЕНИЯ                                                        <-- Heading1