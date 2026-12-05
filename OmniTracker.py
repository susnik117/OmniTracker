from io import StringIO
from PyQt6.QtWidgets import QMainWindow, QListWidgetItem, QApplication, QMessageBox, QColorDialog
from PyQt6.QtGui import QColor, QBrush, QTextCharFormat
from PyQt6.QtCore import QTime, QDate, Qt
from PyQt6 import uic
import sqlite3
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from instruments import Todo, Diary, Schedule, Settings
from sql_database import SQLManager


class OmniTracker(QMainWindow):
    """Класс, выполняющий функционал приложения"""

    # ================================ ИНИЦИАЛИЗАЦИЯ ==================================
    def __init__(self):
        super().__init__()
        with open('OmniTracker.ui', 'r', encoding='utf8') as f:
            ui_data = f.read()
            uic.loadUi(StringIO(ui_data), self)
        self.setFixedHeight(677)
        self.setFixedWidth(791)
        self.setWindowTitle('OmniTracker')
        self.today_weekday = str(QDate.currentDate().dayOfWeek())
        self.todays = QDate.currentDate()
        self.qtoday = QDate.toString(self.todays, 'dd-MM-yyyy')
        self.date.setText(f'{self.qtoday}')
        self.week_offset = 0  # для выбора недели в графиках
        self.is_plus_ready = False
        db = SQLManager()
        self.con = db.con
        self.cur = db.cur  # курсор
        self.current_settings = Settings(*self.cur.execute('SELECT * FROM settings').fetchone())
        self.todo_plus.hide()
        self.diary_plus.hide()
        self.schedule_plus.hide()

        self.windows = [self.general, self.todo, self.todo_2, self.diary, self.diary_2, self.schedule, self.schedule_2,
                        self.settings, self.settings_crits, self.settings_quotes]
        # все окна в один лист, чтобы можно было легко их открывать/перемещать

        self.days = [self.monday, self.tuesday, self.wednesday, self.thursday, self.friday, self.saturday, self.sunday]
        # все дни из ежедневника в один лист

        for wind in self.windows:
            wind.move(0, 0)

        if not self.current_settings.is_quotes_on:  # если цитаты отключены
            self.phylosophy_browser.hide()
            self.listView_2.move(self.listView_2.x(), self.listView_2.y() - 91)
            self.listView_2.resize(791, 621)
            self.today_list.move(self.today_list.x(), self.today_list.y() - 91)
            self.today_list.resize(301, 441)
            self.prev_week_btn.move(self.prev_week_btn.x(), self.prev_week_btn.y() - 91)
            self.next_week_btn.move(self.next_week_btn.x(), self.next_week_btn.y() - 91)
            self.week_label.move(self.week_label.x(), self.week_label.y() - 91)
            self.date.move(self.date.x(), self.date.y() - 91)
            self.label_5.move(self.label_5.x(), self.label_5.y() - 91)

        self.crits = [self.criterion1, self.criterion2, self.criterion3, self.criterion4, self.criterion5]  # список
        # всех полей для критериев

        for i, crit in enumerate(self.crits):
            crit.hide()

        self.old_task_todo = None
        self.old_task_diary = None
        self.old_task_schedule = None

        self.description_todo_2.setReadOnly(True)
        self.description_diary_2.setReadOnly(True)
        self.description_schedule_2.setReadOnly(True)

        self.refresh_criterion_sorting()
        # -------------Привязка меню---------------
        self.menu.aboutToShow.connect(lambda: self.menu_clicked('g'))
        self.menu_2.aboutToShow.connect(lambda: self.menu_clicked('t2'))
        self.menu_3.aboutToShow.connect(lambda: self.menu_clicked('d2'))
        self.menu_4.aboutToShow.connect(lambda: self.menu_clicked('sch2'))
        self.menu_5.aboutToShow.connect(lambda: self.menu_clicked('se'))

        # --------------Привязка кнопок---------------------
        self.color_for_day.clicked.connect(self.set_date_color)

        self.todobtn_diary.clicked.connect(lambda: self.open('t'))
        self.todobtn_schedule.clicked.connect(lambda: self.open('t'))
        self.diarybtn_todo.clicked.connect(lambda: self.open('d'))  # для перемещения между инструментами в вкладках "+"
        self.diarybtn_schedule.clicked.connect(lambda: self.open('d'))
        self.schedulebtn_todo.clicked.connect(lambda: self.open('sch'))
        self.schedulebtn_diary.clicked.connect(lambda: self.open('sch'))

        self.todobtn_diary_3.clicked.connect(lambda: self.open('t2'))
        self.todobtn_schedule_2.clicked.connect(lambda: self.open('t2'))
        self.diarybtn_todo_2.clicked.connect(lambda: self.open('d2'))
        self.diarybtn_schedule_2.clicked.connect(lambda: self.open('d2'))
        self.schedulebtn_todo_2.clicked.connect(lambda: self.open('sch2'))
        self.schedulebtn_diary_3.clicked.connect(lambda: self.open('sch2'))

        self.plus_to_normal_todo.clicked.connect(lambda: self.open('t2'))  # для перемещения между окнами "+" и обычным
        self.plus_to_normal_diary.clicked.connect(lambda: self.open('d2'))
        self.plus_to_normal_schedule.clicked.connect(lambda: self.open('sch2'))

        self.normal_to_plus_todo.clicked.connect(lambda: self.open('t'))
        self.normal_to_plus_diary.clicked.connect(lambda: self.open('d'))
        self.normal_to_plus_schedule.clicked.connect(lambda: self.open('sch'))

        self.plus_btn.clicked.connect(lambda: self.open('p'))  # для кнопки "+" на глав. панеле
        self.todo_plus.clicked.connect(lambda: self.open('t'))
        self.diary_plus.clicked.connect(lambda: self.open('d'))
        self.schedule_plus.clicked.connect(lambda: self.open('sch'))

        self.addbtn_todo.clicked.connect(self.todo_add)  # для добавления задач в инструменты
        self.addbtn_diary.clicked.connect(self.diary_add)
        self.addbtn_schedule.clicked.connect(self.schedule_add)

        self.cb_todo.stateChanged.connect(lambda: self.show_tasks('t'))  # для показа задач в окне "+"
        self.cb_diary.stateChanged.connect(lambda: self.show_tasks('d'))
        self.show_all_tasks_diary.stateChanged.connect(lambda: self.show_tasks('d22'))
        self.rb_schedule.toggled.connect(lambda: self.show_tasks('sch'))
        self.show_tasks_for_this_day.toggled.connect(lambda: self.show_tasks('sch'))
        self.calendarWidget.clicked.connect(lambda: self.show_tasks('sch'))
        self.calendarWidget_2.clicked.connect(lambda: self.show_tasks('sch2'))
        self.show_all_tasks_schedule.stateChanged.connect(lambda: self.show_tasks('sch2'))
        self.delbtn_todo.clicked.connect(lambda: self.delete_tasks('t'))  # для удаления задач
        self.delbtn_todo_2.clicked.connect(lambda: self.delete_tasks('t2'))
        self.delbtn_diary.clicked.connect(lambda: self.delete_tasks('d'))
        self.delbtn_diary_2.clicked.connect(lambda: self.delete_tasks('d2'))
        self.delbtn_schedule.clicked.connect(lambda: self.delete_tasks('sch'))
        self.delbtn_schedule_2.clicked.connect(lambda: self.delete_tasks('sch2'))

        self.complete_todo.clicked.connect(lambda: self.complete('t'))  # для выполнения задач
        self.complete_diary.clicked.connect(lambda: self.complete('d'))
        self.cancel_diary.clicked.connect(lambda: self.complete('d22'))  # отмена выполнения в ежедневнике
        self.complete_schedule.clicked.connect(lambda: self.complete('sch'))

        self.changebtn_todo.clicked.connect(  # для изменения задач
            lambda: self.redo('t', self.tasks_todo.currentItem().text())
            if self.tasks_todo.currentItem() is not None
            else QMessageBox.warning(self, 'Изменение', 'Задача не выбрана!'))
        self.changebtn_diary.clicked.connect(
            lambda: self.redo('d', self.tasks_diary.currentItem().text())
            if self.tasks_diary.currentItem() is not None
            else QMessageBox.warning(self, 'Изменение', 'Задача не выбрана!'))
        self.changebtn_schedule.clicked.connect(
            lambda: self.redo('sch', self.tasks_schedule.currentItem().text())
            if self.tasks_schedule.currentItem() is not None
            else QMessageBox.warning(self, 'Изменение', 'Задача не выбрана!'))

        self.confirm_settings.clicked.connect(self.update_settings)  # настройки
        self.redact_crits_btn.clicked.connect(lambda: self.open('se2'))
        self.add_crit_btn.clicked.connect(self.add_or_redo_crit)
        self.clear_crits_btn.clicked.connect(lambda: self.fill_or_defill_lineedits_settings(0, 1))
        self.del_crit_btn.clicked.connect(self.del_crit)
        self.redact_quotes_btn.clicked.connect(lambda: self.open('se3'))
        self.add_quote_btn.clicked.connect(self.add_or_redo_quote)
        self.del_quote_btn.clicked.connect(self.del_quote)
        self.clear_quotes.clicked.connect(lambda: self.fill_or_defill_lineedits_settings(0, 0))

        self.exist_tasks_todo.itemClicked.connect(lambda: self.show_crits('t'))  # для регистрации нажатий по листам
        self.tasks_todo.itemClicked.connect(lambda: self.show_crits('t2'))
        self.exist_tasks_diary.itemClicked.connect(lambda: self.show_crits('d'))
        self.tasks_diary.itemClicked.connect(lambda: self.show_crits('d2'))
        self.exist_tasks_schedule.itemClicked.connect(lambda: self.show_crits('sch'))
        self.tasks_schedule.itemClicked.connect(lambda: self.show_crits('sch2'))
        self.criterions_redact.itemClicked.connect(lambda: self.fill_or_defill_lineedits_settings(1, 1))
        self.quotes_redact.itemClicked.connect(lambda: self.fill_or_defill_lineedits_settings(1, 0))

        self.sort_by_todo.currentTextChanged.connect(lambda: self.show_tasks('t2'))
        self.sort_by_schedule.currentTextChanged.connect(lambda: self.show_tasks('sch2'))

        self.clear_btn_todo.clicked.connect(lambda: self.clear_crits('t'))
        self.clear_btn_diary.clicked.connect(lambda: self.clear_crits('d'))
        self.clear_btn_schedule.clicked.connect(lambda: self.clear_crits('sch'))

        self.create_new_task_todo.clicked.connect(lambda: self.new_task('t'))
        self.create_new_task_diary.clicked.connect(lambda: self.new_task('d'))
        self.create_new_task_schedule.clicked.connect(lambda: self.new_task('sch'))
        self.create_new_quote.clicked.connect(lambda: self.new_crit_or_quote(''))
        self.create_new_criterion.clicked.connect(lambda: self.new_crit_or_quote('crit'))
        # --------------------------Графики---------------------------------------

        if self.current_settings.is_graph_on:  # проверка на то, что графики включены
            if self.current_settings.is_quotes_on:
                self.current_graph = self.make_graph(self.general, 0, 90, 487, 348)
            else:
                self.current_graph = self.make_graph(self.general, 0, 2, 487, 439)
            self.prev_week_btn.setText('<-')
            self.prev_week_btn.clicked.connect(self.prev_week)
            self.next_week_btn.setText('->')
            self.next_week_btn.clicked.connect(self.next_week)
        else:
            self.prev_week_btn.hide()
            self.next_week_btn.hide()
            self.week_label.hide()
            # передвигаем виджеты
            self.today_list.move(self.today_list.x() - 365, self.today_list.y())
            self.today_list.resize(525, 430)
            self.label_5.move(self.label_5.x() - 243, self.label_5.y())
            self.date.move(self.date.x() - 243, self.date.y())

    # =========================== ФУНКЦИИ ==========================================

    def open(self, window):  # открывает вкладки
        for wind in self.windows:
            wind.hide()

        for crit in self.crits:
            crit.hide()

        self.cb_todo.setChecked(False)
        self.rb_schedule.setChecked(False)
        self.cb_diary.setChecked(False)
        self.show_all_tasks_diary.setChecked(False)
        self.show_all_tasks_schedule.setChecked(False)

        self.exist_tasks_todo.clear()
        self.exist_tasks_diary.clear()
        self.exist_tasks_schedule.clear()

        self.todo_plus.hide()
        self.diary_plus.hide()
        self.schedule_plus.hide()

        self.crits_todo.clear()
        self.days_diary.clear()
        self.crits_schedule.clear()

        self.description_todo_2.clear()
        self.description_diary_2.clear()
        self.description_schedule_2.clear()

        match window:
            case 'g':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.general.show()
                self.today_list.clear()
                self.today_list.addItem('\n\n')
                diary_tasks = self.cur.execute("""SELECT name, date_of_complete, days_of_week FROM diary""").fetchall()
                schedule_tasks = self.cur.execute("""SELECT name, date FROM schedule """).fetchall()
                for t in schedule_tasks:  # задачи из планировщика
                    # проверяем на то, что сегодня -- тот день, в которую должна высвечиваться задача
                    task = Schedule(*t)
                    if self.todays == QDate.fromString(task.date, 'dd-MM-yyyy'):
                        ttt = QListWidgetItem(task.name)
                        font = ttt.font()
                        font.setPointSize(12)  # размер в пунктах
                        font.setBold(True)  # полужирный
                        ttt.setFont(font)
                        self.today_list.addItem(ttt)

                for t in diary_tasks:  # задачи из ежедневника
                    task = Diary(*t)
                    # проверяем на то, что сегодня -- тот день недели, в которую должна высвечиваться задача
                    if self.today_weekday in task.days_of_week and task.date_of_complete != self.qtoday:
                        self.today_list.addItem(task.name)

                if not self.current_settings.is_quotes_on:  # проверка на то, что цитаты выключены
                    self.phylosophy_browser.hide()
                else:
                    self.phylosophy_browser.show()
            case 't':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.todo.show()
                if self.current_settings.is_crits_on:
                    crits_db = self.cur.execute('SELECT name FROM criterions ORDER BY id')
                    self.tasks_criterions_todo.clear()
                    for i, crit in zip(crits_db, self.crits):
                        self.tasks_criterions_todo.addItem(i[0])
                        crit.show()
                        self.tasks_criterions_todo.addItem('\n')
            case 't2':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.todo_2.show()
                self.show_tasks('t2')
            case 'd':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.diary.show()
                self.show_tasks('d')
            case 'd2':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.diary_2.show()
                self.show_tasks('d2')
            case 'sch':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.schedule.show()
                self.apply_date_colors()
                if self.current_settings.is_crits_on:
                    crits_db = self.cur.execute('SELECT name FROM criterions ORDER BY id')
                    self.tasks_criterions_schedule.clear()
                    for line, crit in zip(crits_db, self.crits):
                        self.tasks_criterions_schedule.addItem(line[0])
                        crit.show()
                        self.tasks_criterions_schedule.addItem('\n')
            case 'sch2':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.schedule_2.show()
                self.apply_date_colors()
                self.show_tasks('sch2')
            case 'se':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.settings.show()
                self.is_crits_on.setChecked(True) if self.current_settings.is_crits_on \
                    else self.is_crits_on.setChecked(False)
                self.redact_crits_btn.hide() if not self.is_crits_on.isChecked() else self.redact_crits_btn.show()

                self.is_quotes_on.setChecked(True) if self.current_settings.is_quotes_on \
                    else self.is_quotes_on.setChecked(False)
                self.redact_quotes_btn.hide() if not self.is_quotes_on.isChecked() \
                    else self.redact_quotes_btn.show()

                self.is_graph_on.setChecked(True) if self.current_settings.is_graph_on \
                    else self.is_graph_on.setChecked(False)

            case 'se2':  # редактирование критериев
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.settings_crits.show()
                self.criterions_redact.clear()
                crits = self.cur.execute("""SELECT * FROM criterions ORDER BY id""").fetchall()
                for c in crits:
                    self.criterions_redact.addItem(f'{c[1]} ({int(c[2]) + 1} - {c[3]})')
            case 'se3':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.settings_quotes.show()
                self.quotes_redact.clear()
                quotes = self.cur.execute("SELECT * FROM phylosophy").fetchall()
                for i, q in enumerate(quotes):
                    qq = ' '.join(q)
                    self.quotes_redact.addItem(f'{i + 1}. {str(qq)[:42]}...')
            case 'p':
                self.old_task_todo = None
                self.old_task_diary = None
                self.old_task_schedule = None
                self.open('g')
                if not self.is_plus_ready:
                    self.todo_plus.show()
                    self.diary_plus.show()
                    self.schedule_plus.show()
                    self.is_plus_ready = True
                else:
                    self.todo_plus.hide()
                    self.diary_plus.hide()
                    self.schedule_plus.hide()
                    self.is_plus_ready = False

    # -----------------------------Функции для добавления задач----------------------

    def todo_add(self):
        """Добавить задачу в задачник"""
        if not self.name_todo.text():
            QMessageBox.warning(self, 'Ошибка ввода', "У задачи нет имени!")
            return
        descr = self.description_todo.toPlainText() if self.description_todo.toPlainText() else ''
        try:
            if self.current_settings.is_crits_on:
                fnum = self.criterion1.text().strip() or 0
                snum = self.criterion2.text().strip() or 0
                tnum = self.criterion3.text().strip() or 0
                frnum = self.criterion4.text().strip() or 0
                fvnum = self.criterion5.text().strip() or 0

                if not all(not x or str(x).isdigit() for x in [fnum, snum, tnum, frnum, fvnum]):
                    QMessageBox.warning(self, 'Ошибка ввода', 'В вводе критериев обнаружены не-цифры!')
                    return
                fnum = int(fnum)
                snum = int(snum)
                tnum = int(tnum)
                frnum = int(frnum)
                fvnum = int(fvnum)
                if all(not x for x in [fnum, snum, tnum, frnum, fvnum]):
                    QMessageBox.warning(self, 'Ошибка ввода',
                                        'Хотя-бы один критерий должен быть равен положительному целому значению!')
                    return
                crits = self.cur.execute("""SELECT min, max FROM criterions ORDER BY id""").fetchall()
                values = [int(widget.text().strip() or 0) for widget in self.crits[:len(crits)]]
                values.extend([0] * (5 - len(values)))
                fnum, snum, tnum, frnum, fvnum = values
                for value, (min_value, max_value) in zip(values, crits):
                    if value != 0 and not min_value <= value <= max_value:
                        QMessageBox.warning(self, 'Ошибка ввода', f'В критерии нужно вводить цифры в промежутке '
                                                                  f'от {min_value + 1} до {max_value}!')
                        return
                if all(not x for x in values):
                    QMessageBox.warning(
                        self,
                        'Ошибка ввода',
                        'Хотя бы один критерий должен быть равен положительному целому значению!'
                    )
                    return
                if self.old_task_todo is not None:
                    answer = QMessageBox.question(self, 'Изменение',
                                                  f'Вы точно хотите изменить задачу {self.old_task_todo}?',
                                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                    if answer == QMessageBox.StandardButton.Yes:
                        self.cur.execute('DELETE FROM todo WHERE name = ?', (self.old_task_todo,))
                    elif answer != QMessageBox.StandardButton.Yes:
                        return
                summa = sum(values)
                task = Todo(self.name_todo.text(), fnum, snum, tnum, frnum, fvnum, summa, descr)
                self.cur.execute("""INSERT INTO todo(name, crit1, crit2, crit3, crit4, crit5, summa, description)
            VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
                                 (task.name, task.crit1, task.crit2, task.crit3, task.crit4, task.crit5, task.summa,
                                  task.description))
            else:
                task = Todo(self.name_todo.text(), descr)
                if self.old_task_todo is not None:
                    answer = QMessageBox.warning(self, 'Изменение',
                                                 f'Вы точно хотите изменить задачу {self.old_task_todo}?',
                                                 QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                    if answer == QMessageBox.StandardButton.Yes:
                        self.cur.execute('DELETE FROM todo WHERE name = ?', (self.old_task_todo,))
                    elif answer != QMessageBox.StandardButton.Yes:
                        return
                self.cur.execute("""INSERT INTO todo(name, description) VALUES(?, ?)""",
                                 (task.name, task.description))
        except sqlite3.IntegrityError:
            if self.current_settings.is_crits_on:
                answer = QMessageBox.question(self, 'Добавление',
                                              f'Задача с именем {task.name} уже существует.'
                                              f' Вы хотите переписать её?',
                                              QMessageBox.StandardButton.Yes |
                                              QMessageBox.StandardButton.No)
                if answer != QMessageBox.StandardButton.Yes:
                    return
                self.cur.execute("""UPDATE todo 
                SET crit1 = ?, crit2 = ?, crit3 = ?, crit4 = ?, crit5 = ?, summa = ?, description = ? WHERE name = ?""",
                                 (task.crit1, task.crit2, task.crit3, task.crit4, task.crit5, task.summa,
                                  task.description, task.name))
            else:
                self.cur.execute("""UPDATE todo SET description = ? WHERE name = ?""",
                                 (task.description, task.name))
        except ValueError:
            QMessageBox.warning(self, 'Ошибка ввода', 'Критерии должны содержать целые числа!')
            return
        self.name_todo.clear()
        self.description_todo.clear()
        self.old_task_todo = None
        for crit in self.crits:
            crit.clear()
        if self.cb_todo.isChecked():
            self.show_tasks('t')
        self.con.commit()

    def diary_add(self):
        """Добавить задачу в ежедневник"""
        if not self.name_diary.text():
            QMessageBox.warning(self, 'Ошибка ввода', "У задачи нет имени!")
            return

        if not any(x for x in self.days if x.isChecked()):
            QMessageBox.warning(self, 'Ошибка ввода', "Выберите хоть один день!")
            return
        descr = self.description_diary.toPlainText() if self.description_diary.toPlainText() else ''
        time = self.timeEdit_diary.time().toString('HH:mm')
        try:
            if self.old_task_diary is not None:
                answer = QMessageBox.question(self, 'Изменение',
                                              f'Вы точно хотите изменить задачу {self.old_task_diary}?',
                                              QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if answer == QMessageBox.StandardButton.Yes:
                    self.cur.execute('DELETE FROM diary WHERE name = ?', (self.old_task_diary,))
                elif answer != QMessageBox.StandardButton.Yes:
                    return
            days_active = ''.join(['1' if self.monday.isChecked() else '', '2' if self.tuesday.isChecked() else '',
                                   '3' if self.wednesday.isChecked() else '', '4' if self.thursday.isChecked() else '',
                                   '5' if self.friday.isChecked() else '', '6' if self.saturday.isChecked() else '',
                                   '7' if self.sunday.isChecked() else ''])  # проверяем, в какие дни активна задача
            task = Diary(self.name_diary.text(), '', days_active, descr,  time)
            self.cur.execute("""INSERT INTO diary(name, days_of_week, description, time) VALUES(?, ?, ?, ?)""",
                             (task.name, task.days_of_week, task.description, task.time))
            self.con.commit()
        except sqlite3.IntegrityError:
            answer = QMessageBox.question(self, 'Добавление',
                                          f'Задача с именем {self.name_diary.text()} уже существует.'
                                          f' Вы хотите переписать её?', QMessageBox.StandardButton.Yes |
                                          QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.cur.execute("""UPDATE diary SET days_of_week = ?, description = ?, time = ? WHERE name = ?""",
                             (task.days_of_week, task.description, task.time, task.name))
        if self.cb_diary.isChecked():
            self.show_tasks('d')
        self.con.commit()
        self.description_diary.clear()
        self.name_diary.clear()
        for i in self.days:
            i.setChecked(False)

    def schedule_add(self):
        """Добавить задачу в планировщк"""
        if not self.name_schedule.text():
            QMessageBox.warning(self, 'Ошибка ввода', 'Имя не введено!')
            return

        if not self.calendarWidget.selectedDate():
            QMessageBox.warning(self, 'Ошибка ввода', 'Выберите дату для задачи!')
            return
        descr = self.description_schedule.toPlainText() if self.description_schedule.toPlainText() else ''
        try:
            date = self.calendarWidget.selectedDate().toString('dd-MM-yyyy')
            time = self.timeEdit_schedule.time().toString('HH:mm')
            if self.current_settings.is_crits_on:
                fnum = self.criterion1.text().strip() or 0
                snum = self.criterion2.text().strip() or 0
                tnum = self.criterion3.text().strip() or 0
                frnum = self.criterion4.text().strip() or 0
                fvnum = self.criterion5.text().strip() or 0

                if not all(not x or str(x).isdigit() for x in [fnum, snum, tnum, frnum, fvnum]):
                    QMessageBox.warning(self, 'Ошибка ввода', 'В вводе критериев обнаружены не-цифры!')
                    return
                fnum = int(fnum)
                snum = int(snum)
                tnum = int(tnum)
                frnum = int(frnum)
                fvnum = int(fvnum)

                crits = self.cur.execute("""SELECT min, max FROM criterions ORDER BY id""").fetchall()
                values = [int(widget.text().strip() or 0) for widget in self.crits[:len(crits)]]
                values.extend([0] * (5 - len(values)))
                fnum, snum, tnum, frnum, fvnum = values
                for value, (min_value, max_value) in zip(values, crits):
                    if value != 0 and not min_value <= value <= max_value:
                        QMessageBox.warning(self, 'Ошибка ввода', f'В критерии нужно вводить цифры в промежутке '
                                                                  f'от {min_value + 1} до {max_value}!')
                        return

                if not all(not x or str(x).isdigit() for x in [fnum, snum, tnum, frnum, fvnum]):
                    QMessageBox.warning(self, 'Ошибка ввода', 'В вводе критериев обнаружены не-цифры!')
                    return

                if all(not x for x in [fnum, snum, tnum, frnum, fvnum]):
                    QMessageBox.warning(self, 'Ошибка ввода',
                                        'Хотя-бы один критерий должен быть равен положительному целому значению!')
                    return

                if self.old_task_schedule is not None:
                    answer = QMessageBox.question(self, 'Изменение',
                                                  f'Вы точно хотите изменить задачу {self.old_task_schedule}?',
                                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                    if answer == QMessageBox.StandardButton.Yes:
                        self.cur.execute('DELETE FROM schedule WHERE name = ?', (self.old_task_schedule,))
                    elif answer != QMessageBox.StandardButton.Yes:
                        return

                if self.todays > self.calendarWidget.selectedDate():  # проверяем, назначается задача ли в прошлое
                    reply = QMessageBox.question(self, 'Добавление', 'Задача назначается в прошлое. '
                                                                     'За её выполнение дастся только половина от изначальной суммы баллов. Назначить всё равно?',
                                                 QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                    if reply != QMessageBox.StandardButton.Yes:
                        return

                summa = fnum + snum + tnum + frnum + fvnum  # сумма всех баллов
                task = Schedule(self.name_schedule.text(), date, time, fnum, snum, tnum, frnum, fvnum, summa, descr)
                self.cur.execute(
                    """INSERT INTO schedule(name, date, time, crit1, crit2, crit3, crit4, crit5, summa, description)
        VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", (task.name, task.date, task.time,
                                                  task.crit1, task.crit2, task.crit3, task.crit4, task.crit5,
                                                  task.summa, task.description))

            else:
                task = Schedule(self.name_schedule.text(), date, time, descr)
                if self.old_task_schedule is not None:
                    answer = QMessageBox.question(self, 'Изменение',
                                                  f'Вы точно хотите изменить задачу {self.old_task_schedule}?',
                                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                    if answer == QMessageBox.StandardButton.Yes:
                        self.cur.execute('DELETE FROM schedule WHERE name = ?', (self.old_task_schedule,))
                    elif answer != QMessageBox.StandardButton.Yes:
                        return
                self.cur.execute("INSERT INTO schedule(name, date, time, description) VALUES(?, ?, ?, ?)",
                                 (task.name, task.date, task.time, task.description))

        except sqlite3.IntegrityError:
            if self.current_settings.is_crits_on:
                answer = QMessageBox.question(self, 'Добавление',
                                              f'Задача с именем {task.name} уже существует.'
                                              f' Вы хотите переписать её?', QMessageBox.StandardButton.Yes |
                                              QMessageBox.StandardButton.No)
                if answer != QMessageBox.StandardButton.Yes:
                    return
                self.cur.execute("""UPDATE schedule SET date = ?, time = ?, 
                crit1 = ?, crit2 = ?, crit3 = ?, crit4 = ?, crit5 = ?, summa = ?, description = ? WHERE name = ?""",
                                 (task.date, task.time, task.crit1, task.crit2, task.crit3, task.crit4, task.crit5,
                                  task.summa,
                                  task.description, task.name))
            else:
                self.cur.execute("""UPDATE schedule SET date = ?, time = ?, description = ? WHERE name = ?""",
                                 (task.date, task.time, task.description, task.name))
        except ValueError:
            QMessageBox.warning(self, 'Ошибка ввода', 'Критерии должны содержать целые числа!')
            return
        self.con.commit()
        self.name_schedule.clear()
        self.description_schedule.clear()
        for crit in self.crits:
            crit.clear()
        self.timeEdit_schedule.setTime(QTime(0, 0))
        if self.rb_schedule.isChecked():
            self.show_tasks('sch')

    # ------------------------------Показать задачи/критерии----------------------------------------------------

    def show_tasks(self, tool_type):
        """Показать уже существующие задачи с их критериями"""
        if 't' in tool_type:  # если выбран задачник
            choise = self.crit_dict[self.sort_by_todo.currentText()]
            rdr_todo = self.cur.execute(f'''SELECT name, summa FROM todo ORDER BY {choise} DESC''').fetchall() \
                if choise != 'name' else self.cur.execute(f'''SELECT name, summa FROM todo 
                                                                        ORDER BY {choise}''').fetchall()
            if tool_type == 't':
                if self.cb_todo.isChecked():
                    self.exist_tasks_todo.clear()
                    if self.current_settings.is_crits_on:
                        for task in rdr_todo:
                            name = ''.join(task[0])
                            summa = ''.join(str(task[1]))
                            self.exist_tasks_todo.addItem(f'{name} ({summa})')
                    else:
                        for task in rdr_todo:
                            name = ''.join(task[0])
                            self.exist_tasks_todo.addItem(name)
                else:
                    self.exist_tasks_todo.clear()

            elif tool_type == 't2':
                self.tasks_todo.clear()
                if self.current_settings.is_crits_on:
                    for task in rdr_todo:
                        name = ''.join(task[0])
                        summa = ''.join(str(task[1]))
                        self.tasks_todo.addItem(f'{name} ({summa})')
                else:
                    for task in rdr_todo:
                        name = ''.join(task[0])
                        self.tasks_todo.addItem(f'{name}')

        elif 'd' in tool_type:  # если выбран ежедневник
            rdr_diary = self.cur.execute('''SELECT name, date_of_complete, days_of_week, time FROM diary
                                                                                    ORDER BY name DESC''').fetchall()
            if tool_type == 'd':  # если это "+"
                if self.cb_diary.isChecked():
                    self.exist_tasks_diary.clear()
                    for task in rdr_diary:
                        self.exist_tasks_diary.addItem(f'{task[0]}\n  {task[3]}')
                else:
                    self.exist_tasks_diary.clear()

            elif tool_type == 'd2':  # если это обычное окно
                self.tasks_diary.clear()
                for task in rdr_diary:
                    if (task[1] == self.todays.toString('dd-MM-yyyy')  # проверяем, что эта задача на сегодня и она
                            and str(QDate.currentDate().dayOfWeek()) in task[2]):  # выполнена
                        item = QListWidgetItem(f'{task[0]}\n  {task[3]}')
                        item.setForeground(QBrush(QColor("gray")))
                        font = item.font()
                        font.setPointSize(7)  # размер шрифта
                        item.setFont(font)

                        self.tasks_diary.addItem(item)
                    elif str(QDate.currentDate().dayOfWeek()) in task[2]:
                        self.tasks_diary.addItem(f'{task[0]}\n  {task[3]}')

            elif tool_type == 'd22':  # показать все задачи в основном окне
                self.tasks_diary.clear()
                if self.show_all_tasks_diary.isChecked():
                    for task in rdr_diary:
                        if task[1] == self.qtoday or self.today_weekday not in task[2]:
                            item = QListWidgetItem(f'{task[0]}\n {task[3]}')
                            item.setForeground(QBrush(QColor("gray")))

                            font = item.font()
                            font.setPointSize(7)  # размер шрифта
                            item.setFont(font)

                            self.tasks_diary.addItem(item)
                        else:
                            self.tasks_diary.addItem(task[0])

                else:
                    self.tasks_diary.clear()
                    self.show_tasks('d2')

        elif 'sch' in tool_type:  # если это планировщик
            choise = self.crit_dict[self.sort_by_schedule.currentText()]
            rdr_schedule = self.cur.execute(f'''SELECT name, time, date, summa FROM schedule 
                    ORDER BY {choise} DESC''').fetchall() if choise != 'name' \
                else self.cur.execute(f'''SELECT name, time, date, summa FROM schedule ORDER BY {choise}''').fetchall()

            if tool_type == 'sch':  # если это окно "+"
                self.exist_tasks_schedule.clear()
                if self.rb_schedule.isChecked():
                    self.show_tasks_for_this_day.setChecked(False)
                    if self.current_settings.is_crits_on:
                        for task in rdr_schedule:
                            name = ''.join(task[0])
                            time = ''.join(task[1])
                            summa = ''.join(str(task[3]))
                            self.exist_tasks_schedule.addItem(f'{name} ({summa})\n  {time}')
                    else:
                        for task in rdr_schedule:
                            name = ''.join(task[0])
                            time = ''.join(task[1])
                            self.exist_tasks_schedule.addItem(f'{name}\n  {time}')

                elif self.show_tasks_for_this_day.isChecked():
                    self.rb_schedule.setChecked(False)
                    selected = self.calendarWidget.selectedDate()
                    if self.current_settings.is_crits_on:
                        for task in rdr_schedule:
                            if QDate.fromString(task[2], 'dd-MM-yyyy') == selected:
                                name = ''.join(task[0])
                                time = ''.join(task[1])
                                summa = ''.join(str(task[3]))
                                self.exist_tasks_schedule.addItem(f'{name} ({summa})\n  {time}')
                    else:
                        for task in rdr_schedule:
                            if QDate.fromString(task[2], 'dd-MM-yyyy') == selected:
                                name = ''.join(task[0])
                                time = ''.join(task[1])
                                self.exist_tasks_schedule.addItem(f'{name}\n  {time}')

            elif tool_type == 'sch2':  # если это обычное окно
                self.tasks_schedule.clear()
                selected = self.calendarWidget_2.selectedDate()
                if not self.show_all_tasks_schedule.isChecked():
                    if self.current_settings.is_crits_on:
                        for task in rdr_schedule:
                            if QDate.fromString(task[2], 'dd-MM-yyyy') == selected:
                                name = ''.join(task[0])
                                time = ''.join(task[1])
                                summa = ''.join(str(task[3]))
                                self.tasks_schedule.addItem(f'{name} ({summa})\n  {time}')
                    else:
                        for task in rdr_schedule:
                            if QDate.fromString(task[2], 'dd-MM-yyyy') == selected:
                                name = ''.join(task[0])
                                time = ''.join(task[1])
                                self.tasks_schedule.addItem(f'{name}\n  {time}')
                else:
                    if self.current_settings.is_crits_on:
                        for task in rdr_schedule:
                            name = ''.join(task[0])
                            time = ''.join(task[1])
                            summa = ''.join(str(task[3]))
                            self.tasks_schedule.addItem(f'{name} ({summa})\n  {time}')
                    else:
                        for task in rdr_schedule:
                            name = ''.join(task[0])
                            time = ''.join(task[1])
                            self.tasks_schedule.addItem(f'{name}\n  {time}')

    def show_crits(self, tool_type: str):
        """Показывает критерии (для задачника и планировщика) и дни (для ежедневника), а также описание"""
        if 'd' in tool_type:
            if not (self.exist_tasks_diary.currentItem() or (self.tasks_diary.currentItem())):
                return
            task_name = ' '.join(self.exist_tasks_diary.currentItem().text().split()[:-1]) if 'd' == tool_type \
                else ' '.join(self.tasks_diary.currentItem().text().split()[:-1])  # берём имя задачи
            self.old_task_diary = task_name
            days_active = self.cur.execute("""SELECT days_of_week, description FROM diary WHERE name = ?""",
                                           (task_name,)).fetchone()
            if tool_type == 'd':
                for day in self.days:
                    day.setChecked(False)
                self.name_diary.setText(task_name)
                self.description_diary.setPlainText(days_active[1])

                if '1' in days_active[0]:
                    self.monday.setChecked(True)
                if '2' in days_active[0]:
                    self.tuesday.setChecked(True)
                if '3' in days_active[0]:
                    self.wednesday.setChecked(True)
                if '4' in days_active[0]:
                    self.thursday.setChecked(True)
                if '5' in days_active[0]:
                    self.friday.setChecked(True)
                if '6' in days_active[0]:
                    self.saturday.setChecked(True)
                if '7' in days_active[0]:
                    self.sunday.setChecked(True)

            elif tool_type == 'd2':
                self.days_diary.clear()
                self.description_diary_2.setPlainText(days_active[1])
                if '1' in days_active[0]:
                    self.days_diary.addItem('Понедельник')
                if '2' in days_active[0]:
                    self.days_diary.addItem('Вторник')
                if '3' in days_active[0]:
                    self.days_diary.addItem('Среда')
                if '4' in days_active[0]:
                    self.days_diary.addItem('Четверг')
                if '5' in days_active[0]:
                    self.days_diary.addItem('Пятница')
                if '6' in days_active[0]:
                    self.days_diary.addItem('Суббота')
                if '7' in days_active[0]:
                    self.days_diary.addItem('Воскресенье')

        if 't' in tool_type:
            if not (self.exist_tasks_todo.currentItem() or (self.tasks_todo.currentItem())):
                for i in self.crits:
                    i.clear()
                self.crits_todo.clear()
                return
            if self.current_settings.is_crits_on:
                task_name = ' '.join(self.exist_tasks_todo.currentItem().text().split()[:-1]) if 't' == tool_type \
                    else ' '.join(self.tasks_todo.currentItem().text().split()[:-1])  # берём имя задачи
            else:
                task_name = self.exist_tasks_todo.currentItem().text() if 't' == tool_type\
                    else self.tasks_todo.currentItem().text()
            self.old_task_todo = task_name
            if self.current_settings.is_crits_on:
                tasks_crits = self.cur.execute("""SELECT crit1, crit2, crit3, crit4, crit5, description
                 FROM todo WHERE name = ?""", (task_name,)).fetchone()
            if tool_type == 't':
                name = self.cur.execute("""SELECT name FROM todo WHERE name = ?""",
                                        (task_name,)).fetchone()
                self.name_todo.setText(*name)
                if self.current_settings.is_crits_on:
                    for crit, num in zip(self.crits, tasks_crits[:-1]):
                        crit.setText(str(num))
                    self.description_todo.setPlainText(tasks_crits[5])

            if tool_type == 't2':
                criterions = self.cur.execute("SELECT name FROM criterions ORDER BY id").fetchall()
                summa = str(*(self.cur.execute("SELECT summa FROM todo WHERE name = ?",
                                               (task_name,))).fetchone())
                self.crits_todo.clear()
                if self.current_settings.is_crits_on:
                    for i, num in zip(criterions, tasks_crits[:-1]):
                        self.crits_todo.addItem(f'{i[0]}:\n   {num}')
                    self.crits_todo.addItem(f'Суммарно:\n   {summa}')
                    self.description_todo_2.setPlainText(tasks_crits[5])

        if 'sch' in tool_type:
            if not (self.exist_tasks_schedule.currentItem() or (self.tasks_schedule.currentItem())):
                for i in self.crits:
                    i.clear()
                self.crits_schedule.clear()
                return
            # берём только имя задачи
            if self.current_settings.is_crits_on:
                task_name = ' '.join(self.exist_tasks_schedule.currentItem().text().split()[:-2]) if 'sch' == tool_type\
                    else ' '.join(self.tasks_schedule.currentItem().text().split()[:-2])
            else:
                task_name = ' '.join(self.exist_tasks_schedule.currentItem().text().split()[:-1]) if 't' == tool_type \
                    else ' '.join(self.tasks_schedule.currentItem().text().split()[:-1])  # берём имя задачи
            self.old_task_schedule = task_name
            date_time = self.cur.execute("""SELECT date, time, description FROM schedule WHERE name = ?""",
                                         (task_name,)).fetchone()
            # берём значения всех критериев
            tasks_crits = self.cur.execute("""SELECT crit1, crit2, crit3, crit4, crit5, description FROM schedule
                                        WHERE name = ?""", (task_name,)).fetchone()
            if tool_type == 'sch':
                # ставим день выбранной задачи
                self.calendarWidget.setSelectedDate(QDate.fromString(date_time[0], 'dd-MM-yyyy'))
                self.name_schedule.setText(task_name)  # имя
                self.timeEdit_schedule.setTime(QTime.fromString(date_time[1], 'HH:mm'))  # и время
                if self.current_settings.is_crits_on:
                    for crit, num in zip(self.crits, tasks_crits[:-1]):
                        crit.setText(str(num))
                    self.description_schedule.setPlainText(tasks_crits[5])
            if tool_type == 'sch2':
                self.calendarWidget_2.setSelectedDate(QDate.fromString(date_time[0], 'dd-MM-yyyy'))
                criterions = self.cur.execute("SELECT name FROM criterions ORDER BY id").fetchall()
                summa = str(*(self.cur.execute("SELECT summa FROM schedule "
                                               "WHERE name = ?", (task_name,)).fetchone()))
                self.crits_schedule.clear()
                if self.current_settings.is_crits_on:
                    for i, num in zip(criterions, tasks_crits):
                        self.crits_schedule.addItem(f'{i[0]}:\n   {num}')
                    self.crits_schedule.addItem(f'Суммарно:\n   {summa}')
                    self.description_schedule_2.setPlainText(tasks_crits[5])

    def apply_date_colors(self):
        """Показывает цвета для календаря"""
        rows = self.cur.execute("""SELECT date, color_of_day_schedule FROM results
        WHERE color_of_day_schedule IS NOT NULL AND color_of_day_schedule != ''""").fetchall()
        for date_str, color_str in rows:
            qdate = QDate.fromString(date_str, 'dd-MM-yyyy')
            r, g, b = (int(x.strip()) for x in color_str.split(','))
            color = QColor(r, g, b)
            fmt = QTextCharFormat()
            fmt.setBackground(QBrush(color))
            self.calendarWidget.setDateTextFormat(qdate, fmt)
            self.calendarWidget_2.setDateTextFormat(qdate, fmt)

    def set_date_color(self):
        date = QDate.toString(self.calendarWidget.selectedDate(), 'dd-MM-yyyy')
        color = QColorDialog.getColor(QColor("gray"), self, f"Выберите цвет для {date}")
        if color.isValid():
            c = f'{color.red()}, {color.green()}, {color.blue()}'
            row = self.cur.execute("SELECT 1 FROM results WHERE date = ?", (date,)).fetchone()
            if row:
                self.cur.execute("""UPDATE results SET color_of_day_schedule = ? WHERE date = ?""",
                                 (c, date))
            else:
                self.cur.execute("INSERT INTO results(date, points, color_of_day_schedule) VALUES(?, 0, ?)",
                                 (date, c))
            self.con.commit()
            self.apply_date_colors()

    def clear_crits(self, tool_type):
        """Очищает поля ввода"""
        if tool_type == 't':
            self.name_todo.clear()
            self.description_todo.clear()
            for crit in self.crits:
                crit.clear()
        elif tool_type == 'd':
            self.name_diary.clear()
            self.description_diary.clear()
        elif tool_type == 'sch':
            self.name_schedule.clear()
            self.description_schedule.clear()
            self.timeEdit_schedule.setTime(QTime(0, 0))
            self.calendarWidget.setSelectedDate(self.todays)
            for crit in self.crits:
                crit.clear()

    def new_task(self, tool_type):
        """Позволяет составить новую задачу"""
        if tool_type == 't':
            self.exist_tasks_todo.setCurrentItem(None)
            self.old_task_todo = None
        elif tool_type == 'd':
            self.exist_tasks_diary.setCurrentItem(None)
            self.old_task_diary = None
        elif tool_type == 'sch':
            self.exist_tasks_schedule.setCurrentItem(None)
            self.old_task_schedule = None

    # ---------------------------------------Работа с задачами---------------------------------------

    def delete_tasks(self, tool_type):
        """Удалить уже существующие задачи"""
        if 't' in tool_type:
            task = self.exist_tasks_todo.currentItem() if tool_type == 't' \
                else self.tasks_todo.currentItem()
            if task is None:
                QMessageBox.warning(self, 'Удаление', 'Задача не выбрана!')
                return
            if self.current_settings.is_crits_on:
                task_name = ' '.join(task.text().split()[:-1])
            else:
                task_name = task.text()
            reply = QMessageBox.question(self, 'Удаление',
                                         f'Вы точно хотите удалить задачу {task_name}?',
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
            self.cur.execute("""DELETE FROM todo WHERE name = ?""", (task_name,))
            self.con.commit()

            if tool_type == 't':
                self.name_todo.clear()
                for crit in self.crits:
                    crit.clear()
                self.description_todo.clear()
                self.show_tasks('t')
            elif tool_type == 't2':
                self.crits_todo.clear()
                self.show_tasks('t2')

        elif 'd' in tool_type:
            task = self.exist_tasks_diary.currentItem() if tool_type == 'd' \
                else self.tasks_diary.currentItem()
            if task is None:
                QMessageBox.warning(self, 'Удаление', 'Задача не выбрана!')
                return
            task_name = ' '.join(task.text().split()[:-1]) if tool_type == 'd' \
                else ' '.join(task.text().split()[:-1])
            reply = QMessageBox.question(self, 'Удаление', f'Вы точно хотите удалить задачу {task_name}?',
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return

            self.cur.execute("""DELETE FROM diary WHERE name = ?""", (task_name,))
            self.con.commit()

            if tool_type == 'd':
                self.name_diary.clear()
                for i in self.days:
                    i.setChecked(False)
                self.description_diary.clear()
                self.show_tasks('d')
            elif tool_type == 'd2':
                self.days_diary.clear()
                self.show_tasks('d2')

        if 'sch' in tool_type:
            item = self.exist_tasks_schedule.currentItem() if tool_type == 'sch' \
                else self.tasks_schedule.currentItem()
            if item is None:
                QMessageBox.warning(self, 'Удаление', 'Задача не выбрана!')
                return
            task_name = ' '.join(item.text().split()[:-2]) if self.current_settings.is_crits_on \
                else ' '.join(item.text().split()[:-1])
            reply = QMessageBox.question(self, 'Удаление', f'Вы точно хотите удалить задачу {task_name}?',
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
            self.cur.execute("""DELETE FROM schedule WHERE name = ?""", (task_name,))
            self.con.commit()

            if tool_type == 'sch':
                self.name_schedule.clear()
                for crit in self.crits:
                    crit.clear()
                self.description_schedule.clear()
                self.show_tasks('sch')
            elif tool_type == 'sch2':
                self.crits_schedule.clear()
                self.show_tasks('sch2')

    def redo(self, tool_type, task):
        """изменяет задачу, направляя пользователя во вкладку "+" соответствующего инструмента"""
        if task is None:
            QMessageBox.warning(self, 'Изменение', 'Задача не выбрана!')
            return

        if 't' in tool_type:
            self.open('t')
            task_name = ' '.join(task.split()[:-1]) if self.current_settings.is_crits_on else task
            self.old_task_todo = task_name
            self.name_todo.setText(task_name)
            rdr = Todo(*self.cur.execute("""SELECT name, crit1, crit2, crit3, crit4, crit5, description FROM todo
                                    WHERE name = ?""", (task_name,)).fetchone())
            for crit, num in zip(self.crits, [rdr.crit1, rdr.crit2, rdr.crit3, rdr.crit4, rdr.crit5]):
                crit.setText(str(num))
            self.description_todo.setPlainText(rdr.description)

        elif 'd' in tool_type:
            task_name = ' '.join(self.tasks_diary.currentItem().text().split()[:-1])
            self.open('d')
            self.name_diary.setText(task_name)
            self.old_task_diary = task_name

            r = self.cur.execute('''SELECT name, days_of_week, description, time FROM diary 
                                        WHERE name = ?''', (task_name,)).fetchone()
            rdr = Diary(r[0], '', r[1], r[2], r[3])
            d = rdr.days_of_week
            if '1' in d:
                self.monday.setChecked(True)
            if '2' in d:
                self.tuesday.setChecked(True)
            if '3' in d:
                self.wednesday.setChecked(True)
            if '4' in d:
                self.thursday.setChecked(True)
            if '5' in d:
                self.friday.setChecked(True)
            if '6' in d:
                self.saturday.setChecked(True)
            if '7' in d:
                self.sunday.setChecked(True)
            self.description_diary.setPlainText(rdr.description)

        elif 'sch' in tool_type:
            self.open('sch')
            task_name = ' '.join(task.split()[:-2]) if self.current_settings.is_crits_on \
                else ' '.join(task.split()[:-1])  # имя задачи
            self.old_task_schedule = task_name

            self.name_schedule.setText(task_name)
            rdr = Schedule(*self.cur.execute("""SELECT name, date, time, crit1, crit2, crit3, crit4, crit5, summa, 
            description FROM schedule WHERE name = ?""", (task_name,)).fetchone())
            self.calendarWidget.setSelectedDate(QDate.fromString(rdr.date, 'dd-MM-yyyy'))
            self.timeEdit_schedule.setTime(QTime.fromString(rdr.time, 'HH:mm'))
            for crit, num in zip(self.crits, [rdr.crit1, rdr.crit2, rdr.crit3, rdr.crit4, rdr.crit5]):
                crit.setText(str(num))
            self.description_schedule.setPlainText(rdr.description)

    def complete(self, tool_type):
        if tool_type == 't':  # если это задачник
            task = self.tasks_todo.currentItem()
            if task is None:
                QMessageBox.warning(self, 'Выполнение', 'Задача не выбрана!')
                return
            task_name = ' '.join(task.text().split()[:-1]) if self.current_settings.is_crits_on else task.text()
            if self.current_settings.is_crits_on:
                todo_data = int(*(self.cur.execute("""SELECT summa FROM todo WHERE name = ?""",
                                                   (task_name,)).fetchone()))
                todo_points = todo_data or 0
                days = self.cur.execute("SELECT date FROM results").fetchall()
                in_results = False
                for i in days:
                    if self.qtoday == ''.join(i):  # проверяем, что сегодняшняя дата есть в таблице
                        self.cur.execute("""UPDATE results SET points = points + ? 
                                                                WHERE date = ?""", (todo_points, self.qtoday))
                        in_results = True
                if in_results is False:
                    self.cur.execute("INSERT INTO results(date, points) VALUES(?, ?)",
                                     (self.qtoday, todo_points))
                QMessageBox.information(self, 'Выполнение',
                                        f"Задача {task_name} выполнена! Начислено: {todo_points}")

                self.cur.execute("""DELETE FROM todo WHERE name = ?""", (task_name,))
                self.update_graph()
            else:
                QMessageBox.information(self, 'Выполнение', f"Задача {task_name} выполнена!")
                self.cur.execute("""DELETE FROM todo WHERE name = ?""", (task_name,))

            self.con.commit()
            self.description_todo_2.clear()
            self.show_tasks('t2')
            self.show_crits('t2')

        elif tool_type == 'd':  # если это ежедневник
            task = self.tasks_diary.currentItem()
            if task is None:
                QMessageBox.warning(self, 'Выполнение', 'Задача не выбрана!')
                return
            task_name = ' '.join(task.text().split()[:-1])
            self.cur.execute("UPDATE diary SET date_of_complete = ? WHERE name = ?",
                             (self.qtoday, task_name))
            self.con.commit()
            self.show_all_tasks_diary.setChecked(False)
            self.description_diary_2.clear()
            self.show_tasks('d2')

        elif tool_type == 'd22':  # если надо отменить выполнение задачи из ежедневника
            task = self.tasks_diary.currentItem()
            if task is None:
                QMessageBox.warning(self, 'Выполнение', 'Задача не выбрана!')
                return
            task_name = ' '.join(task.text().split()[:-1])
            self.cur.execute("UPDATE diary SET date_of_complete = '' WHERE name = ?", (task_name,))
            descr = self.cur.execute("SELECT description FROM diary WHERE name = ?", (task_name,)).fetchone()[0]
            self.con.commit()
            self.description_diary_2.setPlainText(descr)
            self.show_all_tasks_diary.setChecked(False)
            self.show_tasks('d2')

        elif tool_type == 'sch':  # если это планировщик
            task = self.tasks_schedule.currentItem()
            if task is None:
                QMessageBox.warning(self, 'Выполнение', 'Задача не выбрана!')
                return
            task_name = ' '.join(task.text().split()[:-2]) if self.current_settings.is_crits_on \
                else ' '.join(task.text().split()[:-1])
            if self.current_settings.is_crits_on:
                schedule_data = self.cur.execute("SELECT date, summa FROM schedule WHERE name = ?",
                                                 (task_name,)).fetchone()
                task_date = QDate.fromString(schedule_data[0], 'dd-MM-yyyy')
                schedule_points = schedule_data[1] or 0

                # Проверяем, назначена ли задача на прошлое
                if task_date.isValid() and task_date < QDate.currentDate():
                    schedule_points //= 2
                    QMessageBox.information(self, 'Выполнение', f'Задача просрочила свой дедлайн.'
                                                                f' За неё вы получили вдвое меньше очков: {schedule_points}')
                days = self.cur.execute("SELECT date FROM results").fetchall()
                in_results = False
                for i in days:
                    if self.qtoday == ''.join(i):  # проверяем, что сегодняшняя дата есть в таблице
                        self.cur.execute("""UPDATE results SET points = points + ? 
                                                                            WHERE date = ?""",
                                         (schedule_points, self.qtoday))
                        in_results = True
                if in_results is False:
                    self.cur.execute("INSERT INTO results(date, points) VALUES(?, ?)",
                                     (self.qtoday, schedule_points))
                QMessageBox.information(self, 'Выполнение', f"Задача {task_name} выполнена!"
                                                            f" Начислено: {schedule_points}")

                self.cur.execute("""DELETE FROM schedule WHERE name = ?""", (task_name,))
                self.update_graph()
            else:
                QMessageBox.information(self, 'Выполнение', f"Задача {task_name} выполнена!")
                self.cur.execute("""DELETE FROM schedule WHERE name = ?""", (task_name,))
            self.con.commit()
            self.description_schedule_2.clear()
            self.show_tasks('sch2')
            self.show_crits('sch2')

    # ----------------------------Графики--------------------------------------

    def draw_graph(self, figure):
        """Отрисовка данных"""
        figure.clear()
        ax = figure.add_subplot(111)
        try:
            results = self.cur.execute("""SELECT date, points FROM results
              ORDER BY substr(date, 7, 4) || '-' || substr(date, 4, 2) || '-' || substr(date, 1, 2)""").fetchall()
        except TypeError:
            return
        monday = self.todays.addDays(-(int(self.today_weekday) - 1) + 7 * self.week_offset)
        sunday = monday.addDays(6)
        sunday_str = sunday.toString('dd-MM-yyyy')
        monday_str = monday.toString('dd-MM-yyyy')

        filtered = [(date_str, points) for date_str, points in results
                    if monday <= QDate.fromString(date_str, 'dd-MM-yyyy') <= sunday]

        dates = [r[0] for r in filtered]  # даты
        values = [r[1] for r in filtered]  # баллы
        if dates:
            ax.plot(dates, values, marker='o', linewidth=2, color='steelblue')
            ax.fill_between(dates, values, alpha=0.15, color='steelblue')
            ax.set_title(f'Успеваемость за неделю', fontsize=10)
            ax.set_ylabel('Баллы', fontsize=9)
            self.week_label.setText(f'{monday_str} - {sunday_str}')
            ax.grid(True, alpha=0.3)
            ax.tick_params(axis='x', rotation=45, labelsize=7)
            ax.tick_params(axis='y', labelsize=7)
            figure.tight_layout()
        else:
            self.week_label.setText(f'{monday_str} - {sunday_str}')
            ax.text(0.5, 0.5, f'Нет данных за неделю',
                    ha='center', va='center', transform=ax.transAxes, fontsize=10, color='gray')

    def update_graph(self):
        """Перерисовывает уже существующий график"""
        if getattr(self, 'current_graph', None) is not None:
            self.draw_graph(self.current_graph.figure)
            self.current_graph.draw()

    def make_graph(self, parent, x, y, w, h):
        """Создать график"""
        fig = Figure(figsize=(w // 100, h // 100), dpi=100)
        canvas = FigureCanvas(fig)
        canvas.setParent(parent)
        canvas.move(x, y)
        canvas.resize(w, h)
        canvas.raise_()
        self.draw_graph(fig)
        canvas.draw()
        return canvas

    def prev_week(self):
        self.week_offset -= 1
        self.update_graph()

    def next_week(self):
        self.week_offset += 1
        self.update_graph()

    def menu_clicked(self, window_key):
        if QApplication.mouseButtons() & Qt.MouseButton.LeftButton:
            self.open(window_key)

    # -------------------------------------------Настройки-----------------------------
    def update_settings(self):
        """Обновить настройки"""
        is_crits_on = 1 if self.is_crits_on.isChecked() else 0
        is_quotes_on = 1 if self.is_quotes_on.isChecked() else 0
        is_graph_on = 1 if self.is_graph_on.isChecked() else 0
        self.cur.execute('UPDATE settings'
                         ' SET is_crits_on = ?, is_quotes_on = ?, is_graph_on = ?',
                         (is_crits_on, is_quotes_on, is_graph_on))
        self.con.commit()
        self.current_settings = Settings(*self.cur.execute('SELECT * FROM settings').fetchone())
        self.open('se')

    def add_or_redo_crit(self):
        """Функция для добавления/изменения критериев"""
        number_of_existing_criterions = int(self.cur.execute('SELECT COUNT(*) FROM criterions').fetchall()[0][0]) + 1
        if number_of_existing_criterions > 5 and not self.criterions_redact.currentItem():
            QMessageBox.warning(self, 'Добавление', 'Критериев не может быть больше 5! Критерий не был добавлен')
            return
        selected_item = self.criterions_redact.currentItem()
        old_name = ' '.join(selected_item.text().split()[:-3]) if selected_item else None
        try:
            if not self.name_crit.text():
                QMessageBox.warning(self, 'Настройки', 'Заполните имя критерия!')
                return
            if not self.max_crit.text() or not self.min_crit.text():
                QMessageBox.warning(self, 'Настройки', 'Заполните минимальное/максимальное значение критерия!')
                return
            name_crit = self.name_crit.text()
            min_crit = int(self.min_crit.text())
            max_crit = int(self.max_crit.text())
            if min_crit < 0:
                QMessageBox.warning(self, 'Настройка',
                                    'Минимальное значение критерия должно быть больше нуля и быть натуральным!')
                return
            if max_crit <= 0:
                QMessageBox.warning(self, 'Настройка',
                                    'Максимальное значение критерия может быть исключительно натуральным!')
                return
            if min_crit >= max_crit:
                QMessageBox.warning(self, 'Настройка',
                                    'Минимальное значение критерия не должно быть равно или больше максимального!')
                return
            if min_crit > 0:
                while min_crit > 0:
                    min_crit -= 1
                    max_crit -= 1
                QMessageBox.information(self, 'Настройка',
                                        f'Вы выбрали ненулевое значение минимального значения критерия. '
                                        f'Для правильного подсчёта результатов минимальное значение теперь будет равно {min_crit + 1}, '
                                        f'а максимальное значение будет равно {max_crit}')
            if not selected_item:
                self.cur.execute('INSERT INTO criterions(name, min, max) VALUES(?, ?, ?)',
                                 (name_crit, min_crit, max_crit))
            else:
                # Проверяем, не занято ли новое имя другим критерием
                if name_crit != old_name:
                    exists = self.cur.execute('SELECT 1 FROM criterions WHERE name = ?',
                                              (name_crit,)).fetchone()
                    if exists:
                        QMessageBox.warning(
                            self, 'Изменение',
                            'Критерий с таким названием уже существует!'
                        )
                        return
                answer = QMessageBox.question(self, 'Изменение', f'Вы точно хотите переписать критерий {old_name}?',
                                              QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if answer != QMessageBox.StandardButton.Yes:
                    return
                self.cur.execute('''UPDATE criterions SET name = ?, min = ?, max = ? WHERE name = ?''',
                                 (name_crit, min_crit, max_crit, old_name))
        except ValueError:
            QMessageBox.warning(self, 'Добавление', "Заполните минимальное/максимальное значения"
                                                    " критериев натуральными цифрами!")
            return
        except sqlite3.IntegrityError:
            answer = QMessageBox.question(self, 'Добавление',
                                          f'Критерий с именем {name_crit} уже существует. Вы хотите его переписать?',
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.cur.execute('UPDATE criterions SET min = ?, max = ? WHERE name = ?',
                             (min_crit, max_crit, name_crit))
        self.refresh_criterion_sorting()
        self.name_crit.clear()
        self.min_crit.clear()
        self.max_crit.clear()
        self.open('se2')
        self.con.commit()

    def del_crit(self):
        """Удаляет критерий"""
        crit = self.criterions_redact.currentItem()
        if not crit:
            QMessageBox.warning(self, 'Удаление', 'Выберите критерий!')
            return
        crit_name = ' '.join(crit.text().split()[:-3])
        # Получаем все критерии в том же порядке,
        # в котором они соответствуют столбцам crit1-crit5
        criterions_names = self.cur.execute('SELECT name FROM criterions ORDER BY id').fetchall()
        criterions_names = [x[0] for x in criterions_names]
        if crit_name not in criterions_names:
            return
        # Позиция удаляемого критерия (от 1 до 5)
        slot = criterions_names.index(crit_name) + 1
        answer = QMessageBox.question(self, 'Удаление', f'Вы действительно хотите удалить критерий {crit_name}?',
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        # Выполняем все изменения в одной транзакции
        with self.con:
            # Сдвигаем значения в обеих таблицах
            for table in ('todo', 'schedule'):
                assignments = [f'crit{i} = crit{i + 1}' for i in range(slot, 5)]
                # Последний столбец освобождаем
                assignments.append('crit5 = 0')
                self.cur.execute(f'UPDATE {table} SET {", ".join(assignments)}')
                # Пересчитываем сумму критериев
                self.cur.execute(f'''UPDATE {table} SET summa =
            COALESCE(crit1, 0) + COALESCE(crit2, 0) + COALESCE(crit3, 0) + COALESCE(crit4, 0) + COALESCE(crit5, 0)''')
            # Удаляем сам критерий
            self.cur.execute(
                'DELETE FROM criterions WHERE name = ?',
                (crit_name,)
            )
        self.name_crit.clear()
        self.min_crit.clear()
        self.max_crit.clear()
        self.refresh_criterion_sorting()
        self.open('se2')

    def refresh_criterion_sorting(self):
        """Обновляет словарь и списки сортировки критериев"""
        old_todo = self.sort_by_todo.currentText()
        old_schedule = self.sort_by_schedule.currentText()
        # Временно отключаем сигналы
        self.sort_by_todo.blockSignals(True)
        self.sort_by_schedule.blockSignals(True)

        self.sort_by_todo.clear()
        self.sort_by_schedule.clear()

        self.crit_dict = {'Имя': 'name'}
        self.sort_by_todo.addItem('Имя')
        self.sort_by_schedule.addItem('Имя')

        crits = self.cur.execute('SELECT name FROM criterions ORDER BY id').fetchall()
        for num, crit in enumerate(crits):
            name = crit[0]
            self.crit_dict[name] = f'crit{num + 1}'
            self.sort_by_todo.addItem(name)
            self.sort_by_schedule.addItem(name)
        self.crit_dict['Сумма критериев'] = 'summa'
        self.sort_by_todo.addItem('Сумма критериев')
        self.sort_by_schedule.addItem('Сумма критериев')

        if self.sort_by_todo.findText(old_todo) != -1:  # предыдущая сортировка
            self.sort_by_todo.setCurrentText(old_todo)
        if self.sort_by_schedule.findText(old_schedule) != -1:
            self.sort_by_schedule.setCurrentText(old_schedule)
        self.sort_by_todo.blockSignals(False)
        self.sort_by_schedule.blockSignals(False)

    def fill_or_defill_lineedits_settings(self, fill, crits):
        """Заполняет или очищает QLineEdit в настройках"""
        if fill:
            if crits:  # если надо заполнять критерии
                name = ' '.join(self.criterions_redact.currentItem().text().split()[:-3])
                crit = self.cur.execute("SELECT * FROM criterions WHERE name = ?", (name,)).fetchone()
                self.name_crit.setText(crit[1])
                self.min_crit.setText(str(crit[2] + 1))
                self.max_crit.setText(str(crit[3]))
            else:  # если надо заполнять цитаты
                name = ' '.join(self.quotes_redact.currentItem().text().strip(' .').split()[1:])
                quote = ' '.join(self.cur.execute("SELECT quote FROM phylosophy WHERE quote LIKE ? || '%'",
                                                  (name,)).fetchone())
                self.new_quote.setPlainText(quote)
        if not fill:
            if crits:  # если надо очистить критерии
                self.name_crit.setText('')
                self.min_crit.setText('')
                self.max_crit.setText('')
            else:  # если надо очистить цитаты
                self.new_quote.setPlainText('')

    def new_crit_or_quote(self, is_crit):
        if is_crit:  # если делаем новый критерий
            self.criterions_redact.setCurrentItem(None)
        else:  # если делаем новую цитату
            self.quotes_redact.setCurrentItem(None)

    def add_or_redo_quote(self):
        """Добавляет или изменяет цитату"""
        if not self.new_quote.toPlainText():
            QMessageBox.warning(self, 'Добавление', 'Поле ввода цитат пусто!')
            return
        if not self.quotes_redact.currentItem():  # добавление
            self.cur.execute("INSERT INTO phylosophy(quote) VALUES(?)", (self.new_quote.toPlainText(),))
        else:  # изменение
            num = self.quotes_redact.currentItem().text().split()[0].strip('.')
            name = ' '.join(self.quotes_redact.currentItem().text().strip(' .').split()[1:])
            answer = QMessageBox.question(self, 'Изменение', f'Вы точно хотите изменить цитату под номером {num}?',
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.cur.execute("UPDATE phylosophy SET quote = ? "
                             "WHERE quote LIKE (SELECT quote FROM phylosophy WHERE quote LIKE ? || '%')",
                             (self.new_quote.toPlainText(), name))
        nr = self.cur.execute('SELECT quote FROM phylosophy ORDER BY random() LIMIT 1').fetchone()
        r = ''.join(nr) if nr else ''
        self.phylosophy_browser.setHtml(f'<div style="text-align: center;"><h1>{r}</h1></div>')
        self.new_quote.clear()
        self.open('se3')
        self.con.commit()

    def del_quote(self):
        """Удаляет цитату"""
        if not self.quotes_redact.currentItem():
            QMessageBox.warning(self, 'Удаление', "Выберите цитату!")
            return
        name = ' '.join(self.quotes_redact.currentItem().text().strip(' .').split()[1:])
        idishnik = ''.join(self.quotes_redact.currentItem().text().split()[:1]).strip('.')
        answer = QMessageBox.question(self, 'Удаление', f'Вы точно хотите удалить цитату под номером {idishnik}?',
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.cur.execute("DELETE FROM phylosophy WHERE quote LIKE ? || '%'",
                         (name,))
        self.open('se3')
        self.new_quote.clear()
        self.con.commit()
