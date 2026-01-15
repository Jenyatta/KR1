import sys
import os
import traceback
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QListWidget, QListWidgetItem,
                             QComboBox, QCheckBox, QMessageBox, QFileDialog, QGroupBox,
                             QTabWidget, QScrollArea, QSizePolicy, QDialog, QListView,
                             QMenu, QAction)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt5.QtGui import QIcon
from database import DatabaseManager
from models import Employee
from export_manager import ExportManager

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class MultiSelectComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setView(QListView())
        self.view().pressed.connect(self.handleItemPressed)
        self.setModel(self.model())
        self._selected_items = set()
        self.setStyleSheet("""
            QComboBox {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 5px;
                color: black;
                min-width: 150px;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)

    def handleItemPressed(self, index):
        item = self.model().itemFromIndex(index)
        if item.text() in self._selected_items:
            self._selected_items.remove(item.text())
            item.setCheckState(Qt.Unchecked)
        else:
            self._selected_items.add(item.text())
            item.setCheckState(Qt.Checked)
        self.updateText()

    def updateText(self):
        if not self._selected_items:
            self.setCurrentText("Не выбрано")
        else:
            self.setCurrentText(", ".join(self._selected_items))

    def addItems(self, items):
        super().addItems(items)
        for i in range(self.count()):
            self.model().item(i).setCheckState(Qt.Unchecked)

    def selectedItems(self):
        return list(self._selected_items)

    def clearSelection(self):
        for i in range(self.count()):
            self.model().item(i).setCheckState(Qt.Unchecked)
        self._selected_items = set()
        self.updateText()

class EmployeeEditWindow(QDialog):
    accepted_signal = pyqtSignal(Employee)

    def __init__(self, parent, workplaces, positions_map, committees, achievements, employee=None):
        super().__init__(parent)
        self.setWindowTitle("Редактирование активиста" if employee else "Новый активист")
        self.setWindowIcon(parent.windowIcon())

        self.employee = employee if employee else Employee()
        self.workplaces = workplaces
        self.positions_map = positions_map
        self.committees = committees
        self.achievements = achievements

        self.init_ui()
        self.setup_connections()

        if employee:
            self.update_ui_from_employee()

        self.update_positions_list()

    def init_ui(self):
        self.setMinimumSize(600, 800)
        layout = QVBoxLayout(self)

        self.field_fio = QLineEdit()
        self.field_institute = QLineEdit()
        self.field_group = QLineEdit()
        self.field_join_year = QLineEdit()

        fields = [
            ("ФИО", self.field_fio),
            ("Институт", self.field_institute),
            ("Группа", self.field_group),
            ("Год вступления", self.field_join_year)
        ]

        for name, field in fields:
            group = QGroupBox(name)
            group_layout = QVBoxLayout()
            group_layout.addWidget(field)
            group.setLayout(group_layout)
            layout.addWidget(group)

        self.workplaces_scroll = QScrollArea()
        self.workplaces_widget = QWidget()
        self.workplaces_layout = QVBoxLayout(self.workplaces_widget)

        self.workplace_checkboxes = []
        for workplace in sorted(self.workplaces):
            cb = QCheckBox(workplace)
            self.workplace_checkboxes.append(cb)
            self.workplaces_layout.addWidget(cb)

        self.workplaces_scroll.setWidget(self.workplaces_widget)
        self.workplaces_scroll.setWidgetResizable(True)

        workplaces_group = QGroupBox("Места работы")
        workplaces_group_layout = QVBoxLayout()
        workplaces_group_layout.addWidget(self.workplaces_scroll)
        workplaces_group.setLayout(workplaces_group_layout)
        layout.addWidget(workplaces_group)

        self.positions_scroll = QScrollArea()
        self.positions_widget = QWidget()
        self.positions_layout = QVBoxLayout(self.positions_widget)

        self.position_checkboxes = []

        self.positions_scroll.setWidget(self.positions_widget)
        self.positions_scroll.setWidgetResizable(True)

        positions_group = QGroupBox("Должности")
        positions_group_layout = QVBoxLayout()
        positions_group_layout.addWidget(self.positions_scroll)
        positions_group.setLayout(positions_group_layout)
        layout.addWidget(positions_group)

        self.committees_group = QGroupBox("Членство в комитетах")
        self.committees_layout = QVBoxLayout()
        self.committee_checkboxes = []
        for committee in sorted(self.committees):
            cb = QCheckBox(committee)
            self.committee_checkboxes.append(cb)
            self.committees_layout.addWidget(cb)
        self.committees_group.setLayout(self.committees_layout)
        layout.addWidget(self.committees_group)

        self.achievements_group = QGroupBox("Достижения")
        self.achievements_layout = QVBoxLayout()
        self.achievement_checkboxes = []
        for achievement in sorted(self.achievements):
            cb = QCheckBox(achievement)
            self.achievement_checkboxes.append(cb)
            self.achievements_layout.addWidget(cb)
        self.achievements_group.setLayout(self.achievements_layout)

        scroll_achievements = QScrollArea()
        scroll_achievements.setWidget(self.achievements_group)
        scroll_achievements.setWidgetResizable(True)
        layout.addWidget(scroll_achievements)

        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.cancel_btn = QPushButton("Отмена")
        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

    def setup_connections(self):
        for cb in self.workplace_checkboxes:
            cb.stateChanged.connect(self.update_positions_list)

        self.save_btn.clicked.connect(self.validate_and_accept)
        self.cancel_btn.clicked.connect(self.reject)

    def update_ui_from_employee(self):
        self.field_fio.setText(self.employee.full_name or "")
        self.field_institute.setText(self.employee.institute or "")
        self.field_group.setText(self.employee.group or "")
        self.field_join_year.setText(str(self.employee.join_year) if self.employee.join_year else "")

        for cb in self.workplace_checkboxes:
            cb.setChecked(cb.text() in (self.employee.workplaces or []))

        for cb in self.committee_checkboxes:
            cb.setChecked(cb.text() in (self.employee.committees or []))

        for cb in self.achievement_checkboxes:
            cb.setChecked(cb.text() in (self.employee.achievements or []))

    def update_positions_list(self):
        for i in reversed(range(self.positions_layout.count())):
            widget = self.positions_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        self.position_checkboxes = []

        selected_workplaces = [cb.text() for cb in self.workplace_checkboxes if cb.isChecked()]

        for workplace in selected_workplaces:
            positions = self.positions_map.get(workplace, self.generate_default_positions(workplace))

            subgroup = QGroupBox(workplace)
            subgroup_layout = QVBoxLayout()

            for position in sorted(positions):
                cb = QCheckBox(position)

                if hasattr(self, 'employee') and self.employee and position in (self.employee.positions or []):
                    cb.setChecked(True)

                self.position_checkboxes.append(cb)
                subgroup_layout.addWidget(cb)

            subgroup.setLayout(subgroup_layout)
            self.positions_layout.addWidget(subgroup)

    def validate_and_accept(self):
        try:
            if not self.field_fio.text().strip():
                raise ValueError("Поле 'ФИО' обязательно для заполнения")

            try:
                year = int(self.field_join_year.text())
                if year < 1900 or year > 2100:
                    raise ValueError("Год вступления должен быть между 1900 и 2100")
            except ValueError:
                raise ValueError("Укажите корректный год вступления (1900-2100)")

            employee = self.get_employee()
            self.accepted_signal.emit(employee)
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "Ошибка валидации", str(e))

    def generate_default_positions(self, workplace):
        if workplace.startswith("ПОС "):
            return [
                f"Председатель {workplace}",
                f"Заместитель председателя {workplace}",
                f"Руководитель правового комитета {workplace}",
                f"Работник правового комитета {workplace}",
                f"Руководитель медиакомитета {workplace}",
                f"Руководитель организационного комитета {workplace}",
                f"Работник организационного комитета {workplace}",
                f"Работник медиа {workplace}"
            ]
        else:
            return [
                f"Председатель {workplace}",
                f"Заместитель председателя {workplace}",
                f"Руководитель правового комитета {workplace}",
                f"Руководитель медиакомитета {workplace}",
                f"Руководитель организационного комитета {workplace}",
                f"Работник медиа {workplace}"
            ]

    def get_employee(self):
        employee = Employee()
        employee.id = self.employee.id
        employee.full_name = self.field_fio.text().strip()
        employee.institute = self.field_institute.text().strip() or None
        employee.group = self.field_group.text().strip() or None

        try:
            employee.join_year = int(self.field_join_year.text())
        except ValueError:
            employee.join_year = 0

        employee.workplaces = [cb.text() for cb in self.workplace_checkboxes if cb.isChecked()]
        employee.positions = [cb.text() for cb in self.position_checkboxes if cb.isChecked()]
        employee.committees = [cb.text() for cb in self.committee_checkboxes if cb.isChecked()]
        employee.achievements = [cb.text() for cb in self.achievement_checkboxes if cb.isChecked()]

        return employee

class MainApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setup_theme()
        self.init_data()
        self.init_ui()
        self.load_data()

    def setup_theme(self):
        try:
            style_path = resource_path('style.qss')
            if os.path.exists(style_path):
                with open(style_path, 'r', encoding='utf-8') as f:
                    self.setStyleSheet(f.read())
            else:
                self.setStyleSheet("""
                    QMainWindow { background-color: white; }
                    QWidget { background-color: white; color: black; }
                    QPushButton {
                        background-color: #4a9ff5;
                        border: none;
                        padding: 8px 16px;
                        border-radius: 4px;
                        min-width: 80px;
                        color: white;
                    }
                    QPushButton:hover { background-color: #5ab0ff; }
                    QPushButton:pressed { background-color: #3a8ee5; }
                    QLineEdit, QComboBox {
                        background-color: white;
                        border: 1px solid #ddd;
                        border-radius: 4px;
                        padding: 5px;
                        color: black;
                        min-width: 150px;
                    }
                    QListWidget {
                        background-color: white;
                        border: 1px solid #ddd;
                        border-radius: 4px;
                        color: black;
                    }
                    QListWidget::item { padding: 8px; }
                    QListWidget::item:selected {
                        background-color: #4a9ff5;
                        color: white;
                    }
                    QGroupBox {
                        border: 1px solid #ddd;
                        border-radius: 5px;
                        margin-top: 10px;
                        padding-top: 15px;
                        background-color: white;
                    }
                    QGroupBox::title {
                        subcontrol-origin: margin;
                        left: 10px;
                        padding: 0 3px;
                        color: black;
                    }
                    QTabWidget::pane {
                        border: 1px solid #ddd;
                        border-radius: 5px;
                        background: white;
                    }
                    QTabBar::tab {
                        background: #4a9ff5;
                        padding: 8px;
                        border-top-left-radius: 5px;
                        border-top-right-radius: 5px;
                        color: white;
                    }
                    QTabBar::tab:selected {
                        background: white;
                        color: black;
                        border-bottom: 2px solid #4a9ff5;
                    }
                    QScrollArea { border: none; background: transparent; }
                    QMessageBox { background-color: white; }
                    QMessageBox QLabel { color: black; }
                """)
        except Exception as e:
            print(f"Ошибка загрузки стилей: {str(e)}")
            self.setStyleSheet("QMainWindow { background-color: white; }")

    def init_data(self):
        self.workplaces = [
            "Руководство ППОС ТОГУ", "ПОС ПОЛИТЕХ", "ПОС ИАСиД", "ПОС ПЕД",
            "ПОС ИЛМК", "ПОС ЮИ", "ПОС ИЭУ", "ПОС ИСПТиК",
            'Клуб НРИ "Ревущая Коза"', "Киберклуб ESC"
        ]

        self.committees = [
            "Профсоюзный комитет ППОС ТОГУ",
            "Контрольно-ревизионная комиссия ППОС ТОГУ",
            "Президиум ППОС ТОГУ"
        ]

        self.achievements = [
            "Золотой значок Стипкома", "Серебряный значок Стипкома",
            "Участник форума Стипком", "Участник форума Точка Сбора",
            "Участник окружного этапа Ты-Лидер", "Победитель окружного этапа Ты-Лидер",
            "Участник регионального этапа Ты-Лидер", "Победитель регионального этапа Ты-Лидер",
            "Участник всероссийского этапа Ты-Лидер", "Победитель всероссийского этапа Ты-Лидер",
            "Участник окружного этапа Студенческий лидер", "Победитель окружного этапа Студенческий лидер",
            "Участник регионального этапа Студенческий лидер", "Победитель регионального этапа Студенческий лидер",
            "Участник всероссийского этапа Студенческий лидер", "Победитель всероссийского этапа Студенческий лидер"
        ]

        self.positions_map = {
            "Руководство ППОС ТОГУ": [
                "Председатель ППОС ТОГУ", "Заместитель председателя ППОС ТОГУ",
                "Специалист по внутренним делам ППОС ТОГУ", "Руководитель правового комитета ППОС ТОГУ",
                "Руководитель медиакомитета ППОС ТОГУ", "Руководитель организационного комитета ППОС ТОГУ",
                "Делопроизводитель ППОС ТОГУ"
            ],
            'Клуб НРИ "Ревущая Коза"': [
                "Председатель клуба", "Руководитель медиа",
                "Работник медиа", "Мастер НРИ",
                "Мастер LARP", "Мастер настольных игр"
            ],
            "Киберклуб ESC": [
                "Председатель клуба", "Руководитель медиа",
                "Работник медиа", "Организатор турниров"
            ]
        }

        try:
            self.db = DatabaseManager()
        except Exception as e:
            self.show_error(f"Ошибка базы данных: {str(e)}")
            sys.exit(1)

    def init_ui(self):
        self.setWindowTitle("Активисты ППОС ТОГУ")
        self.setWindowIcon(QIcon(resource_path('assets/icon.ico')))
        self.resize(1200, 800)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.filter_panel = QWidget()
        self.filter_panel.setFixedWidth(300)
        self.filter_panel.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

        filter_layout = QVBoxLayout(self.filter_panel)
        filter_layout.setContentsMargins(10, 10, 10, 10)

        self.toggle_filter_btn = QPushButton("Фильтры")
        self.toggle_filter_btn.setCheckable(True)
        self.toggle_filter_btn.setChecked(True)
        self.toggle_filter_btn.clicked.connect(self.toggle_filter_panel)

        self.filter_fio = QLineEdit()
        self.filter_institute = QLineEdit()
        self.filter_group = QLineEdit()

        self.filter_workplace = MultiSelectComboBox()
        self.filter_workplace.addItem("Все места работы")
        self.filter_workplace.addItems(self.workplaces)

        self.filter_position = MultiSelectComboBox()
        self.filter_position.addItem("Все должности")

        self.filter_committee = MultiSelectComboBox()
        self.filter_committee.addItem("Все комитеты")
        self.filter_committee.addItems(self.committees)

        self.filter_achievement = MultiSelectComboBox()
        self.filter_achievement.addItem("Все достижения")
        self.filter_achievement.addItems(self.achievements)

        self.filter_join_year = QLineEdit()

        filter_groups = [
            ("ФИО", self.filter_fio),
            ("Институт", self.filter_institute),
            ("Группа", self.filter_group),
            ("Место работы", self.filter_workplace),
            ("Должность", self.filter_position),
            ("Комитет", self.filter_committee),
            ("Достижение", self.filter_achievement),
            ("Год вступления", self.filter_join_year)
        ]

        for name, widget in filter_groups:
            group = QGroupBox(name)
            group_layout = QVBoxLayout()
            group_layout.addWidget(widget)
            group.setLayout(group_layout)
            filter_layout.addWidget(group)

        self.apply_filters_btn = QPushButton("Применить фильтры")
        self.reset_filters_btn = QPushButton("Сбросить фильтры")
        self.add_employee_btn = QPushButton("Добавить активиста")
        self.import_btn = QPushButton("Импорт из Excel")
        self.export_menu_btn = QPushButton("Экспорт данных ▼")

        self.export_menu = QMenu(self.export_menu_btn)
        self.export_menu.setStyleSheet("""
            QMenu {
                background-color: white;
                border: 1px solid #ddd;
                color: black;
            }
            QMenu::item {
                padding: 5px 20px;
            }
            QMenu::item:selected {
                background-color: #4a9ff5;
                color: white;
            }
        """)

        export_actions = [
            ("Excel (*.xlsx)", self.export_to_excel),
            ("PDF (*.pdf)", self.export_to_pdf),
            ("Word (*.docx)", self.export_to_word)
        ]

        for text, func in export_actions:
            action = QAction(text, self)
            action.triggered.connect(func)
            self.export_menu.addAction(action)

        self.export_menu_btn.setMenu(self.export_menu)

        self.apply_filters_btn.clicked.connect(self.apply_filters)
        self.reset_filters_btn.clicked.connect(self.reset_filters)
        self.add_employee_btn.clicked.connect(self.add_employee)
        self.import_btn.clicked.connect(self.import_from_excel)

        filter_layout.addWidget(self.apply_filters_btn)
        filter_layout.addWidget(self.reset_filters_btn)
        filter_layout.addWidget(self.add_employee_btn)
        filter_layout.addWidget(self.import_btn)
        filter_layout.addWidget(self.export_menu_btn)
        filter_layout.addStretch()

        self.main_area = QWidget()
        main_area_layout = QVBoxLayout(self.main_area)
        main_area_layout.setContentsMargins(10, 10, 10, 10)

        self.tabs = QTabWidget()
        self.all_employees_tab = QWidget()
        self.setup_employees_tab(self.all_employees_tab, "Все активисты")
        self.tabs.addTab(self.all_employees_tab, "Все активисты")

        self.workplace_tabs = {}
        for workplace in self.workplaces:
            tab = QWidget()
            self.workplace_tabs[workplace] = tab
            self.setup_employees_tab(tab, workplace)
            self.tabs.addTab(tab, workplace)

        main_area_layout.addWidget(self.tabs)

        main_layout.addWidget(self.toggle_filter_btn, alignment=Qt.AlignTop)
        main_layout.addWidget(self.filter_panel)
        main_layout.addWidget(self.main_area)

        self.filter_animation = QPropertyAnimation(self.filter_panel, b"maximumWidth")
        self.filter_animation.setDuration(300)
        self.filter_animation.setEasingCurve(QEasingCurve.InOutQuad)

        self.filter_workplace.currentTextChanged.connect(self.update_position_filter)

    def toggle_filter_panel(self):
        width = self.filter_panel.width()
        if width == 0:
            new_width = 300
            self.toggle_filter_btn.setChecked(True)
        else:
            new_width = 0
            self.toggle_filter_btn.setChecked(False)

        self.filter_animation.setStartValue(width)
        self.filter_animation.setEndValue(new_width)
        self.filter_animation.start()

    def update_position_filter(self, text):
        self.filter_position.clear()
        self.filter_position.addItem("Все должности")

        selected_workplaces = self.filter_workplace.selectedItems()

        if "Все места работы" in selected_workplaces or not selected_workplaces:
            all_positions = []
            for workplace in self.workplaces:
                positions = self.positions_map.get(workplace, self.generate_default_positions(workplace))
                all_positions.extend(positions)
            self.filter_position.addItems(list(set(all_positions)))
        else:
            positions = []
            for workplace in selected_workplaces:
                if workplace in self.positions_map:
                    positions.extend(self.positions_map[workplace])
                else:
                    positions.extend(self.generate_default_positions(workplace))
            self.filter_position.addItems(list(set(positions)))

    def generate_default_positions(self, workplace):
        if workplace.startswith("ПОС "):
            return [
                f"Председатель {workplace}",
                f"Заместитель председателя {workplace}",
                f"Руководитель правового комитета {workplace}",
                f"Работник правового комитета {workplace}",
                f"Руководитель медиакомитета {workplace}",
                f"Руководитель организационного комитета {workplace}",
                f"Работник организационного комитета {workplace}",
                f"Работник медиа {workplace}"
            ]
        else:
            return [
                f"Председатель {workplace}",
                f"Заместитель председателя {workplace}",
                f"Руководитель правового комитета {workplace}",
                f"Руководитель медиакомитета {workplace}",
                f"Руководитель организационного комитета {workplace}",
                f"Работник медиа {workplace}"
            ]

    def setup_employees_tab(self, tab, title):
        layout = QVBoxLayout(tab)

        employees_list = QListWidget()
        employees_list.setObjectName(f"list_{title}")
        employees_list.itemClicked.connect(self.show_employee_details)
        layout.addWidget(employees_list, 3)

        details_panel = QWidget()
        details_panel.setObjectName(f"details_{title}")
        details_layout = QVBoxLayout(details_panel)

        detail_labels = {}
        for text in ["ФИО", "Институт", "Группа", "Места работы",
                     "Должности", "Комитеты", "Достижения", "Год вступления"]:
            label = QLabel(f"{text}: ")
            label.setObjectName(f"label_{text}_{title}")
            detail_labels[text] = label
            details_layout.addWidget(label)

        btn_layout = QHBoxLayout()
        edit_btn = QPushButton("Редактировать")
        edit_btn.setObjectName(f"edit_{title}")
        edit_btn.clicked.connect(self.edit_employee)

        delete_btn = QPushButton("Удалить")
        delete_btn.setObjectName(f"delete_{title}")
        delete_btn.clicked.connect(self.delete_employee)

        btn_layout.addWidget(edit_btn)
        btn_layout.addWidget(delete_btn)
        details_layout.addLayout(btn_layout)

        layout.addWidget(details_panel, 1)

    def load_data(self):
        try:
            self.employees = self.db.load_employees()
            self.update_employees_lists()
        except Exception as e:
            self.show_error(f"Ошибка загрузки данных: {str(e)}")

    def update_employees_lists(self, employees=None):
        employees = employees or self.employees

        all_list = self.all_employees_tab.findChild(QListWidget)
        all_list.clear()

        for employee in employees:
            item = QListWidgetItem(str(employee))
            item.setData(Qt.UserRole, employee)
            all_list.addItem(item)

        for workplace, tab in self.workplace_tabs.items():
            workplace_list = tab.findChild(QListWidget)
            workplace_list.clear()

            for employee in employees:
                if workplace in employee.workplaces:
                    item = QListWidgetItem(str(employee))
                    item.setData(Qt.UserRole, employee)
                    workplace_list.addItem(item)

    def apply_filters(self):
        try:
            filters = {
                'name': self.filter_fio.text().lower(),
                'institute': self.filter_institute.text().lower(),
                'group': self.filter_group.text().lower(),
                'workplaces': self.filter_workplace.selectedItems(),
                'positions': self.filter_position.selectedItems(),
                'committees': self.filter_committee.selectedItems(),
                'achievements': self.filter_achievement.selectedItems(),
                'year': self.filter_join_year.text()
            }

            try:
                filters['year'] = int(filters['year']) if filters['year'] else 0
            except ValueError:
                filters['year'] = 0

            filtered = []
            for employee in self.employees:
                if filters['name'] and filters['name'] not in employee.full_name.lower():
                    continue

                if filters['institute'] and filters['institute'] not in employee.institute.lower():
                    continue

                if filters['group'] and filters['group'] not in employee.group.lower():
                    continue

                if filters['workplaces'] and "Все места работы" not in filters['workplaces']:
                    if not any(wp in employee.workplaces for wp in filters['workplaces']):
                        continue

                if filters['positions'] and "Все должности" not in filters['positions']:
                    if not any(pos in employee.positions for pos in filters['positions']):
                        continue

                if filters['committees'] and "Все комитеты" not in filters['committees']:
                    if not any(com in employee.committees for com in filters['committees']):
                        continue

                if filters['achievements'] and "Все достижения" not in filters['achievements']:
                    if not any(ach in employee.achievements for ach in filters['achievements']):
                        continue

                if filters['year'] > 0 and employee.join_year != filters['year']:
                    continue

                filtered.append(employee)

            self.update_employees_lists(filtered)
        except Exception as e:
            self.show_error(f"Ошибка фильтрации: {str(e)}")

    def reset_filters(self):
        self.filter_fio.clear()
        self.filter_institute.clear()
        self.filter_group.clear()
        self.filter_workplace.clearSelection()
        self.filter_position.clearSelection()
        self.filter_committee.clearSelection()
        self.filter_achievement.clearSelection()
        self.filter_join_year.clear()
        self.update_employees_lists()

    def show_employee_details(self, item):
        employee = item.data(Qt.UserRole)
        self.current_employee = employee

        tab = self.tabs.currentWidget()
        tab_name = self.tabs.tabText(self.tabs.currentIndex())

        details = {
            "ФИО": employee.full_name,
            "Институт": employee.institute or "Не указано",
            "Группа": employee.group or "Не указано",
            "Места работы": ', '.join(employee.workplaces) if employee.workplaces else "Не указано",
            "Должности": ', '.join(employee.positions) if employee.positions else "Не указано",
            "Комитеты": ', '.join(employee.committees) if employee.committees else "Не указано",
            "Достижения": ', '.join(employee.achievements) if employee.achievements else "Не указано",
            "Год вступления": str(employee.join_year) if employee.join_year else "Не указано"
        }

        for field, value in details.items():
            label = tab.findChild(QLabel, f"label_{field}_{tab_name}")
            if label:
                label.setText(f"{field}: {value}")

    def add_employee(self):
        try:
            dialog = EmployeeEditWindow(
                self,
                workplaces=self.workplaces,
                positions_map=self.positions_map,
                committees=self.committees,
                achievements=self.achievements
            )

            dialog.accepted_signal.connect(self.handle_employee_accepted)
            dialog.exec_()
        except Exception as e:
            self.show_error(f"Ошибка при открытии формы: {str(e)}")

    def handle_employee_accepted(self, employee):
        try:
            self.db.save_employee(employee)
            self.load_data()

            all_list = self.all_employees_tab.findChild(QListWidget)
            for i in range(all_list.count()):
                item = all_list.item(i)
                if item.text() == employee.full_name:
                    all_list.setCurrentItem(item)
                    break
        except Exception as e:
            self.show_error(f"Ошибка при сохранении активиста: {str(e)}")

    def edit_employee(self):
        if not hasattr(self, 'current_employee'):
            self.show_error("Выберите активиста для редактирования")
            return

        try:
            dialog = EmployeeEditWindow(
                self,
                workplaces=self.workplaces,
                positions_map=self.positions_map,
                committees=self.committees,
                achievements=self.achievements,
                employee=self.current_employee
            )

            dialog.accepted_signal.connect(self.handle_employee_accepted)
            dialog.exec_()
        except Exception as e:
            self.show_error(f"Ошибка при открытии формы редактирования: {str(e)}")

    def delete_employee(self):
        if not hasattr(self, 'current_employee'):
            self.show_error("Выберите активиста для удаления")
            return

        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить активиста {self.current_employee.full_name}?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                self.db.delete_employee(self.current_employee.id)
                self.load_data()

                tab = self.tabs.currentWidget()
                tab_name = self.tabs.tabText(self.tabs.currentIndex())
                for field in ["ФИО", "Институт", "Группа", "Места работы",
                              "Должности", "Комитеты", "Достижения", "Год вступления"]:
                    label = tab.findChild(QLabel, f"label_{field}_{tab_name}")
                    if label:
                        label.setText(f"{field}: ")

                del self.current_employee
            except Exception as e:
                self.show_error(f"Ошибка удаления: {str(e)}")

    def import_from_excel(self):
        try:
            self.export_manager = ExportManager(self)

            reply = QMessageBox.question(
                self,
                "Импорт из Excel",
                "Вы собираетесь импортировать данные из Excel файла.\n\n"
                "Существующие данные не будут удалены. Новые записи будут добавлены в базу данных.\n\n"
                "Продолжить?",
                QMessageBox.Yes | QMessageBox.No
            )

            if reply == QMessageBox.No:
                return

            imported_employees, message = self.export_manager.import_from_excel()

            if imported_employees:
                for employee in imported_employees:
                    try:
                        self.db.save_employee(employee)
                    except Exception as e:
                        message += f"\nОшибка сохранения {employee.full_name}: {str(e)}"

                self.load_data()

                QMessageBox.information(self, "Импорт завершен", message)
            else:
                QMessageBox.warning(self, "Импорт не выполнен", message)

        except Exception as e:
            self.show_error(f"Ошибка импорта: {str(e)}")

    def export_to_excel(self):
        employees = self.get_current_employees()
        self._export_data(employees, 'excel')

    def export_to_pdf(self):
        employees = self.get_current_employees()

        reply = QMessageBox.question(
            self,
            "Экспорт в PDF",
            "Для корректного отображения русских символов в PDF\n"
            "убедитесь, что у вас установлены шрифты Arial или Times New Roman.\n\n"
            "Продолжить экспорт?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self._export_data(employees, 'pdf')

    def export_to_word(self):
        employees = self.get_current_employees()
        self._export_data(employees, 'word')

    def get_current_employees(self):
        current_tab = self.tabs.tabText(self.tabs.currentIndex())

        if current_tab == "Все активисты":
            employees = self.employees
        else:
            employees = [e for e in self.employees if current_tab in e.workplaces]

        filtered_employees = []
        for employee in employees:
            if self._apply_filters_to_employee(employee):
                filtered_employees.append(employee)

        return filtered_employees

    def _apply_filters_to_employee(self, employee):
        filters = {
            'name': self.filter_fio.text().lower(),
            'institute': self.filter_institute.text().lower(),
            'group': self.filter_group.text().lower(),
            'workplaces': self.filter_workplace.selectedItems(),
            'positions': self.filter_position.selectedItems(),
            'committees': self.filter_committee.selectedItems(),
            'achievements': self.filter_achievement.selectedItems(),
            'year': self.filter_join_year.text()
        }

        try:
            filters['year'] = int(filters['year']) if filters['year'] else 0
        except ValueError:
            filters['year'] = 0

        if filters['name'] and filters['name'] not in employee.full_name.lower():
            return False

        if filters['institute'] and employee.institute and filters['institute'] not in employee.institute.lower():
            return False

        if filters['group'] and employee.group and filters['group'] not in employee.group.lower():
            return False

        if filters['workplaces'] and "Все места работы" not in filters['workplaces']:
            if not any(wp in employee.workplaces for wp in filters['workplaces']):
                return False

        if filters['positions'] and "Все должности" not in filters['positions']:
            if not any(pos in employee.positions for pos in filters['positions']):
                return False

        if filters['committees'] and "Все комитеты" not in filters['committees']:
            if not any(com in employee.committees for com in filters['committees']):
                return False

        if filters['achievements'] and "Все достижения" not in filters['achievements']:
            if not any(ach in employee.achievements for ach in filters['achievements']):
                return False

        if filters['year'] > 0 and employee.join_year != filters['year']:
            return False

        return True

    def _export_data(self, employees, export_type):
        if not employees:
            QMessageBox.warning(self, "Экспорт данных", "Нет данных для экспорта")
            return

        self.export_manager = ExportManager(self)
        self.export_manager.export_finished.connect(self._handle_export_finished)

        QMessageBox.information(
            self,
            "Экспорт данных",
            f"Начинается экспорт {len(employees)} записей в формат {export_type.upper()}..."
        )

        self.export_manager.export_data(employees, export_type)

    def _handle_export_finished(self, file_name, success, message):
        if success:
            QMessageBox.information(self, "Экспорт завершен", message)
        else:
            if "отменен" not in message.lower():
                QMessageBox.critical(self, "Ошибка экспорта", message)

        self.export_manager = None

    def show_error(self, message):
        QMessageBox.critical(self, "Ошибка", message)

if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        app.setStyle('Fusion')

        try:
            db = DatabaseManager()
            db.create_tables()
        except Exception as e:
            QMessageBox.critical(None, "Ошибка базы данных", f"Не удалось подключиться к базе данных:\n{str(e)}")
            sys.exit(1)

        window = MainApp()
        window.show()
        sys.exit(app.exec_())
    except Exception as e:
        error_msg = f"Критическая ошибка:\n{str(e)}\n\n{traceback.format_exc()}"
        print(error_msg)
        QMessageBox.critical(None, "Критическая ошибка", error_msg)
        sys.exit(1)