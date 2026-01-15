import os
from datetime import datetime
import traceback
from PyQt5.QtWidgets import QMessageBox, QFileDialog
from PyQt5.QtCore import QObject, pyqtSignal


class ExportManager(QObject):
    export_finished = pyqtSignal(str, bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)

    def export_data(self, employees, export_type='excel'):
        try:
            if not employees:
                self.export_finished.emit('', False, "Нет данных для экспорта")
                return

            if export_type == 'excel':
                self._export_to_excel_fixed(employees)
            elif export_type == 'pdf':
                self._export_to_pdf_with_russian(employees)
            elif export_type == 'word':
                self._export_to_word_safe(employees)
            else:
                self.export_finished.emit('', False, f"Неизвестный формат экспорта: {export_type}")

        except Exception as e:
            error_msg = f"Ошибка экспорта: {str(e)}\n\n{traceback.format_exc()}"
            self.export_finished.emit('', False, error_msg)

    def import_from_excel(self):
        try:
            import openpyxl

            file_name, _ = QFileDialog.getOpenFileName(
                None,
                "Импорт из Excel",
                "",
                "Excel Files (*.xlsx *.xls);;All Files (*)"
            )

            if not file_name:
                return [], "Импорт отменен"

            if not os.path.exists(file_name):
                return [], f"Файл не найден: {file_name}"

            file_ext = os.path.splitext(file_name)[1].lower()

            if file_ext == '.xlsx':
                return self._import_from_xlsx(file_name)
            elif file_ext == '.xls':
                return self._import_from_xls(file_name)
            else:
                return [], f"Неподдерживаемый формат файла: {file_ext}"

        except ImportError:
            return [], "Для импорта из Excel требуется библиотека openpyxl"
        except Exception as e:
            error_msg = f"Ошибка импорта: {str(e)}\n\n{traceback.format_exc()}"
            return [], error_msg

    def _import_from_xlsx(self, file_name):
        try:
            import openpyxl
            from models import Employee

            wb = openpyxl.load_workbook(file_name, data_only=True)
            sheet = wb.active

            employees = []
            errors = []

            headers = {}
            for col in range(1, sheet.max_column + 1):
                cell_value = sheet.cell(row=1, column=col).value
                if cell_value:
                    headers[cell_value] = col

            print(f"Найдены заголовки: {headers}")

            required_fields = ['ФИО']
            for field in required_fields:
                if field not in headers:
                    errors.append(f"Отсутствует обязательная колонка: '{field}'")

            if errors:
                return [], "Ошибка структуры файла:\n" + "\n".join(errors)

            for row in range(2, sheet.max_row + 1):
                try:
                    employee = Employee()

                    if 'ФИО' in headers:
                        employee.full_name = str(sheet.cell(row=row, column=headers['ФИО']).value or "").strip()

                    if 'Институт' in headers:
                        institute = sheet.cell(row=row, column=headers['Институт']).value
                        employee.institute = str(institute).strip() if institute else ""

                    if 'Группа' in headers:
                        group = sheet.cell(row=row, column=headers['Группа']).value
                        employee.group = str(group).strip() if group else ""

                    if 'Год вступления' in headers:
                        year = sheet.cell(row=row, column=headers['Год вступления']).value
                        if year:
                            try:
                                employee.join_year = int(year)
                            except:
                                employee.join_year = 0

                    if 'Места работы' in headers:
                        workplaces = sheet.cell(row=row, column=headers['Места работы']).value
                        if workplaces:
                            employee.workplaces = [w.strip() for w in str(workplaces).split(',') if w.strip()]

                    if 'Должности' in headers:
                        positions = sheet.cell(row=row, column=headers['Должности']).value
                        if positions:
                            employee.positions = [p.strip() for p in str(positions).split(',') if p.strip()]

                    if 'Комитеты' in headers:
                        committees = sheet.cell(row=row, column=headers['Комитеты']).value
                        if committees:
                            employee.committees = [c.strip() for c in str(committees).split(',') if c.strip()]

                    if 'Достижения' in headers:
                        achievements = sheet.cell(row=row, column=headers['Достижения']).value
                        if achievements:
                            employee.achievements = [a.strip() for a in str(achievements).split(',') if a.strip()]

                    if employee.full_name:
                        employees.append(employee)
                    else:
                        errors.append(f"Строка {row}: Отсутствует ФИО")

                except Exception as e:
                    errors.append(f"Строка {row}: Ошибка обработки - {str(e)}")

            message = f"Успешно импортировано: {len(employees)} записей"
            if errors:
                message += f"\nОшибки ({len(errors)}):\n" + "\n".join(errors[:10])

            return employees, message

        except Exception as e:
            return [], f"Ошибка чтения файла XLSX: {str(e)}"

    def _import_from_xls(self, file_name):
        try:
            import xlrd
            from models import Employee

            wb = xlrd.open_workbook(file_name)
            sheet = wb.sheet_by_index(0)

            employees = []
            errors = []

            headers = {}
            for col in range(sheet.ncols):
                cell_value = sheet.cell_value(0, col)
                if cell_value:
                    headers[str(cell_value).strip()] = col

            required_fields = ['ФИО']
            for field in required_fields:
                if field not in headers:
                    errors.append(f"Отсутствует обязательная колонка: '{field}'")

            if errors:
                return [], "Ошибка структуры файла:\n" + "\n".join(errors)

            for row in range(1, sheet.nrows):
                try:
                    employee = Employee()

                    if 'ФИО' in headers:
                        employee.full_name = str(sheet.cell_value(row, headers['ФИО'])).strip()

                    if 'Институт' in headers:
                        institute = sheet.cell_value(row, headers['Институт'])
                        employee.institute = str(institute).strip() if institute else ""

                    if 'Группа' in headers:
                        group = sheet.cell_value(row, headers['Группа'])
                        employee.group = str(group).strip() if group else ""

                    if 'Год вступления' in headers:
                        year = sheet.cell_value(row, headers['Год вступления'])
                        if year:
                            try:
                                employee.join_year = int(year)
                            except:
                                employee.join_year = 0

                    if 'Места работы' in headers:
                        workplaces = sheet.cell_value(row, headers['Места работы'])
                        if workplaces:
                            employee.workplaces = [w.strip() for w in str(workplaces).split(',') if w.strip()]

                    if 'Должности' in headers:
                        positions = sheet.cell_value(row, headers['Должности'])
                        if positions:
                            employee.positions = [p.strip() for p in str(positions).split(',') if p.strip()]

                    if 'Комитеты' in headers:
                        committees = sheet.cell_value(row, headers['Комитеты'])
                        if committees:
                            employee.committees = [c.strip() for c in str(committees).split(',') if c.strip()]

                    if 'Достижения' in headers:
                        achievements = sheet.cell_value(row, headers['Достижения'])
                        if achievements:
                            employee.achievements = [a.strip() for a in str(achievements).split(',') if a.strip()]

                    if employee.full_name:
                        employees.append(employee)
                    else:
                        errors.append(f"Строка {row + 1}: Отсутствует ФИО")

                except Exception as e:
                    errors.append(f"Строка {row + 1}: Ошибка обработки - {str(e)}")

            message = f"Успешно импортировано: {len(employees)} записей"
            if errors:
                message += f"\nОшибки ({len(errors)}):\n" + "\n".join(errors[:10])

            return employees, message

        except ImportError:
            return [], "Для импорта XLS файлов требуется библиотека xlrd"
        except Exception as e:
            return [], f"Ошибка чтения файла XLS: {str(e)}"

    def _export_to_excel_fixed(self, employees):
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
            from openpyxl.utils import get_column_letter

            file_name, _ = QFileDialog.getSaveFileName(
                None,
                "Экспорт в Excel",
                f"Активисты_ППОС_ТОГУ_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)"
            )

            if not file_name:
                self.export_finished.emit('', True, "Экспорт отменен")
                return

            if not file_name.endswith('.xlsx'):
                file_name += '.xlsx'

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Активисты ППОС ТОГУ"

            headers = [
                "№", "ФИО", "Институт", "Группа", "Год вступления",
                "Места работы", "Должности", "Комитеты", "Достижения"
            ]

            header_font = Font(bold=True, size=11, color="FFFFFF")
            header_fill = PatternFill(start_color="4A9FF5", end_color="4A9FF5", fill_type="solid")
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )

            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center', vertical='center')
                cell.border = border

            for row, employee in enumerate(employees, 2):
                ws.cell(row=row, column=1, value=row - 1).border = border
                ws.cell(row=row, column=1).alignment = Alignment(horizontal='center')
                ws.cell(row=row, column=2, value=employee.full_name).border = border
                ws.cell(row=row, column=3, value=employee.institute or "").border = border
                ws.cell(row=row, column=4, value=employee.group or "").border = border

                year_value = employee.join_year if employee.join_year else ""
                ws.cell(row=row, column=5, value=year_value).border = border
                ws.cell(row=row, column=5).alignment = Alignment(horizontal='center')

                workplaces_value = ', '.join(employee.workplaces) if employee.workplaces else ""
                ws.cell(row=row, column=6, value=workplaces_value).border = border

                positions_value = ', '.join(employee.positions) if employee.positions else ""
                ws.cell(row=row, column=7, value=positions_value).border = border

                committees_value = ', '.join(employee.committees) if employee.committees else ""
                ws.cell(row=row, column=8, value=committees_value).border = border

                achievements_value = ', '.join(employee.achievements) if employee.achievements else ""
                ws.cell(row=row, column=9, value=achievements_value).border = border

            for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                for cell in row:
                    if cell.column_letter in ['F', 'G', 'H', 'I']:
                        cell.alignment = Alignment(wrap_text=True, vertical='top')

            for column in ws.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)

                for cell in column:
                    try:
                        if cell.value:
                            if cell.alignment.wrap_text:
                                lines = str(cell.value).split('\n')
                                cell_length = max(len(line) for line in lines)
                            else:
                                cell_length = len(str(cell.value))

                            cell_text = str(cell.value)
                            russian_chars = sum(1 for c in cell_text if ord(c) > 127)
                            cell_length += russian_chars * 0.3

                            if cell.font and cell.font.bold:
                                cell_length *= 1.1

                            if cell_length > max_length:
                                max_length = cell_length
                    except:
                        pass

                if max_length > 0:
                    adjusted_width = min(max_length + 2, 100)
                    adjusted_width = max(10, min(adjusted_width, 80))
                else:
                    adjusted_width = 15

                ws.column_dimensions[column_letter].width = adjusted_width

            wide_columns = {
                'B': ('ФИО', 25),
                'F': ('Места работы', 40),
                'G': ('Должности', 40),
                'H': ('Комитеты', 30),
                'I': ('Достижения', 40)
            }

            for col_letter, (description, width) in wide_columns.items():
                if col_letter in ws.column_dimensions:
                    ws.column_dimensions[col_letter].width = width

            ws.freeze_panes = ws['A2']

            for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                for cell in row:
                    if cell.column_letter in ['F', 'G', 'H', 'I'] and cell.value:
                        cell_text = str(cell.value)
                        line_count = cell_text.count('\n') + 1
                        if line_count > 1:
                            ws.row_dimensions[cell.row].height = max(
                                ws.row_dimensions[cell.row].height or 15,
                                15 * line_count
                            )

            info_row = ws.max_row + 2

            ws.cell(row=info_row, column=1, value="Дата формирования:").font = Font(bold=True)
            ws.cell(row=info_row, column=2, value=datetime.now().strftime('%d.%m.%Y %H:%M'))

            ws.cell(row=info_row + 1, column=1, value="Количество записей:").font = Font(bold=True)
            ws.cell(row=info_row + 1, column=2, value=len(employees))

            ws.cell(row=info_row + 2, column=1, value="Имя файла:").font = Font(bold=True)
            ws.cell(row=info_row + 2, column=2, value=os.path.basename(file_name))

            wb.save(file_name)

            self.export_finished.emit(
                file_name,
                True,
                f"Данные успешно экспортированы в Excel:\n"
                f"Файл: {os.path.basename(file_name)}\n"
                f"Записей: {len(employees)}\n"
                f"Ширина столбцов настроена автоматически"
            )

        except ImportError:
            self.export_finished.emit('', False, "Для экспорта в Excel требуется библиотека openpyxl")
        except Exception as e:
            self.export_finished.emit('', False, f"Ошибка экспорта в Excel: {str(e)}\n{traceback.format_exc()}")

    def _export_to_pdf_with_russian(self, employees):
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            file_name, _ = QFileDialog.getSaveFileName(
                None,
                "Экспорт в PDF",
                f"Активисты_ППОС_ТОГУ_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                "PDF Files (*.pdf);;All Files (*)"
            )

            if not file_name:
                self.export_finished.emit('', True, "Экспорт отменен")
                return

            if not file_name.endswith('.pdf'):
                file_name += '.pdf'

            font_name = self._register_russian_font_for_pdf()

            doc = SimpleDocTemplate(
                file_name,
                pagesize=A4,
                rightMargin=15 * mm,
                leftMargin=15 * mm,
                topMargin=15 * mm,
                bottomMargin=15 * mm
            )

            story = []
            styles = getSampleStyleSheet()

            russian_style = ParagraphStyle(
                'RussianStyle',
                parent=styles['Normal'],
                fontName=font_name,
                fontSize=10,
                leading=12
            )

            title_style = ParagraphStyle(
                'TitleStyle',
                parent=styles['Heading1'],
                fontName=font_name,
                fontSize=16,
                spaceAfter=12,
                alignment=1,
                textColor=colors.black
            )

            subtitle_style = ParagraphStyle(
                'SubtitleStyle',
                parent=styles['Normal'],
                fontName=font_name,
                fontSize=10,
                spaceAfter=20,
                alignment=1,
                textColor=colors.gray
            )

            table_header_style = ParagraphStyle(
                'TableHeaderStyle',
                parent=styles['Normal'],
                fontName=font_name,
                fontSize=9,
                textColor=colors.white,
                alignment=1,
                leading=10
            )

            table_data_style = ParagraphStyle(
                'TableDataStyle',
                parent=styles['Normal'],
                fontName=font_name,
                fontSize=9,
                leading=10,
                alignment=0
            )

            title = Paragraph("Активисты ППОС ТОГУ", title_style)
            story.append(title)

            subtitle_text = f"Сформировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}<br/>"
            subtitle_text += f"Количество записей: {len(employees)}"
            subtitle = Paragraph(subtitle_text, subtitle_style)
            story.append(subtitle)

            story.append(Spacer(1, 10 * mm))

            if employees:
                table_data = []

                headers = [
                    Paragraph("№", table_header_style),
                    Paragraph("ФИО", table_header_style),
                    Paragraph("Институт", table_header_style),
                    Paragraph("Группа", table_header_style),
                    Paragraph("Год", table_header_style)
                ]
                table_data.append(headers)

                for i, employee in enumerate(employees, 1):
                    row = [
                        Paragraph(str(i), table_data_style),
                        Paragraph(employee.full_name or "-", table_data_style),
                        Paragraph(employee.institute or "-", table_data_style),
                        Paragraph(employee.group or "-", table_data_style),
                        Paragraph(str(employee.join_year) if employee.join_year else "-", table_data_style)
                    ]
                    table_data.append(row)

                col_widths = [15 * mm, 70 * mm, 50 * mm, 35 * mm, 20 * mm]

                table = Table(table_data, colWidths=col_widths, repeatRows=1)

                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A9FF5')),
                    ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                    ('ALIGN', (4, 0), (4, -1), 'CENTER'),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('LEFTPADDING', (0, 0), (-1, -1), 6),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ]))

                story.append(table)
                story.append(Spacer(1, 15 * mm))

                details_title = Paragraph("Подробная информация", ParagraphStyle(
                    'DetailsTitle',
                    parent=styles['Heading2'],
                    fontName=font_name,
                    fontSize=12,
                    spaceAfter=8,
                    textColor=colors.black
                ))
                story.append(details_title)

                story.append(Spacer(1, 5 * mm))

                for i, employee in enumerate(employees, 1):
                    emp_info = []

                    emp_header = Paragraph(
                        f"{i}. {employee.full_name}",
                        ParagraphStyle(
                            'EmpHeader',
                            parent=styles['Heading3'],
                            fontName=font_name,
                            fontSize=11,
                            spaceAfter=5,
                            textColor=colors.HexColor('#2C3E50')
                        )
                    )
                    emp_info.append(emp_header)

                    details_text = ""

                    if employee.institute and employee.institute != "-":
                        details_text += f"<b>Институт:</b> {employee.institute}<br/>"

                    if employee.group and employee.group != "-":
                        details_text += f"<b>Группа:</b> {employee.group}<br/>"

                    if employee.join_year:
                        details_text += f"<b>Год вступления:</b> {employee.join_year}<br/>"

                    if employee.workplaces:
                        details_text += f"<b>Места работы:</b> {', '.join(employee.workplaces)}<br/>"

                    if employee.positions:
                        details_text += f"<b>Должности:</b> {', '.join(employee.positions)}<br/>"

                    if employee.committees:
                        details_text += f"<b>Комитеты:</b> {', '.join(employee.committees)}<br/>"

                    if employee.achievements:
                        details_text += f"<b>Достижения:</b> {', '.join(employee.achievements)}<br/>"

                    if details_text:
                        emp_info.append(Paragraph(details_text, russian_style))

                    emp_info.append(Spacer(1, 8 * mm))

                    for item in emp_info:
                        story.append(item)

            else:
                no_data = Paragraph("Нет данных для отображения", russian_style)
                story.append(no_data)

            story.append(Spacer(1, 10 * mm))
            footer = Paragraph(
                f"<i>Документ сформирован автоматически. Всего записей: {len(employees)}</i>",
                ParagraphStyle(
                    'FooterStyle',
                    parent=styles['Normal'],
                    fontName=font_name,
                    fontSize=8,
                    alignment=1,
                    textColor=colors.gray
                )
            )
            story.append(footer)

            doc.build(story)
            self.export_finished.emit(file_name, True, f"Данные успешно экспортированы в PDF:\n{file_name}")

        except ImportError:
            self.export_finished.emit('', False, "Для экспорта в PDF требуется библиотека reportlab")
        except Exception as e:
            error_details = f"Ошибка экспорта в PDF: {str(e)}\n{traceback.format_exc()}"
            self.export_finished.emit('', False, error_details)

    def _register_russian_font_for_pdf(self):
        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            import os

            font_paths = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/times.ttf",
                "C:/Windows/Fonts/tahoma.ttf",
                "C:/Windows/Fonts/verdana.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "C:/WINNT/Fonts/arial.ttf",
                "C:/WINNT/Fonts/times.ttf",
                "/usr/share/fonts/truetype/msttcorefonts/arial.ttf",
                "/usr/share/fonts/truetype/msttcorefonts/times.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ]

            for font_path in font_paths:
                if os.path.exists(font_path):
                    try:
                        font_filename = os.path.basename(font_path)
                        font_name = os.path.splitext(font_filename)[0]
                        font_name = font_name.replace('.ttf', '').replace('.TTF', '')
                        font_name = font_name.capitalize()

                        pdfmetrics.registerFont(TTFont(font_name, font_path))

                        bold_path = font_path.replace('.ttf', 'bd.ttf').replace('.TTF', 'bd.TTF')
                        if os.path.exists(bold_path):
                            bold_name = font_name + "Bold"
                            pdfmetrics.registerFont(TTFont(bold_name, bold_path))

                        italic_path = font_path.replace('.ttf', 'i.ttf').replace('.TTF', 'i.TTF')
                        if os.path.exists(italic_path):
                            italic_name = font_name + "Italic"
                            pdfmetrics.registerFont(TTFont(italic_name, italic_path))

                        return font_name

                    except Exception as font_error:
                        continue

            try:
                dejavu_paths = [
                    "C:/Windows/Fonts/DejaVuSans.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                    "./DejaVuSans.ttf"
                ]

                for dejavu_path in dejavu_paths:
                    if os.path.exists(dejavu_path):
                        pdfmetrics.registerFont(TTFont("DejaVu", dejavu_path))
                        return "DejaVu"
            except:
                pass

            try:
                from reportlab.pdfbase.cidfonts import UnicodeCIDFont
                pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
                return "STSong-Light"
            except:
                pass

            return "Helvetica"

        except Exception as e:
            return "Helvetica"

    def _export_to_word_safe(self, employees):
        try:
            from docx import Document
            from docx.shared import Pt, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.enum.table import WD_TABLE_ALIGNMENT

            file_name, _ = QFileDialog.getSaveFileName(
                None,
                "Экспорт в Word",
                f"Активисты_ППОС_ТОГУ_{datetime.now().strftime('%Y%m%d_%H%M')}.docx",
                "Word Files (*.docx);;All Files (*)"
            )

            if not file_name:
                self.export_finished.emit('', True, "Экспорт отменен")
                return

            if not file_name.endswith('.docx'):
                file_name += '.docx'

            doc = Document()

            style = doc.styles['Normal']
            font = style.font
            font.name = 'Times New Roman'
            font.size = Pt(12)

            title = doc.add_paragraph('Активисты ППОС ТОГУ')
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            title.runs[0].font.size = Pt(16)
            title.runs[0].font.bold = True

            subtitle = doc.add_paragraph()
            subtitle_run = subtitle.add_run(f"Сформировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
            subtitle_run.italic = True
            subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

            count_para = doc.add_paragraph(f"Всего записей: {len(employees)}")
            count_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

            doc.add_paragraph()

            if employees:
                table = doc.add_table(rows=1, cols=5)
                table.alignment = WD_TABLE_ALIGNMENT.CENTER
                table.style = 'Table Grid'

                headers = table.rows[0].cells
                header_texts = ["№", "ФИО", "Институт", "Группа", "Год"]

                for i, text in enumerate(header_texts):
                    headers[i].text = text
                    para = headers[i].paragraphs[0]
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = para.runs[0]
                    run.font.bold = True
                    run.font.size = Pt(11)
                    run.font.color.rgb = RGBColor(255, 255, 255)

                for idx, employee in enumerate(employees, 1):
                    row_cells = table.add_row().cells

                    row_cells[0].text = str(idx)
                    row_cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    row_cells[1].text = employee.full_name or "-"
                    row_cells[2].text = employee.institute or "-"
                    row_cells[3].text = employee.group or "-"
                    row_cells[4].text = str(employee.join_year) if employee.join_year else "-"
                    row_cells[4].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

                doc.add_paragraph()

                heading = doc.add_paragraph("Подробная информация")
                heading.runs[0].font.size = Pt(14)
                heading.runs[0].font.bold = True

                for i, employee in enumerate(employees, 1):
                    emp_heading = doc.add_paragraph(f"{i}. {employee.full_name}")
                    emp_heading.runs[0].font.size = Pt(12)
                    emp_heading.runs[0].font.bold = True

                    details = []

                    if employee.institute and employee.institute != "-":
                        details.append(f"Институт: {employee.institute}")

                    if employee.group and employee.group != "-":
                        details.append(f"Группа: {employee.group}")

                    if employee.join_year:
                        details.append(f"Год вступления: {employee.join_year}")

                    if employee.workplaces:
                        details.append(f"Места работы: {', '.join(employee.workplaces)}")

                    if employee.positions:
                        details.append(f"Должности: {', '.join(employee.positions)}")

                    if employee.committees:
                        details.append(f"Комитеты: {', '.join(employee.committees)}")

                    if employee.achievements:
                        details.append(f"Достижения: {', '.join(employee.achievements)}")

                    for detail in details:
                        detail_para = doc.add_paragraph(detail)
                        detail_para.style = doc.styles['List Bullet']

                    doc.add_paragraph()

            doc.save(file_name)
            self.export_finished.emit(file_name, True, f"Данные успешно экспортированы в Word:\n{file_name}")

        except ImportError:
            self.export_finished.emit('', False, "Для экспорта в Word требуется библиотека python-docx")
        except Exception as e:
            error_details = f"Ошибка экспорта в Word: {str(e)}"
            self.export_finished.emit('', False, error_details)