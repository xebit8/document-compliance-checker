INSTRUCTION_TEXT = """ПРАКТИЧЕСКАЯ ИНСТРУКЦИЯ ПО DOCX VALIDATOR

Эта инструкция описывает три практические задачи:
1. Как пользоваться программой для проверки документа.
2. Как писать корректные правила в форме Бэкуса–Наура для нашей системы.
3. Как правильно составлять XML-файл с требованиями к оформлению.


ЧАСТЬ 1. ИСПОЛЬЗОВАНИЕ ПРОГРАММЫ

1. Назначение программы

DOCX Validator проверяет Word-документы в формате .docx по двум независимым наборам правил:

1. XML-файл задает требования к оформлению.
   В нем описываются свойства секций, абзацев, текста, рисунков, таблиц, подписей, списка источников и других стилей.

2. BNF-файл задает требования к структуре.
   В нем описывается, как должны выглядеть заголовки, подписи к рисункам и таблицам, библиографические записи и другие текстовые элементы.

Главная идея программы: проверять не только имя стиля Word, но и фактические свойства документа. Абзац может называться в Word «Normal», «List Paragraph» или как угодно иначе, но если его свойства совпадают со стилем из XML, программа может определить его как этот XML-стиль.


2. Какие файлы нужны для проверки

Для запуска проверки нужны три файла:

1. Word-документ (.docx)
   Это проверяемый документ.
   Пример: Отчет ВКР.docx

2. XML-файл требований (.xml)
   Это файл с описанием оформления.
   Пример: diploma_styles.xml

3. BNF-файл правил (.txt)
   Это файл с грамматикой структуры документа.
   Пример: bnf.txt

XML и BNF должны быть согласованы. Если в BNF есть правило со стилевым предикатом @style:references, то в XML должен быть описан стиль References.


3. Порядок проверки через интерфейс

1. В поле «Word документ (.DOCX)» выберите проверяемый документ.
2. В поле «Шаблон оформления (.XML)» выберите XML-файл требований.
3. В поле «БНФ-файл (.TXT)» выберите файл грамматики.
4. Если нужно получить подробный технический разбор, включите «Сохранить JSON-данные».
5. Нажмите «Начать проверку».
6. Дождитесь завершения.
7. Изучите список найденных несоответствий в правой части окна.

Если окно программы было свернуто или находилось на заднем плане, после завершения проверки программа может привлечь внимание через панель задач.


4. Что делает опция «Сохранить JSON-данные»

Если включить сохранение JSON, рядом с исходным документом создаются файлы:

1. <имя_документа>.json
   Содержит промежуточное представление документа:
   - секции;
   - абзацы;
   - таблицы;
   - рисунки;
   - токены;
   - свойства абзацев;
   - свойства текстовых фрагментов.

2. <имя_документа>_mismatches.json
   Содержит список всех найденных несоответствий.

JSON нужно включать, если ошибка непонятна и требуется увидеть, какие фактические свойства извлекла программа.


5. Как читать сообщение об ошибке

Каждое сообщение обычно содержит:

1. Контекст
   Например: Секция 2, Параграф 19, Фрагмент 1.

2. Страница
   Номер страницы, вычисленный по данным DOCX.
   В сложных документах с таблицами, содержанием, разрывами страниц и плавающими объектами номер может немного отличаться от визуального номера в Word.

3. Стиль
   XML-стиль, с которым сравнивался элемент.

4. Свойство
   Например: size, font_name, alignment, first_line_indent, space_after, bold.

5. Ожидание
   Значение из XML или требование BNF.

6. Реальность
   Значение, извлеченное из документа.

7. Текст
   Фрагмент текста, к которому относится ошибка.

Пример:
Свойство = size
Ожидание = 14
Реальность = 12

Это означает, что фрагмент должен иметь размер 14 пт, но фактически программа нашла 12 пт.


6. Что проверяется

Проверяются:

1. Секции:
   - поля страницы;
   - размер страницы;
   - расстояние до колонтитулов;
   - тип начала секции;
   - параметры первой страницы;
   - параметры четных и нечетных страниц.

2. Абзацы:
   - выравнивание;
   - межстрочный интервал;
   - отступ первой строки;
   - левый и правый отступ;
   - интервалы до и после;
   - перенос перед абзацем;
   - keep_together;
   - keep_with_next;
   - widow_control.

3. Текстовые фрагменты:
   - шрифт;
   - размер;
   - цвет;
   - жирность;
   - курсив;
   - подчеркивание;
   - зачеркивание;
   - верхний и нижний индекс;
   - выделение цветом;
   - скрытый текст и другие run-свойства.

4. Рисунки:
   - наличие рисунка;
   - размеры рисунка;
   - стиль абзаца с рисунком;
   - подпись после рисунка.

5. Таблицы:
   - наличие таблицы;
   - подпись перед таблицей;
   - стиль таблицы;
   - текст после таблицы, если он описан отдельным правилом.

6. Структура:
   - заголовки;
   - обязательные заголовки;
   - подписи;
   - последовательности;
   - список использованных источников.


7. Как исправлять ошибки документа

Если ошибка связана с оформлением:

1. Найдите указанный текст в Word.
2. Проверьте свойства через интерфейс Word.
3. Исправьте шрифт, размер, интервал, отступы, выравнивание или стиль.
4. Сохраните документ.
5. Запустите проверку повторно.

Если ошибка связана с BNF:

1. Проверьте точный текст элемента.
2. Сравните его с правилом в bnf.txt.
3. Проверьте пробелы, точки, скобки, дефисы, тире, знак №.
4. Если текст допустимый, расширьте BNF-правило.

Если ошибка непонятна:

1. Включите «Сохранить JSON-данные».
2. Найдите нужный абзац в JSON.
3. Сравните фактические свойства с XML.
4. Решите, нужно исправлять документ, XML или BNF.


ЧАСТЬ 2. НАПИСАНИЕ BNF-ПРАВИЛ

1. Назначение BNF-файла

BNF-файл описывает допустимую структуру и текстовые шаблоны документа. Программа использует его как конструктор правил, а не как набор жестко зашитых проверок.

BNF отвечает на вопросы:
- как должен выглядеть заголовок;
- как должна выглядеть подпись рисунка;
- как должна выглядеть подпись таблицы;
- что должно идти после рисунка;
- что должно идти после подписи таблицы;
- как должна выглядеть библиографическая запись;
- когда нужно начинать проверку определенной области документа.


2. Базовый синтаксис

Правило записывается так:

<имя_правила> ::= правая_часть

Примеры:

<digit> ::= "0" | "1" | "2"
<number> ::= <digit> | <digit> <number>
<sep> ::= " "
<dot> ::= "."

В правой части можно использовать:

1. Литералы в кавычках:
   "Рисунок"
   "."
   "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ"

2. Нетерминалы:
   <number>
   <text_cap>
   <reference>

3. Альтернативы через вертикальную черту:
   <hyphen> ::= "-" | "–" | "—" | "−"

4. Пустую строку:
   <volume_optional> ::= "" | <volume>

5. Стилевые предикаты:
   "@style:heading1"
   "@style:references"

Комментарии можно писать после символа #. Всё после # в строке игнорируется.


3. Важные ограничения BNF в нашей системе

1. Пробел — это отдельный символ.
   Если в правиле указан <sep>, в документе должен быть ровно пробел в этом месте.

2. Разные тире — разные символы.
   "-" , "–", "—", "−" нужно учитывать явно.

3. Регистр важен.
   "Рисунок" и "рисунок" — разные литералы.

4. Если символ не включен в алфавит, правило не сработает.
   Например, если в URL появился символ #, он должен быть добавлен в <url_char>.

5. Для необязательной части нужно явно использовать пустую альтернативу.
   Пример:
   <en_number_optional> ::= "" | <en_number> <dot> <sep>


4. Соглашения нашей BNF-системы

В проекте используются соглашения в именах правил.

1. *_item
   Описывает один элемент документа вместе со стилем.

   Пример:
   <heading1_item> ::= <heading1> <style_heading1>

2. *_follow
   Описывает ожидаемую последовательность двух элементов.

   Пример:
   <figure_caption_follow> ::= <figure_paragraph_item> <figure_caption_item>

   Это означает: после рисунка должна идти подпись к рисунку.

3. style_*
   Описывает стилевой предикат.

   Пример:
   <style_heading1> ::= "@style:heading1"

4. *_scope_start_item
   Описывает начало контекстной области.

   Пример:
   <references_scope_start_item> ::= "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ" <style_heading1>

5. *_scope_content_item
   Описывает элементы, которые проверяются внутри области.

   Пример:
   <references_scope_content_item> ::= <reference_item>


5. Стилевые предикаты @style

Стилевой предикат связывает BNF-правило с XML-стилем.

Пример:

<style_heading1> ::= "@style:heading1"
<heading1_item> ::= <heading1> <style_heading1>

Это значит:
1. Текст должен соответствовать правилу <heading1>.
2. Элемент должен соответствовать XML-стилю Heading 1.

Предикат @style:... сравнивается не только с именем Word-стиля. Он также учитывает XML-стиль, найденный по фактическим свойствам.

Примеры стилевых предикатов:

<style_heading1> ::= "@style:heading1"
<style_heading2> ::= "@style:heading2"
<style_heading3> ::= "@style:heading3"
<style_figure_caption> ::= "@style:figure_caption"
<style_table_caption> ::= "@style:table_caption"
<style_figure_paragraph> ::= "@style:figure_paragraph"
<style_table> ::= "@style:table"
<style_reference> ::= "@style:references"
<style_table_aftertext> ::= "@style:table_aftertext"


6. Как писать правила для заголовков

Пример:

<h1_const> ::= "ВВЕДЕНИЕ" | "ЗАКЛЮЧЕНИЕ" | "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ"
<h1_numbered> ::= <number> <dot> <sep> <upper_text>
<heading1> ::= <h1_const> | <h1_numbered>
<heading1_item> ::= <heading1> <style_heading1>

Практический смысл:
- <h1_const> содержит обязательные заголовки первого уровня;
- если заголовок из <h1_const> отсутствует, программа выводит ошибку required_heading_missing;
- <heading1_item> требует, чтобы текст был заголовком первого уровня и имел стиль Heading 1.


7. Как писать правила для рисунков

Пример:

<figure> ::= "[FIGURE]"
<figure_caption> ::= "Рисунок" <sep> <number> <sep> <dash> <sep> <text_cap>
<figure_paragraph_item> ::= <figure> <style_figure_paragraph>
<figure_caption_item> ::= <figure_caption> <style_figure_caption>
<figure_caption_follow> ::= <figure_paragraph_item> <figure_caption_item>

Практический смысл:
- рисунок в потоке документа обозначается служебным токеном [FIGURE];
- подпись должна начинаться со слова «Рисунок»;
- после номера ожидается тире;
- после абзаца с рисунком должна идти подпись к рисунку.


8. Как писать правила для таблиц

Пример:

<table> ::= "[TABLE]"
<table_caption> ::= "Таблица" <sep> <number> <sep> <dash> <sep> <text_cap>
<table_caption_item> ::= <table_caption> <style_table_caption>
<table_item> ::= <table> <style_table>
<table_caption_follow> ::= <table_caption_item> <table_item>

Практический смысл:
- таблица обозначается токеном [TABLE];
- перед таблицей должна быть подпись;
- подпись должна иметь стиль Table Caption;
- таблица должна иметь стиль Table.

Если нужно проверять текст после таблицы:

<style_table_aftertext> ::= "@style:table_aftertext"
<table_aftertext_item> ::= <paragraph_text> <style_table_aftertext>
<table_aftertext_follow> ::= <table_item> <table_aftertext_item>


9. Как писать правила для списка источников

Библиографические записи должны проверяться только после заголовка списка источников.

Пример:

<style_reference> ::= "@style:references"
<reference_item> ::= <reference> <style_reference>
<references_scope_start_item> ::= "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ" <style_heading1>
<references_scope_content_item> ::= <reference_item>

Практический смысл:
- сначала программа ищет заголовок списка источников;
- заголовок должен иметь стиль Heading 1;
- после этого абзацы списка проверяются как References;
- текст каждой записи должен соответствовать одному из вариантов <reference>.


10. Как расширять библиографические правила

Если допустимая ссылка не проходит проверку:

1. Определите, к какому типу она относится:
   - журнальная статья;
   - конференционная статья;
   - книга;
   - электронный ресурс;
   - корпоративный автор;
   - источник без тома или номера.

2. Найдите соответствующее правило:
   <ru_journal_article>
   <en_journal_article>
   <ru_conference_article>
   <en_conference_article>
   <web_resource>

3. Добавьте альтернативу или необязательную часть.

Пример необязательного номера:

<en_number_optional> ::= "" | <en_number> <dot> <sep>

Пример корпоративного автора:

<corporate_author> ::= <ref_text_cap> <dot>
<en_author_entry> ::= <en_author> | <en_author_comma> | <corporate_author>

4. Проверьте, что нужные символы включены в алфавит:
   <ref_word_char>
   <url_char>
   <paragraph_char>


11. Контрольный список для BNF

Перед использованием BNF проверьте:

1. Все правила имеют вид <name> ::= ...
2. Все литералы заключены в двойные кавычки.
3. Все нетерминалы заключены в < >.
4. Для каждого @style есть соответствующий стиль в XML.
5. Для необязательных частей есть альтернатива "".
6. В алфавиты добавлены все нужные символы.
7. Правила *_item содержат стилевой предикат.
8. Правила *_follow описывают правильный порядок элементов.
9. Области вроде списка источников имеют *_scope_start_item и *_scope_content_item.


ЧАСТЬ 3. НАПИСАНИЕ XML-ФАЙЛА

1. Назначение XML-файла

XML-файл описывает ожидаемое оформление документа. Он отвечает на вопросы:
- какие должны быть поля страницы;
- какие свойства должен иметь обычный текст;
- как должны выглядеть заголовки;
- как должны выглядеть подписи;
- как должны выглядеть рисунки, таблицы и список источников.

Основной поддерживаемый корень:

<Properties>
    ...
</Properties>


2. Общая структура XML

Минимальная структура:

<Properties>
    <Sections>
        <Section order="1">
            <SectionProperties>
                <Property name="left_margin">3 см</Property>
                <Property name="right_margin">1 см</Property>
            </SectionProperties>
        </Section>
    </Sections>

    <Styles>
        <Style name="Normal">
            <StyleProperties>
                <Property name="font_name">Times New Roman</Property>
                <Property name="size">14.0</Property>
            </StyleProperties>
        </Style>
    </Styles>
</Properties>


3. Секции

Секции описываются в блоке <Sections>.

Пример:

<Sections>
    <Section order="1">
        <SectionProperties>
            <Property name="start_type">NEW_PAGE</Property>
            <Property name="left_margin">3 см</Property>
            <Property name="right_margin">1 см</Property>
            <Property name="top_margin">2 см</Property>
            <Property name="bottom_margin">2 см</Property>
            <Property name="header_distance">36.0</Property>
            <Property name="footer_distance">36.0</Property>
            <Property name="page_height">29.7 см</Property>
            <Property name="page_width">21 см</Property>
            <Property name="different_first_page_header_footer">True</Property>
            <Property name="odd_and_even_pages_header_footer">False</Property>
        </SectionProperties>
    </Section>
</Sections>

Часто используемые свойства секции:
- start_type;
- left_margin;
- right_margin;
- top_margin;
- bottom_margin;
- header_distance;
- footer_distance;
- page_height;
- page_width;
- different_first_page_header_footer;
- odd_and_even_pages_header_footer.


4. Стили

Стили описываются внутри <Styles>.

Пример:

<Style name="Normal">
    <StyleProperties>
        <Property name="alignment">JUSTIFY</Property>
        <Property name="line_spacing">1.5</Property>
        <Property name="first_line_indent">1.25 см</Property>
        <Property name="space_before">0 пт</Property>
        <Property name="space_after">0 пт</Property>
        <Property name="size">14.0</Property>
        <Property name="font_name">Times New Roman</Property>
        <Property name="color">000000</Property>
        <Property name="bold">False</Property>
        <Property name="italic">False</Property>
    </StyleProperties>
</Style>

В одном <StyleProperties> можно указывать и свойства абзаца, и свойства текста. Валидатор сам сравнит нужные свойства на нужном уровне.


5. Основные свойства абзаца

Поддерживаемые свойства абзаца:

- alignment
- line_spacing
- first_line_indent
- left_indent
- right_indent
- page_break_before
- space_before
- space_after
- keep_together
- keep_with_next
- widow_control
- width
- height

Примеры значений:

<Property name="alignment">JUSTIFY</Property>
<Property name="alignment">CENTER</Property>
<Property name="line_spacing">1.5</Property>
<Property name="first_line_indent">1.25 см</Property>
<Property name="space_after">10 пт</Property>


6. Основные свойства текста

Поддерживаемые свойства фрагментов текста:

- size
- font_name
- color
- bold
- strike
- double_strike
- underline
- italic
- subscript
- superscript
- highlight_color
- all_caps
- hidden
- emboss
- complex_script
- math
- imprint
- outline

Примеры:

<Property name="font_name">Times New Roman</Property>
<Property name="size">14.0</Property>
<Property name="color">000000</Property>
<Property name="bold">True</Property>
<Property name="italic">False</Property>


7. Единицы измерения

Можно использовать:

- пт
- см
- мм

Примеры:

<Property name="first_line_indent">1.25 см</Property>
<Property name="space_before">10 пт</Property>
<Property name="width">10-17 см</Property>

Если единица не указана, значение сравнивается как число в той единице, в которой свойство извлекается программой. Для читаемости лучше явно указывать единицы там, где это возможно.


8. Диапазоны

Для некоторых числовых свойств можно указывать диапазон:

<Property name="width">10-17 см</Property>
<Property name="height">3-20 см</Property>

Диапазон означает, что значение должно попасть внутрь включительно.

Важно: диапазон должен быть записан от меньшего к большему.
Правильно: 10-17 см
Неправильно: 17-10 см


9. Стиль рисунка

Пример:

<Style name="Figure Paragraph">
    <StyleProperties>
        <Property name="alignment">CENTER</Property>
        <Property name="first_line_indent">0 см</Property>
        <Property name="space_before">10 пт</Property>
        <Property name="space_after">0 пт</Property>
        <Property name="keep_with_next">True</Property>
        <Property name="width">10-17 см</Property>
        <Property name="height">3-20 см</Property>
    </StyleProperties>
</Style>

Такой стиль используется для абзаца, в котором находится рисунок. Сам рисунок в BNF обозначается токеном [FIGURE].


10. Стиль подписи рисунка

Пример:

<Style name="Figure Caption">
    <StyleProperties>
        <Property name="alignment">CENTER</Property>
        <Property name="line_spacing">1.5</Property>
        <Property name="first_line_indent">0 см</Property>
        <Property name="space_before">0 пт</Property>
        <Property name="space_after">10 пт</Property>
        <Property name="size">14.0</Property>
        <Property name="font_name">Times New Roman</Property>
        <Property name="color">000000</Property>
    </StyleProperties>
</Style>


11. Стиль подписи таблицы и таблицы

Пример подписи:

<Style name="Table Caption">
    <StyleProperties>
        <Property name="alignment">LEFT</Property>
        <Property name="line_spacing">1.5</Property>
        <Property name="space_before">10 пт</Property>
        <Property name="space_after">0 пт</Property>
        <Property name="keep_with_next">True</Property>
        <Property name="size">14.0</Property>
        <Property name="font_name">Times New Roman</Property>
    </StyleProperties>
</Style>

Пример таблицы:

<Style name="Table">
    <StyleProperties>
        <Property name="style">Table</Property>
    </StyleProperties>
</Style>


12. Стиль текста после таблицы

Если после таблицы обычный текст должен отличаться от Normal, создайте отдельный стиль:

<Style name="Table Aftertext">
    <StyleProperties>
        <Property name="alignment">JUSTIFY</Property>
        <Property name="line_spacing">1.5</Property>
        <Property name="first_line_indent">1.25 см</Property>
        <Property name="space_before">10 пт</Property>
        <Property name="space_after">0 пт</Property>
        <Property name="size">14.0</Property>
        <Property name="font_name">Times New Roman</Property>
    </StyleProperties>
</Style>

В BNF этому стилю должен соответствовать предикат:
@style:table_aftertext


13. Стиль списка источников

Пример:

<Style name="References">
    <StyleProperties>
        <Property name="alignment">JUSTIFY</Property>
        <Property name="line_spacing">1.5</Property>
        <Property name="first_line_indent">-0.75 см</Property>
        <Property name="left_indent">1.25 см</Property>
        <Property name="space_before">0 пт</Property>
        <Property name="space_after">0 пт</Property>
        <Property name="size">14.0</Property>
        <Property name="font_name">Times New Roman</Property>
        <Property name="color">000000</Property>
    </StyleProperties>
</Style>

Этот стиль должен быть согласован с BNF:

<style_reference> ::= "@style:references"
<reference_item> ::= <reference> <style_reference>


14. Как выбрать, какие свойства указывать в XML

Указывайте только те свойства, которые действительно нужно проверять.

Если свойство указано в XML, валидатор будет требовать совпадение.
Если свойство не указано, оно не будет проверяться для данного стиля.

Например, если не нужно проверять all_caps, не добавляйте:

<Property name="all_caps">False</Property>

Это особенно важно для свойств, которые Word может наследовать сложно или хранить неочевидно.


15. Контрольный список для XML

Перед использованием XML проверьте:

1. Корневой тег — <Properties>.
2. Есть блок <Styles>.
3. Каждый стиль имеет name.
4. Свойства находятся внутри <StyleProperties>.
5. Имена свойств написаны точно так, как ожидает программа.
6. Логические значения записаны как True или False.
7. Для размеров указаны понятные единицы: см, мм или пт.
8. Стили, используемые в BNF через @style, существуют в XML.
9. Не указаны лишние свойства, которые не нужно проверять.
10. Для специальных контекстов созданы отдельные стили: References, Table Aftertext, Figure Paragraph, Table Caption.


ЧАСТЬ 4. ОБЩИЙ РАБОЧИЙ ПРОЦЕСС

Рекомендуемый порядок настройки проверки:

1. Сначала настройте XML для базовых стилей:
   - Normal;
   - Heading 1;
   - Heading 2;
   - Heading 3.

2. Запустите проверку на простом документе.

3. Добавьте стили для рисунков и таблиц:
   - Figure Paragraph;
   - Figure Caption;
   - Table Caption;
   - Table.

4. Добавьте BNF-правила для заголовков, рисунков и таблиц.

5. Добавьте стиль References и библиографические правила.

6. Включите JSON-вывод и проверьте, какие фактические свойства извлекаются.

7. Если валидатор ошибается из-за слишком строгого XML, уберите лишнее свойство из XML.

8. Если валидатор не принимает допустимый текст, расширьте BNF.

9. Если документ реально оформлен неверно, исправьте сам DOCX.

Главное правило: XML отвечает за оформление, BNF отвечает за структуру и текстовые шаблоны. Не пытайтесь проверять оформление через BNF, а структуру — через XML.
"""
