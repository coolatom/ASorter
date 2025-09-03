from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QFileDialog, QMessageBox, QProgressBar, QLabel, QMenuBar, QSizePolicy,
    QTextBrowser, QDialog
)
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtCore import Qt, QThread, Signal, QSize
from PySide6.QtGui import QIcon, QAction, QResizeEvent
import os
import shutil
import datetime
import re
import uuid
import sys
import matplotlib.pyplot as plt


class FileProcessor(QThread):
    progress_updated = Signal(int)
    finished_processing = Signal()

    def __init__(self, files, operation, directory_path):
        super().__init__()
        self.files = files
        self.operation = operation
        self.directory_path = directory_path

    def run(self):
        total = len(self.files)
        if total == 0:
            self.progress_updated.emit(100)
            self.finished_processing.emit()
            return

        for i, file in enumerate(self.files):
            if self.operation.__name__ in ["organize_by_date_threaded", "organize_by_type_in_folder_threaded"]:
                self.operation(self.directory_path, file, i, total)
            else:
                self.operation(os.path.join(self.directory_path, file), i, total)
            progress = int(((i + 1) / total) * 100)
            self.progress_updated.emit(progress)
        self.finished_processing.emit()


class ThemedMessageBox(QMessageBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(self.windowFlags() | Qt.Dialog)
        self.parent_app = parent
        self.setMinimumSize(400, 200)

    def update_theme(self, is_dark_theme):
        if is_dark_theme:
            self.setStyleSheet("""
                QMessageBox {
                    background-color: #444444;
                    font: bold 12pt Arial;
                    color: #EEEEEE;
                }
                QLabel {
                    background-color: #444444;
                    font: bold 12pt Arial;
                    color: #EEEEEE;
                }
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """)
        else:
            self.setStyleSheet("""
                QMessageBox {
                    background-color: #FFFFFF;
                    font: bold 12pt Arial;
                    color: #555555;
                }
                QLabel {
                    background-color: #FFFFFF;
                    font: bold 12pt Arial;
                    color: #555555;
                }
                QPushButton {
                    background-color: #FFFFFF;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #eeeeee;
                }
            """)


class ConfirmMessageBox(ThemedMessageBox):
    def __init__(self, action_name, action_function, parent=None):
        super().__init__(parent)
        self.setText(f"Ви впевнені, що хочете виконати '{action_name}'? Далі буде запропоновано обрати папку з файлами, яку треба опрацювати сортером. Продовжити?")
        self.setWindowTitle("Підтвердження")
        self.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        self.button(QMessageBox.Yes).setText("Так")
        self.button(QMessageBox.No).setText("Ні")
        self.action_function = action_function

    def exec(self):
        answer = super().exec()
        if answer == QMessageBox.Yes:
            self.action_function()


class ProcessingFinishedMessageBox(ThemedMessageBox):
    def __init__(self, directory_path, parent=None):
        super().__init__(parent)
        self.directory_path = directory_path
        self.setText("Операція сортування успішно завершена!")
        self.setWindowTitle("Завершено")
        self.setIcon(QMessageBox.Information)

        self.view_folder_button = self.addButton("Переглянути папку", QMessageBox.ActionRole)
        self.ok_button = self.addButton("Гаразд", QMessageBox.AcceptRole)

        self.update_button_styles()

    def update_button_styles(self):
        if self.parent_app and self.parent_app.is_dark_theme:
            button_style = """
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """
        else:
            button_style = """
                QPushButton {
                    background-color: #FFFFFF;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #eeeeee;
                }
            """
        self.view_folder_button.setStyleSheet(button_style)
        self.ok_button.setStyleSheet(button_style)

    def update_theme(self, is_dark_theme):
        super().update_theme(is_dark_theme)
        self.update_button_styles()

    def exec(self):
        result = super().exec()
        if self.clickedButton() == self.view_folder_button:
            if self.directory_path:
                try:
                    os.startfile(self.directory_path)
                except AttributeError:
                    if sys.platform == "darwin":
                        os.system(f"open {self.directory_path}")
                    elif sys.platform.startswith("linux"):
                        os.system(f"xdg-open {self.directory_path}")
                except Exception as e:
                    error_msg_box = ThemedMessageBox(self.parent_app)
                    error_msg_box.setWindowTitle("Помилка")
                    error_msg_box.setText(f"Не вдалося відкрити папку: {e}")
                    error_msg_box.setIcon(QMessageBox.Critical)
                    error_msg_box.setStandardButtons(QMessageBox.Ok)
                    error_msg_box.button(QMessageBox.Ok).setText("Гаразд")
                    error_msg_box.update_theme(self.parent_app.is_dark_theme)
                    error_msg_box.exec()
        return result


class LicenseAgreementMessageBox(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent

        self.setWindowTitle("Ліцензійна Угода та Умови Використання")
        self.setWindowFlags(self.windowFlags() |
                            Qt.WindowMinimizeButtonHint |
                            Qt.WindowMaximizeButtonHint |
                            Qt.WindowCloseButtonHint)
        self.setMinimumSize(QSize(800, 600))
        self.resize(QSize(1024, 720))

        self.layout = QVBoxLayout(self)

        license_text = """
        <p style='font-size: 12pt; text-align: justify; margin: 10px;'>
        <b>Ліцензійна Угода та Умови Використання ASorter</b>
        <br><br>
        Ласкаво просимо до ASorter! Ця Ліцензійна Угода користувача (далі – «Угода») є юридично обов'язковою угодою між Вами (фізичною або юридичною особою) та Розробником щодо використання програмного забезпечення ASorter (далі – «Програма»). Використання Програми означає Вашу повну згоду з умовами цієї Угоди. Якщо Ви не згодні з умовами цієї Угоди, Ви не маєте права використовувати Програму.
        <br><br>
        <b>1. Надання Ліцензії</b>
        <br>
        Розробник надає Вам невиключну, непередавану, відкличну ліцензію на використання Програми виключно для Ваших особистих некомерційних цілей на одному комп'ютері. Ця ліцензія не надає Вам права на відтворення, розповсюдження, модифікацію, створення похідних робіт, публічне відображення або публічне виконання Програми, за винятком випадків, прямо передбачених цією Угодою.
        <br><br>
        <b>2. Обмеження Використання</b>
        <br>
        Ви не маєте права:
        <ul>
            <li>Зворотньо розробляти, декомпілювати, дизасемблювати або іншим чином намагатися отримати вихідний код Програми.</li>
            <li>Модифікувати, адаптувати, перекладати або створювати похідні роботи на основі Програми.</li>
            <li>Розповсюджувати, публікувати, передавати або субліцензувати Програму.</li>
            <li>Використовувати Програму для будь-яких незаконних або несанкціонованих цілей.</li>
            <li>Використовувати Програму способом, який може пошкодити, вимкнути, перевантажити або погіршити будь-який сервер Розробника або мережі, підключені до будь-якого сервера Розробника.</li>
        </ul>
        <br>
        <b>3. Відмова від Гарантій</b>
        <br>
        ПРОГРАМА НАДАЄТЬСЯ НА УМОВАХ «ЯК Є» БЕЗ ЖОДНИХ ГАРАНТІЙ, ЯВНИХ ЧИ НЕПРЯМИХ, ВКЛЮЧАЮЧИ, АЛЕ НЕ ОБМЕЖУЮЧИСЬ, ГАРАНТІЯМИ ПРИДАТНОСТІ ДЛЯ ПРОДАЖУ, ПРИДАТНОСТІ ДЛЯ КОНКРЕТНОЇ МЕТИ ТА НЕПОРУШЕННЯ ПРАВ ІНШИХ. РОЗРОБНИК НЕ ГАРАНТУЄ, ЩО ФУНКЦІЇ, ЩО МІСТЯТЬСЯ В ПРОГРАМІ, БУДУТЬ БЕЗПЕРЕБІЙНИМИ АБО БЕЗПОМИЛКОВИМИ, ЩО ДЕФЕКТИ БУДУТЬ ВИПРАВЛЕНІ, АБО ЩО ПРОГРАМА АБО СЕРВЕР, ЯКИЙ ЇЇ НАДАЄ, НЕ МІСТИТЬ ВІРУСІВ ЧИ ІНШИХ ШКІДЛИВИХ КОМПОНЕНТІВ.
        <br><br>
        <b>4. Обмеження Відповідальності</b>
        <br>
        В ЖОДНОМУ РАЗІ РОЗРОБНИК НЕ НЕСЕ ВІДПОВІДАЛЬНОСТІ ЗА БУДЬ-ЯКІ ПРЯМІ, НЕПРЯМІ, ВИПАДКОВІ, СПЕЦІАЛЬНІ, ПОБІЧНІ АБО ШТРАФНІ ЗБИТКИ, ВКЛЮЧАЮЧИ, АЛЕ НЕ ОБМЕЖУЮЧИСЬ, ВТРАТУ ПРИБУТКУ, ВТРАТУ ДАНИХ, ПЕРЕРВУ В ДІЯЛЬНОСТІ АБО ІНШІ КОМЕРЦІЙНІ ЗБИТКИ АБО ВТРАТИ, ЩО ВИНИКАЮТЬ ІЗ ВИКОРИСТАННЯ АБО НЕМОЖЛИВОСТІ ВИКОРИСТАННЯ ПРОГРАМИ, НАВІТЬ ЯКЩО РОЗРОБНИКА БУЛО ПОВІДОМЛЕНО ПРО МОЖЛИВІСТЬ ТАКИХ ЗБИТКІВ.
        <br><br>
        <b>5. Припинення</b>
        <br>
        Ця Угода діє до її припинення. Ваші права за цією Угодою автоматично припиняться без попереднього повідомлення від Розробника, якщо Ви не дотримаєтеся будь-яких положень цієї Угоди. Після припинення цієї Угоди Ви повинні негайно припинити будь-яке використання Програми та знищити всі копії Програми, що знаходяться у Вашому володінні або під Вашим контролем.
        <br><br>
        <b>6. Загальні Положення</b>
        <br>
        Ця Угода регулюється та тлумачиться відповідно до законодавства України. Будь-які суперечки, що виникають з цієї Угоди, підлягають виключній юрисдикції судів України.
        <br><br>
        Продовжуючи використовувати ASorter, Ви підтверджуєте, що прочитали, зрозуміли та погоджуєтеся дотримуватися умов цієї Ліцензійної Угоди та Умов Використання.
        </p>
        """

        self.text_browser = QTextBrowser(self)
        self.text_browser.setHtml(license_text)
        self.text_browser.setReadOnly(True)

        self.text_browser.setStyleSheet("""
            QTextBrowser {
                border: 1px solid #CCCCCC;
                padding: 10px;
            }
        """)
        self.layout.addWidget(self.text_browser)

        self.button_layout = QHBoxLayout()
        self.button_layout.setAlignment(Qt.AlignCenter)

        self.agree_button = QPushButton("Приймаю умови", self)
        self.disagree_button = QPushButton("Не погоджуюсь", self)

        self.agree_button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.disagree_button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.agree_button.setMinimumWidth(120)
        self.disagree_button.setMinimumWidth(120)
        self.button_layout.setSpacing(30)

        self.button_layout.addWidget(self.agree_button)
        self.button_layout.addWidget(self.disagree_button)

        self.layout.addLayout(self.button_layout)

        self.agree_button.clicked.connect(self.accept)
        self.disagree_button.clicked.connect(self.reject)

        self.update_button_styles()


    def update_theme(self, is_dark_theme):
        if is_dark_theme:
            self.setStyleSheet("""
                QDialog {
                    background-color: #444444;
                    color: #EEEEEE;
                }
            """)
            self.text_browser.setStyleSheet("""
                QTextBrowser {
                    background-color: #333333;
                    color: #EEEEEE;
                    border: 1px solid #666666;
                    padding: 10px;
                }
                QScrollBar:vertical {
                    background: none;
                    width: 12px;
                    margin: 0;
                }
                QScrollBar::handle:vertical {
                    background: #888888;
                    border-radius: 5px;
                }
            """)

        else:
            self.setStyleSheet("""
                QDialog {
                    background-color: #FFFFFF;
                    color: #555555;
                }
            """)
            self.text_browser.setStyleSheet("""
                QTextBrowser {
                    background-color: #FFFFFF;
                    color: #555555;
                    border: 1px solid #CCCCCC;
                    padding: 10px;
                }
                QScrollBar:vertical {
                    background: none;
                    width: 12px;
                    margin: 0;
                }
                QScrollBar::handle:vertical {
                    background: #444444;
                    border-radius: 5px;
                }
            """)

        self.update_button_styles()


    def update_button_styles(self):
        if self.parent_app and self.parent_app.is_dark_theme:
            button_style = """
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """
        else:
            button_style = """
                QPushButton {
                    background-color: #FFFFFF;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #eeeeee;
                }
            """
        self.agree_button.setStyleSheet(button_style)
        self.disagree_button.setStyleSheet(button_style)

    def exec(self):
        result = super().exec()
        if result == QDialog.Rejected:
            sys.exit(0)
        return result


class FileManagerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.current_directory = None
        self.processor_thread = None
        self.is_dark_theme = True
        def resource_path(relative_path):
            """Get absolute path to resource, works for dev and PyInstaller"""
            if hasattr(sys, '_MEIPASS'):
                return os.path.join(sys._MEIPASS, relative_path)
            return os.path.join(os.path.abspath("."), relative_path)

        icon_path = resource_path("assets/64-Logo.png")
        self.setWindowIcon(QIcon(icon_path))
        self.setWindowTitle("ASorter — Ver. 1.048")
        self.setGeometry(500, 150, 1024, 768)
        self.setStyleSheet("background-color: #72D4A7;")

        self.main_layout = QVBoxLayout(self)

        self.setup_menu_bar()

        # Make main window visible before showing dialogs on top
        self.show()

        # Show license agreement and then welcome message
        self.show_license_agreement()


    def show_license_agreement(self):
        license_box = LicenseAgreementMessageBox(self)
        self.toggle_theme(initial_call=True)
        license_box.update_theme(self.is_dark_theme)

        result = license_box.exec()

        if result == QDialog.Accepted:
            self.show_welcome_message()

    def show_welcome_message(self):
        msg_box = ThemedMessageBox(self)
        msg_box.setWindowTitle("Ласкаво просимо до ASorter!")



        welcome_text_content_part1 = "🤗 Вітаю!"
        welcome_text_content_part2 = "Дякую, що використовуєш ASorter!"
        welcome_text_content_part3 = (
            "Ця програма допоможе швидко відсортувати неорганізовані файли у папки. Простий інтерфейс із потужним алгоритмом сортування зроблять управління файлами зручним і ефективним. Обирай потрібну функцію – і нехай хаос перетвориться на порядок! 🚀"
        )
        msg_box.setText(f"<p style='font-size: 14pt; text-align:center;'><b>{welcome_text_content_part1}</b></p><p style='font-size: 18pt; text-align:center;'><b>{welcome_text_content_part2}</b></p><p style='font-size: 12pt; text-align:justify;'>{welcome_text_content_part3}</p>")

        start_button = msg_box.addButton("Розпочати роботу", QMessageBox.AcceptRole)

        if self.is_dark_theme:
            button_style = """
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: 1px solid #999999;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """
        else:
            button_style = """
                QPushButton {
                    background-color: #eeeeee;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: 1px solid #999999;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #72D4A7;
                }
            """
        start_button.setStyleSheet(button_style)

        msg_box.exec()

        self.setup_main_page() # Setup main page first
        self.main_layout.addWidget(self.main_page)



    def apply_floating_style(self, button):
        button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        button.setMinimumSize(200, 10)
        button.setMaximumSize(600, 160)


    def setup_menu_bar(self):
        self.menu_bar = QMenuBar(self)
        self.main_layout.setMenuBar(self.menu_bar)

        file_menu = self.menu_bar.addMenu("Файл")
        exit_action = QAction("Вихід", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        settings_menu = self.menu_bar.addMenu("Налаштування")
        self.dark_theme_action = QAction("Змінити тему на темну", self)
        self.dark_theme_action.triggered.connect(lambda: self.toggle_theme(initial_call=False))
        self.dark_theme_action.setToolTip("Переключити світлу/темну тему інтерфейсу програми.") # Add ToolTip
        settings_menu.addAction(self.dark_theme_action)

        tools_menu = self.menu_bar.addMenu("Інструменти")
        analyze_action = QAction("Аналіз файлів", self)
        analyze_action.triggered.connect(self.analyze_files)
        tools_menu.addAction(analyze_action)

        help_menu = self.menu_bar.addMenu("Довідка")
        user_guide_action = QAction("Керівництво користувача", self)
        user_guide_action.triggered.connect(self.show_user_guide_dialog)
        help_menu.addAction(user_guide_action)

        feedback_action = QAction("Надіслати відгук або пропозиції", self)
        feedback_action.triggered.connect(self.show_feedback_dialog)
        help_menu.addAction(feedback_action)

        license_action = QAction("Ліцензія користувача", self)
        license_action.triggered.connect(self.show_license_dialog)
        help_menu.addAction(license_action)

        about_action = QAction("Про програму", self)
        about_action.triggered.connect(self.show_about_dialog)
        help_menu.addAction(about_action)

    def setup_main_page(self):
        self.main_page = QWidget()
        main_page_layout = QVBoxLayout(self.main_page)

        self.buttons_section = QWidget()
        self.buttons_layout = QVBoxLayout(self.buttons_section)
        self.buttons_layout.setAlignment(Qt.AlignCenter)
        main_page_layout.addWidget(self.buttons_section)

        self.light_btn_style = """
            QPushButton {
                background-color: #FFFFFF;
                color: #444444;
                border-radius: 10px;
                padding: 15px 30px;
                border: none;
                font: bold 12pt Arial;
            }
            QPushButton:hover {
                background-color: #EEEEEE;
            }
        """
        self.dark_btn_style = """
            QPushButton {
                background-color: #555555;
                color: #EEEEEE;
                border-radius: 10px;
                padding: 15px 30px;
                border: none;
                font: bold 12pt Arial;
            }
            QPushButton:hover {
                background-color: #777777;
            }
        """

        self.btn_date = QPushButton("📅 В папки за датою")
        self.apply_floating_style(self.btn_date)
        self.btn_date.setStyleSheet(self.light_btn_style)
        self.btn_date.clicked.connect(lambda: self.confirm_action("📅 Розмістити файли за датою", self.select_directory_for_date_sort))
        self.btn_date.setToolTip("Сортує файли у папки за датою їх створення/зміни або знайденою в назві файлу.") # Add ToolTip
        self.buttons_layout.addWidget(self.btn_date)

        self.btn_type = QPushButton("📁 В папки за типом")
        self.apply_floating_style(self.btn_type)
        self.btn_type.setStyleSheet(self.light_btn_style)
        self.btn_type.clicked.connect(lambda: self.confirm_action("📁 Розмістити файли за типом", self.select_directory_for_type_sort))
        self.btn_type.setToolTip("Сортує файли у папки за їх розширенням (типом файлу), наприклад, PDF, JPG, DOCX.") # Add ToolTip
        self.buttons_layout.addWidget(self.btn_type)

        self.btn_optimal = QPushButton("✨ Оптимальне розміщення")
        self.apply_floating_style(self.btn_optimal)
        self.btn_optimal.setStyleSheet(self.light_btn_style)
        self.btn_optimal.clicked.connect(lambda: self.confirm_action("✨ Оптимальне розміщення файлів", self.select_directory_for_optimal_sort))
        self.btn_optimal.setToolTip("Комплексне сортування: спочатку за датою, потім за типом всередині датованих папок.") # Add ToolTip
        self.buttons_layout.addWidget(self.btn_optimal)

        self.progress_container = QWidget()
        progress_layout = QHBoxLayout(self.progress_container)
        progress_layout.setContentsMargins(100, 0, 100, 0)
        progress_layout.setSpacing(5)

        self.progress_label = QLabel("Прогрес")
        self.progress_label.setStyleSheet("font: bold 12pt Arial; color: #555555;")
        progress_layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(20)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border-radius: 5px;
                height: 20px;
                background-color: #E0E0E0;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 5px;
            }
        """)
        progress_layout.addWidget(self.progress_bar)

        self.progress_percent = QLabel("0%")
        self.progress_percent.setStyleSheet("font: bold 10pt Arial; color: #333333;")
        progress_layout.addWidget(self.progress_percent)

        self.progress_container.setFixedHeight(25)
        self.progress_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        main_page_layout.addWidget(self.progress_container)

        self.apply_theme_to_main_page_elements()

    def apply_theme_to_main_page_elements(self):
        button_style_to_apply = self.dark_btn_style if self.is_dark_theme else self.light_btn_style

        current_width = self.width()
        button_font_size = max(10, min(int(current_width / 60), 24))

        for button in [self.btn_date, self.btn_type, self.btn_optimal]:
            updated_style = re.sub(r"font: bold \d+pt Arial;", f"font: bold {button_font_size}pt Arial;", button_style_to_apply)
            button.setStyleSheet(updated_style)

        if self.is_dark_theme:
            self.progress_label.setStyleSheet("font: bold 12pt Arial; color: #EEEEEE;")
            self.progress_percent.setStyleSheet("font: bold 10pt Arial; color: #CCCCCC;")
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    border-radius: 5px;
                    height: 20px;
                    background-color: #555555;
                    text-align: center;
                }
                QProgressBar::chunk {
                    background-color: #007BFF;
                    border-radius: 5px;
                }
            """)
        else:
            self.progress_label.setStyleSheet("font: bold 12pt Arial; color: #555555;")
            self.progress_percent.setStyleSheet("font: bold 10pt Arial; color: #333333;")
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    border-radius: 5px;
                    height: 20px;
                    background-color: #E0E0E0;
                    text-align: center;
                }
                QProgressBar::chunk {
                    background-color: #4CAF50;
                    border-radius: 5px;
                }
            """)


    def resizeEvent(self, event: QResizeEvent):
            new_width = self.width()
            new_height = self.height()

            if hasattr(self, 'main_page') and self.main_page.isVisible():
                button_width = max(200, min(int(new_width * 0.4), 600))
                button_height = max(10, min(int(new_height * 0.2), 160))
                button_font_size = max(10, min(int(new_width / 60), 24))

                for button in [self.btn_date, self.btn_type, self.btn_optimal]:
                    button.setFixedSize(button_width, button_height)
                    if self.is_dark_theme:
                        current_style = self.dark_btn_style
                    else:
                        current_style = self.light_btn_style

                    updated_style = re.sub(r"font: bold \d+pt Arial;", f"font: bold {button_font_size}pt Arial;", current_style)
                    button.setStyleSheet(updated_style)

            super().resizeEvent(event)


    def confirm_action(self, action_name, action_function):
        msg_box = ConfirmMessageBox(action_name, action_function, self)
        msg_box.update_theme(self.is_dark_theme)
        msg_box.exec()


    def update_progress(self, value):
        self.progress_bar.setValue(value)
        self.progress_percent.setText(f"{value}%")
        QApplication.processEvents()


    def get_files_in_directory(self, directory):
        if not os.path.exists(directory):
            return []
        return [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]


    def safe_move(self, src, dst):
        if os.path.exists(dst):
            filename, ext = os.path.splitext(dst)
            dst = f"{filename}_{uuid.uuid4().hex[:6]}{ext}"
        try:
            shutil.move(src, dst)
        except PermissionError:
            print(f"❌ Відмовлено в доступі: {src}")
        except Exception as e:
            print(f"❌ Помилка переміщення файлу {src} в {dst}: {e}")


    def organize_by_date_threaded(self, directory, filename, i, total):
        file_path = os.path.join(directory, filename)
        if not os.path.isfile(file_path):
            return

        match = re.search(r'(\d{4}-\d{2}-\d{2})|(\d{8})', filename)
        date_str = datetime.datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d") if not match else match.group(0)
        date_folder = os.path.join(directory, date_str)
        os.makedirs(date_folder, exist_ok=True)
        self.safe_move(file_path, os.path.join(date_folder, filename))


    def organize_by_type_in_folder_threaded(self, folder_path, filename, i, total):
        file_path = os.path.join(folder_path, filename)
        if not os.path.isfile(file_path):
            return

        ext = os.path.splitext(filename)[1][1:]
        if ext:
            ext_folder = os.path.join(folder_path, ext.upper())
            os.makedirs(ext_folder, exist_ok=True)
            self.safe_move(file_path, os.path.join(ext_folder, filename))


    def select_directory_for_date_sort(self):
        directory = QFileDialog.getExistingDirectory(self, "Оберіть папку для сортування за датою")
        if not directory:
            return
        self.current_directory = directory
        files_to_process = self.get_files_in_directory(directory)
        self.start_processing(files_to_process, self.organize_by_date_threaded, directory)


    def select_directory_for_type_sort(self):
        directory = QFileDialog.getExistingDirectory(self, "Оберіть папку для сортування за типом")
        if not directory:
            return
        self.current_directory = directory
        files_to_process = self.get_files_in_directory(directory)
        self.start_processing(files_to_process, self.organize_by_type_in_folder_threaded, directory)


    def select_directory_for_optimal_sort(self):
        directory = QFileDialog.getExistingDirectory(self, "Оберіть папку для оптимального розміщення")
        if not directory:
            return
        self.current_directory = directory
        self.run_optimal_organization(directory)


    def run_optimal_organization(self, directory):
        self.update_progress(0)
        QApplication.processEvents()

        all_files_in_dir = self.get_files_in_directory(directory)
        total_files = len(all_files_in_dir)
        if total_files > 0:
            for i, filename in enumerate(all_files_in_dir):
                self.organize_by_date_threaded(directory, filename, i, total_files)
                self.update_progress(int(((i + 1) / total_files) * 50))
                QApplication.processEvents()

        date_folders = [os.path.join(directory, d) for d in os.listdir(directory) if os.path.isdir(os.path.join(directory, d))]
        total_date_folders = len(date_folders)
        processed_folders = 0

        for date_path in date_folders:
            files_in_date_folder = self.get_files_in_directory(date_path)
            total_files_in_date_folder = len(files_in_date_folder)

            if total_files_in_date_folder > 0:
                for i, filename in enumerate(files_in_date_folder):
                    self.organize_by_type_in_folder_threaded(date_path, filename, i, total_files_in_date_folder)
                    overall_progress = 50 + int((processed_folders + (i + 1) / total_files_in_date_folder) / total_date_folders * 50) if total_date_folders > 0 else 100
                    self.update_progress(min(overall_progress, 100))
                    QApplication.processEvents()
            processed_folders += 1

        self.update_progress(100)
        self.on_processing_finished()


    def start_processing(self, files, operation_function, directory_path):
        if self.processor_thread and self.processor_thread.isRunning():
            msg_box = ThemedMessageBox(self)
            msg_box.setWindowTitle("Увага")
            msg_box.setText("Інша операція вже виконується. Зачекайте.")
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setStandardButtons(QMessageBox.Ok)
            msg_box.button(QMessageBox.Ok).setText("Гаразд")
            msg_box.update_theme(self.is_dark_theme)
            msg_box.exec()
            return

        self.progress_bar.setValue(0)
        self.progress_percent.setText("0%")

        if operation_function.__name__ == "run_optimal_organization":
            self.run_optimal_organization(directory_path)
            return

        self.processor_thread = FileProcessor(files, operation_function, directory_path)
        self.processor_thread.progress_updated.connect(self.update_progress)
        self.processor_thread.finished_processing.connect(self.on_processing_finished)
        self.processor_thread.start()


    def on_processing_finished(self):
        msg_box = ProcessingFinishedMessageBox(self.current_directory, self)
        msg_box.update_theme(self.is_dark_theme)
        msg_box.exec()

        self.update_progress(100)

    def analyze_files(self):
        directory = QFileDialog.getExistingDirectory(self, "Оберіть папку для аналізу")
        if not directory:
            return
        file_types = {}
        for filename in os.listdir(directory):
            file_path = os.path.join(directory, filename)
            if os.path.isfile(file_path):
                ext = os.path.splitext(filename)[1][1:]
                if ext:
                    file_types[ext] = file_types.get(ext, 0) + 1

        if not file_types:
            msg_box = ThemedMessageBox(self)
            msg_box.setWindowTitle("Аналіз файлів")
            msg_box.setText("У вибраній папці немає файлів для аналізу.")
            msg_box.setIcon(QMessageBox.Information)
            msg_box.setStandardButtons(QMessageBox.Ok)
            msg_box.button(QMessageBox.Ok).setText("Гаразд")
            msg_box.update_theme(self.is_dark_theme)
            msg_box.exec()
            return

        labels = file_types.keys()
        sizes = file_types.values()
        plt.figure(figsize=(8, 8))
        plt.pie(sizes, labels=labels, autopct="%1.1f%%", colors=plt.cm.Paired.colors)
        plt.title("Статистика типів файлів", fontsize=16)
        plt.show()

    def toggle_theme(self, initial_call=False):
        if not initial_call:
            self.is_dark_theme = not self.is_dark_theme

        if self.is_dark_theme:
            self.setStyleSheet("""
                background-color: #333333;
                color: #EEEEEE;
            """)
            self.menu_bar.setStyleSheet("""
                QMenuBar {
                    background-color: #2b2b2b;
                    color: #777777;
                }
                QMenu::item {
                    padding: 5px 25px;
                    min-width: 100px;
                }
                QMenuBar::item:selected {
                    background-color: #444444;
                    color: #EEEEEE;
                }
                QMenu {
                    background-color: #444444;
                    color: #777777;
                }
                QMenu::item:selected {
                    background-color: #666666;
                    color: #EEEEEE;
                    border-radius: 5px;
                }
            """)
            
            self.dark_theme_action.setText("Змінити тему на світлу")
        else:
            self.setStyleSheet("""
                background-color: #72D4A7;
                color: #333333;
            """)
            self.menu_bar.setStyleSheet("""
                QMenuBar {
                    background-color: #eeeeee;
                    color: #444444;
                }
                QMenu::item {
                    padding: 5px 25px;
                    min-width: 100px;
                }
                QMenuBar::item:selected {
                    background-color: #72D4A7;
                    color: #444444;
                }
                QMenu {
                    background-color: #eeeeee;
                    color: #444444;
                }
                QMenu::item:selected {
                    background-color: #72D4A7;
                    color: #444444;
                    border-radius: 5px;
                }
            """)

            self.dark_theme_action.setText("Змінити тему на темну")

        if hasattr(self, 'main_page'):
            self.apply_theme_to_main_page_elements()

        self.update()
        
    def show_about_dialog(self):
        about_dialog = ThemedMessageBox(self)
        about_dialog.setWindowTitle("Про програму")
        about_dialog_text = """
        <p style='font-size: 14pt; text-align: justify;'>
        <b>ASorter, версія: 1.048</b>.</p>
        <p style='font-size: 12pt;'>
        Розробник: <b>Artem Kucheriavyi (a.k.a cool_atom)</b>.
        <br>
        <br>Ця програма допоможе вам організувати файли на вашому комп'ютері.
        <br>
        <br>Перелік змін у <b>версії 1.048:</b>
        <ul style='list-style-type: none;'>
        <li>✅ Додано інструмент <i>аналізу папок<i>;</li>
        <li>✅ Додано можливість <i>зміни теми<i>;</li>
        <li>✅ Покращено <i>алгоритм пошуку файлів<i> у папках.</li>
        </ul>
        🛠️ Робота над програмою триває. Надсилайте мені свої пропозиції і ми разом покращимо цей потужний інструмент сортування!
        </p>
        <br>
        <p style='font-size: 10pt; text-align: center;'><i>© 2025 cool_atom. Всі права захищено</i>.</p>
        """
        about_dialog.setText(about_dialog_text)
        about_dialog.setIcon(QMessageBox.Information)
        about_dialog.setStandardButtons(QMessageBox.Ok)
        about_dialog.button(QMessageBox.Ok).setText("Гаразд")
        about_dialog.update_theme(self.is_dark_theme)
        if self.is_dark_theme:
            about_dialog.setStyleSheet("""
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """)
        else:
            about_dialog.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QLabel {
                    background-color: #FFFFFF;
                    color: #444444;
                }
                QPushButton {
                    background-color: #FFFFFF;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                    border: 1px solid #cccccc
                }
                QPushButton:hover {
                    background-color: #EEEEEE;
                }
            """)
        about_dialog.exec()

    def show_user_guide_dialog(self):
        user_guide_dialog = QDialog(self)
        user_guide_dialog.setWindowTitle("Керівництво користувача")
        user_guide_dialog.setWindowFlags(self.windowFlags() |
                            Qt.WindowMinimizeButtonHint |
                            Qt.WindowMaximizeButtonHint |
                            Qt.WindowCloseButtonHint)
        user_guide_dialog.setGeometry(100, 100, 1024, 768)
        user_guide_layout = QVBoxLayout(user_guide_dialog)

        # Updated user guide text with adjusted font sizes and examples
        user_guide_text = """
        <p style='font-size: 20pt;'>Керівництво користувача ASorter</p>
        <p style='font-size: 12pt; text-align: justify;'>Ласкаво просимо до керівництва користувача ASorter! Ця програма створена для зручного та ефективного управління файлами на вашому комп'ютері. Вона допоможе вам організувати файли, зменшити безлад і зробити вашу цифрову роботу більш ефективною.</p>
        <p style='font-size: 14pt; text-align: justify; color: red'>⚠️ УВАГА!!!<p/>
        <p style='font-size: 12pt; text-align: justify;'>Перед початком сортування:
        <br>Сортування файлів змінює їхнє розташування на вашому комп’ютері. Ці зміни не можна скасувати, тому переконайтесь, що ви обрали правильну папку.
        <br>Програма працює на основі вашого рішення, і розробник не несе відповідальності за можливі наслідки, зокрема:
        <ul style="list-style-type: '-'; font-size: 12pt;">
            <li>порушення роботи інших програм,</li>
            <li>втрату доступу до файлів, які були пов’язані з іншими програмами,</li>
            <li>зміну структури важливих системних папок.</li>
        </ul>
        <br>❗ Не рекомендується сортувати:
        <ul style="list-style-type: '-'; font-size: 12pt;">
            <li>системні папки Windows,</li>
            <li>приховані службові файли,</li>
            <li>робочі папки програм, які ви не створювали самостійно.</li>
        </ul></p>
        <p style='font-size: 14pt; text-align: justify; color: red'>Перед сортуванням переконайтесь, що ви працюєте з особистими файлами, які можна безпечно переміщати.</p>
        <p style='font-size: 16pt;'>Основні функції:</p>
        <ul>
            <li style='font-size: 12pt;'><b>📅 В папки за датою:</b> Ця функція сортує файли у папки, названі за датою їх створення, останньої модифікації або датою, знайденою безпосередньо в назві файлу (наприклад, "2023-10-26_photo.jpg" або "20231026_report.pdf").
                <br><i><b>Коли використовувати:</b> Ідеально підходить для папок, що містять файли, які накопичуються хронологічно, наприклад, "Мої документи", "Фотографії з камери" або "Записи зустрічей". Це допоможе швидко знайти всі файли, пов'язані з певним періодом часу.</i>
            </li>
            <li style='font-size: 12pt;'><b>📁 В папки за типом:</b> Ця функція переміщує файли у папки, названі за їхнім розширенням (типом файлу). Наприклад, усі файли ".docx" потраплять у папку "DOCX", а ".pdf" – у папку "PDF".
                <br><i><b>Коли використовувати:</b> Дуже корисна для папок, таких як "Завантаження", де збираються різні типи файлів (документи, зображення, програми, архіви). Допомагає швидко організувати завантаження за категоріями.</i>
            </li>
            <li style='font-size: 12pt;'><b>✨ Оптимальне розміщення:</b> Це комплексна функція, яка поєднує два попередні методи. Спочатку вона сортує всі файли у папки за датою, а потім, всередині кожної датованої папки, сортує файли ще й за їх типом.
                <br><i><b>Коли використовувати:</b> Найкраще підходить для великих, неорганізованих папок, що містять змішані файли, де важлива як хронологія, так і тип файлу. Наприклад, для папки "Мої архіви" або "Робочі проекти", де ви хочете мати чітку структуру: рік/місяць/день/тип файлу.</i>
            </li>
        </ul>
        <p style='font-size: 16pt;'>Як користуватися програмою:</p>
        <ol>
            <li style='font-size: 12pt;'><b>Вибір функції:</b> На головному екрані програми оберіть одну з трьох кнопок сортування, залежно від ваших потреб. Наприклад, обираємо функцію "В папки за датою":</li>
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/in_folders_by_date.png' alt='Сортування за датою' width='600' style="border: 2px solid #888; border-radius: 6px;">
                    <div style="font-size: 12pt; font-style: italic;">Сортування файлів у папки за датою створення</div>
                </div>
            <br>
            <li style='font-size: 12pt;'><b>Вибір папки:</b> У діалоговому вікні, що з'явиться, оберіть папку на вашому комп'ютері, яку ви хочете відсортувати. Будьте уважні, обирайте лише ту папку, вміст якої ви плануєте змінити.</li>
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/unorganized_files_in_selected_folder.png' alt='Несортована папка' width='600'>
                    <div style="font-size: 12pt; font-style: italic;">Папка із невідсортованими файлами</div>
                </div>
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/select_folder_for_file_analysis.png' alt='Вибір папки для сортування' width='600'>                                    
                    <div style="font-size: 12pt; font-style: italic;">Вибір папки для сортування</div>
                </div>
            <br>
            <li style='font-size: 12pt;'><b>Процес сортування:</b> Дочекайтеся завершення процесу сортування. Прогрес виконання буде відображатися в нижній частині головного вікна програми. Ви зможете бачити відсоток завершення операції.</li>
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/view_folder.png' alt='Сортування завершено' width='600'>
                    <div style="font-size: 12pt; font-style: italic;">Процес сортування успішно завершено</div>
                </div>
            <br>
            <li style='font-size: 12pt;'><b>Завершення:</b> Після успішного завершення операції ви отримаєте повідомлення. Ви також зможете автоматично відкрити відсортовану папку для перегляду результатів.</li>
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/organized_by_date_1.png' alt='Сортування за датою' width='600'>
                    <div style="font-size: 12pt; font-style: italic;">Файли відсортовано у папки за датою</div>
                </div>
        </ol>
        <p style='font-size: 16pt;'>Додаткові можливості:</p>
        <ul>
            <li style='font-size: 12pt;'><b>📊 Аналіз файлів:</b> За допомогою цієї функції ви можете отримати візуальну статистику типів файлів у вибраній папці у вигляді кругової діаграми. Це допоможе зрозуміти, які типи файлів переважають у ваших каталогах.
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/select_folder_for_file_analysis.png' alt='Вибір папки для сортування' width='600'>                                    
                    <div style="font-size: 12pt; font-style: italic;">Вибір папки для сортування</div
                </div>
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/file_analysis_completed.png' alt='Результат аналізу' width='600'>                                    
                    <div style="font-size: 12pt; font-style: italic;">Проаналізовані файли в обраній папці</div>
                </div></li>
            <li style='font-size: 12pt;'><b>🌙 Змінити тему:</b> Перемикає інтерфейс програми між світлою та темною темою, дозволяючи налаштувати вигляд програми під ваші особисті вподобання та освітлення.
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/dark_theme.png' alt='Інтерфейс в темній темі' width='600'>
                    <div style="font-size: 12pt; font-style: italic;">Інтерфейс програми в темній темі</div>
                </div>
                <div style="text-align: center; margin: 20px auto;">
                    <img src='assets/light_theme.png' alt='Інтерфейс в тсвітлій темі' width='600'>                                    
                    <div style="font-size: 12pt; font-style: italic;">Інтерфейс програми в світлій темі</div>
                </div></li>
        </ul>

        <p style='font-size: 12pt; text-align: justify;'>Дякуємо за використання ASorter! Сподіваємося, програма буде максимально корисною та ефективною для вас, допомагаючи підтримувати порядок у ваших цифрових файлах.</p>
        """

        text_browser = QTextBrowser(user_guide_dialog)
        text_browser.setHtml(user_guide_text)
        text_browser.setReadOnly(True)
        user_guide_layout.addWidget(text_browser)

        print_button = QPushButton("Друкувати / Зберегти як PDF", user_guide_dialog)
        print_button.clicked.connect(lambda: self.print_dialog(text_browser, "ASorter_User_Guide.pdf"))
        # user_guide_layout.addWidget(print_button, alignment=Qt.AlignRight)

        ok_button = QPushButton("Закрити", user_guide_dialog)
        ok_button.clicked.connect(user_guide_dialog.accept)
        ok_button.setMinimumWidth(120)
        # user_guide_layout.addWidget(ok_button, alignment=Qt.AlignRight)

        button_layout = QHBoxLayout()
        button_layout.setAlignment(Qt.AlignCenter)
        button_layout.addWidget(print_button)
        button_layout.addWidget(ok_button)
        button_layout.setSpacing(30)

        user_guide_layout.addLayout(button_layout)

        if self.is_dark_theme:
            user_guide_dialog.setStyleSheet("""
                QDialog {
                    background-color: #444444;
                    color: #EEEEEE;
                }
                QTextBrowser {
                    background-color: #333333;
                    color: #EEEEEE;
                    border: 1px solid #666666;
                    padding: 10px;
                }
                QScrollBar:vertical {
                    background: none;
                    width: 12px;
                    margin: 0;
                }
                QScrollBar::handle:vertical {
                    background: #888888;
                    border-radius: 5px;
                }
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """)
        else:
            user_guide_dialog.setStyleSheet("""
                QDialog {
                    background-color: #72D4A7;
                    color: #555555;
                }
                QTextBrowser {
                    background-color: #FFFFFF;
                    color: #555555;
                    border: 1px solid #CCCCCC;
                    padding: 10px;
                }
                QScrollBar:vertical {
                    background: none;
                    width: 12px;
                    margin: 0;
                }
                QScrollBar::handle:vertical {
                    background: #ffffff;
                    border-radius: 5px;
                }
                QPushButton {
                    background-color: #FFFFFF;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #eeeeee;
                }
            """)
        user_guide_dialog.exec()

    def show_feedback_dialog(self):
        feedback_dialog = ThemedMessageBox(self)
        feedback_dialog.setWindowTitle("Надіслати відгук або пропозиції")
        feedback_text = """
        <p style='font-size: 20pt; text-align: center;'><b>Я ціную Ваш відгук!</b></p>
        <br>
        <p style='font-size: 12pt; text-align: justify;'>
        Якщо у вас є запитання, пропозиції або ви помітили помилку, будь ласка, зв'яжіться з розробником:
        </p>
        <p style='font-size: 12pt; text-align: left;'>
        📧 <b>Електронна пошта</b>: <a href='mailto:artemkucheriaviy@gmail.com' target='_blank'>artemkucheriaviy@gmail.com</a>
        <br>
        👻 <b>GitHub</b>: <a href='https://github.com/coolatom' target='_blank'>cool_atom/ASorter</a>
        <br>
        💬 <b>Telegram</b>: <a href='https://t.me/kartemo' target='_blank'>@kartemo</a>
        </p>
        <br>
        <p style='font-size: 12pt; text-align: center;'>
        <b>😎 Буду вдячний за зворотній зв'язок!</b>
        </p>
        """
        feedback_dialog.setText(feedback_text)
        feedback_dialog.setIcon(QMessageBox.Information)
        feedback_dialog.setStandardButtons(QMessageBox.Ok)
        feedback_dialog.button(QMessageBox.Ok).setText("Гаразд")
        feedback_dialog.update_theme(self.is_dark_theme)
        if self.is_dark_theme:
            feedback_dialog.setStyleSheet("""
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """)
        else:
            feedback_dialog.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QLabel {
                    background-color: #FFFFFF;
                    color: #444444;
                }
                QPushButton {
                    background-color: #FFFFFF;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                    border: 1px solid #cccccc
                }
                QPushButton:hover {
                    background-color: #EEEEEE;
                }
            """)
        feedback_dialog.exec()

    def show_license_dialog(self):
        license_dialog = QDialog(self)
        license_dialog.setWindowTitle("Ліцензійна Угода та Умови Використання")
        license_dialog.setWindowFlags(self.windowFlags() |
                            Qt.WindowMinimizeButtonHint |
                            Qt.WindowMaximizeButtonHint |
                            Qt.WindowCloseButtonHint)
        license_dialog.setGeometry(100, 100, 1024, 768)
        license_dialog_layout = QVBoxLayout(license_dialog)
        license_dialog_text = """
        <p style='font-size: 12pt; text-align: justify; margin: 10px;'>
        <b>Ліцензійна Угода та Умови Використання ASorter</b>
        <br><br>
        Ласкаво просимо до ASorter! Ця Ліцензійна Угода користувача (далі – «Угода») є юридично обов'язковою угодою між Вами (фізичною або юридичною особою) та Розробником щодо використання програмного забезпечення ASorter (далі – «Програма»). Використання Програми означає Вашу повну згоду з умовами цієї Угоди. Якщо Ви не згодні з умовами цієї Угоди, Ви не маєте права використовувати Програму.
        <br><br>
        <b>1. Надання Ліцензії</b>
        <br>
        Розробник надає Вам невиключну, непередавану, відкличну ліцензію на використання Програми виключно для Ваших особистих некомерційних цілей на одному комп'ютері. Ця ліцензія не надає Вам права на відтворення, розповсюдження, модифікацію, створення похідних робіт, публічне відображення або публічне виконання Програми, за винятком випадків, прямо передбачених цією Угодою.
        <br><br>
        <b>2. Обмеження Використання</b>
        <br>
        Ви не маєте права:
        <ul>
            <li>Зворотньо розробляти, декомпілювати, дизасемблювати або іншим чином намагатися отримати вихідний код Програми.</li>
            <li>Модифікувати, адаптувати, перекладати або створювати похідні роботи на основі Програми.</li>
            <li>Розповсюджувати, публікувати, передавати або субліцензувати Програму.</li>
            <li>Використовувати Програму для будь-яких незаконних або несанкціонованих цілей.</li>
            <li>Використовувати Програму способом, який може пошкодити, вимкнути, перевантажити або погіршити будь-який сервер Розробника або мережі, підключені до будь-якого сервера Розробника.</li>
        </ul>
        <br>
        <b>3. Відмова від Гарантій</b>
        <br>
        ПРОГРАМА НАДАЄТЬСЯ НА УМОВАХ «ЯК Є» БЕЗ ЖОДНИХ ГАРАНТІЙ, ЯВНИХ ЧИ НЕПРЯМИХ, ВКЛЮЧАЮЧИ, АЛЕ НЕ ОБМЕЖУЮЧИСЬ, ГАРАНТІЯМИ ПРИДАТНОСТІ ДЛЯ ПРОДАЖУ, ПРИДАТНОСТІ ДЛЯ КОНКРЕТНОЇ МЕТИ ТА НЕПОРУШЕННЯ ПРАВ ІНШИХ. РОЗРОБНИК НЕ ГАРАНТУЄ, ЩО ФУНКЦІЇ, ЩО МІСТЯТЬСЯ В ПРОГРАМІ, БУДУТЬ БЕЗПЕРЕБІЙНИМИ АБО БЕЗПОМИЛКОВИМИ, ЩО ДЕФЕКТИ БУДУТЬ ВИПРАВЛЕНІ, АБО ЩО ПРОГРАМА АБО СЕРВЕР, ЯКИЙ ЇЇ НАДАЄ, НЕ МІСТИТЬ ВІРУСІВ ЧИ ІНШИХ ШКІДЛИВИХ КОМПОНЕНТІВ.
        <br><br>
        <b>4. Обмеження Відповідальності</b>
        <br>
        В ЖОДНОМУ РАЗІ РОЗРОБНИК НЕ НЕСЕ ВІДПОВІДАЛЬНОСТІ ЗА БУДЬ-ЯКІ ПРЯМІ, НЕПРЯМІ, ВИПАДКОВІ, СПЕЦІАЛЬНІ, ПОБІЧНІ АБО ШТРАФНІ ЗБИТКИ, ВКЛЮЧАЮЧИ, АЛЕ НЕ ОБМЕЖУЮЧИСЬ, ВТРАТУ ПРИБУТКУ, ВТРАТУ ДАНИХ, ПЕРЕРВУ В ДІЯЛЬНОСТІ АБО ІНШІ КОМЕРЦІЙНІ ЗБИТКИ АБО ВТРАТИ, ЩО ВИНИКАЮТЬ ІЗ ВИКОРИСТАННЯ АБО НЕМОЖЛИВОСТІ ВИКОРИСТАННЯ ПРОГРАМИ, НАВІТЬ ЯКЩО РОЗРОБНИКА БУЛО ПОВІДОМЛЕНО ПРО МОЖЛИВІСТЬ ТАКИХ ЗБИТКІВ.
        <br><br>
        <b>5. Припинення</b>
        <br>
        Ця Угода діє до її припинення. Ваші права за цією Угодою автоматично припиняться без попереднього повідомлення від Розробника, якщо Ви не дотримаєтеся будь-яких положень цієї Угоди. Після припинення цієї Угоди Ви повинні негайно припинити будь-яке використання Програми та знищити всі копії Програми, що знаходяться у Вашому володінні або під Вашим контролем.
        <br><br>
        <b>6. Загальні Положення</b>
        <br>
        Ця Угода регулюється та тлумачиться відповідно до законодавства України. Будь-які суперечки, що виникають з цієї Угоди, підлягають виключній юрисдикції судів України.
        <br><br>
        Продовжуючи використовувати ASorter, Ви підтверджуєте, що прочитали, зрозуміли та погоджуєтеся дотримуватися умов цієї Ліцензійної Угоди та Умов Використання.
        </p>
        """
        text_browser = QTextBrowser(license_dialog)
        text_browser.setHtml(license_dialog_text)
        text_browser.setReadOnly(True)
        license_dialog_layout.addWidget(text_browser)

        print_button_l = QPushButton("Друкувати / Зберегти як PDF",  license_dialog)
        print_button_l.clicked.connect(lambda: self.print_dialog(text_browser, "ASorter_User_License.pdf"))

        ok_button_l = QPushButton("Закрити",  license_dialog)
        ok_button_l.clicked.connect( license_dialog.accept)
        ok_button_l.setMinimumWidth(120)

        button_layout = QHBoxLayout()
        button_layout.setAlignment(Qt.AlignCenter)
        button_layout.addWidget(print_button_l)
        button_layout.addWidget(ok_button_l)
        button_layout.setSpacing(30)

        license_dialog_layout.addLayout(button_layout)

        if self.is_dark_theme:
            license_dialog.setStyleSheet("""
                QDialog {
                    background-color: #444444;
                    color: #EEEEEE;
                }
                QTextBrowser {
                    background-color: #333333;
                    color: #EEEEEE;
                    border: 1px solid #666666;
                    padding: 10px;
                }
                QScrollBar:vertical {
                    background: none;
                    width: 12px;
                    margin: 0;
                }
                QScrollBar::handle:vertical {
                    background: #888888;
                    border-radius: 5px;
                }
                QPushButton {
                    background-color: #777777;
                    color: #EEEEEE;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #999999;
                }
            """)
        else:
            license_dialog.setStyleSheet("""
                QDialog {
                    background-color: #72D4A7;
                    color: #555555;
                }
                QTextBrowser {
                    background-color: #FFFFFF;
                    color: #555555;
                    border: 1px solid #CCCCCC;
                    padding: 10px;
                }
                QScrollBar:vertical {
                    background: none;
                    width: 12px;
                    margin: 0;
                }
                QScrollBar::handle:vertical {
                    background: #444444;
                    border-radius: 5px;
                }
                QPushButton {
                    background-color: #FFFFFF;
                    color: #444444;
                    border-radius: 5px;
                    padding: 10px;
                    border: none;
                    font: 12pt;
                }
                QPushButton:hover {
                    background-color: #eeeeee;
                }
            """)
        license_dialog.exec()

    def print_dialog(self, browser, default_filename="ASorter_Document.pdf"):
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)  # Optional: set to NativeFormat for real printing
        path, _ = QFileDialog.getSaveFileName(self, "Зберегти як PDF", default_filename, "PDF Files (*.pdf)")
        if not path:
            return
        printer.setOutputFileName(path)
        browser.print_(printer)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FileManagerApp()
    window.show()
    sys.exit(app.exec())