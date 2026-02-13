import os
import sys
from random import choice
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QLabel
from logic.aim_phase_calibration_core import aim_phase_calibration_core

class pluto_gelato_mainwindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui_manager = ui_manager(1200, 800, self, "Pluto")
        self.init_ui()
        self.setup_font()
        self.setup_background_color()
        
        self._aim = aim_phase_calibration_core()

    def init_ui(self):
        self.tab_widget = QTabWidget()
        self.tab_testing = QWidget()
        self.tab_sec = QWidget()
        
        self.tab_widget.addTab(self.tab_testing, "Testing")
        self.tab_widget.addTab(self.tab_sec, "Sec")
        self.setCentralWidget(self.tab_widget)
        
        self.tab_testing_ui()
        self.tab_sec_ui()
        self.setWindowTitle("Pluto")

        self.show()

    def tab_testing_ui(self):
        self.frame_border_styleSheet = "border: 2px solid transparent"
        btn_style = "color: white; background-color: #056FE2; border: none; padding: 5px; border-radius: 20px;"
        frame_width = 490
        image_path = "Aethertek.png"
        self.LABEL_FIG = QtWidgets.QLabel(self.tab_testing)
        self.LABEL_FIG.setGeometry(QtCore.QRect(120, 50, 200, 60))
        self.LABEL_FIG.setScaledContents(True)
        self.LABEL_FIG.setPixmap(QtGui.QPixmap(image_path))

        self.BTN_TEST = QtWidgets.QPushButton("Start", self.tab_testing)
        self.BTN_TEST.setGeometry(310, 220, 80, 40)
        self.BTN_TEST.setStyleSheet(btn_style)
        self.BTN_TEST.clicked.connect(self.run_aim_dummy)
        self.BTN_TEST.clicked.connect(self._aim.run)
        self.BTN_TEST.setObjectName("BTN_TEST")

        self.BTN_RESET = QtWidgets.QPushButton("Reset", self.tab_testing)
        self.BTN_RESET.setGeometry(400, 220, 80, 40)
        self.BTN_RESET.setStyleSheet(btn_style)
        self.BTN_RESET.clicked.connect(self.reset_elements_and_log)
        self.BTN_RESET.setObjectName("BTN_RESET")

        self.TEXT_LOG = QtWidgets.QTextEdit(self.tab_testing)
        self.TEXT_LOG.setGeometry(10, 280, frame_width, 300)
        self.TEXT_LOG.setStyleSheet("background-color: white; border-radius: 15px")
        self.TEXT_LOG.setObjectName("TEXT_LOG")

        self.FRAME_MATRIX = QtWidgets.QFrame(self.tab_testing)
        self.FRAME_MATRIX.setGeometry(520, 10, 600, 600)
        self.FRAME_MATRIX.setFrameShape(QFrame.Box)
        self.FRAME_MATRIX.setStyleSheet(self.frame_border_styleSheet)
        self.FRAME_MATRIX.setObjectName("FRAME_MATRIX")

        grid_layout = QGridLayout(self.FRAME_MATRIX)
        grid_layout.setSpacing(10)
        self.elements = []
        for row in range(8):
            row_elements = []
            for col in range(8):
                self.FRAME_MATRIX_ELEMENT = QFrame(self.FRAME_MATRIX)
                self.FRAME_MATRIX_ELEMENT.setStyleSheet("border : 2px solid green; border-radius : 15px; background-color : #E6E6E6; color : #6D6E7E;")
                self.FRAME_MATRIX_ELEMENT.setFixedSize(40, 40)
                grid_layout.addWidget(self.FRAME_MATRIX_ELEMENT, row, col)
                index = row * 8 + col
                self.element = element_setting(self.FRAME_MATRIX_ELEMENT, index)
                row_elements.append(self.element)
            self.elements.append(row_elements)

    def tab_sec_ui(self):
        pass
    
    def run_aim_dummy(self):
        self.BTN_TEST.setEnabled(False)
        self.BTN_RESET.setEnabled(False)
        self.timer = QTimer(self)
        self.current_row = 0
        self.current_col = -1
        self.direction = 1
        
        self.timer.timeout.connect(self.update_color)
        self.timer.start(100)
        
    def update_color(self):
        if (self.direction == 1 and self.current_col == 7) or (self.direction == -1 and self.current_col == 0):
            self.current_row += 1
            self.direction *= -1
        else:
            self.current_col += self.direction

        if self.current_row == 8:
            self.timer.stop()
            self.TEXT_LOG.setText(self.TEXT_LOG.toPlainText())
            self.BTN_TEST.setEnabled(True)
            self.BTN_RESET.setEnabled(True)
            return

        current_element = self.elements[self.current_row][self.current_col]
        current_element.set_element_style("#D7F0FF")

        QApplication.processEvents()
        QThread.msleep(150)
        
        test_passed = self.test_element(self.current_row, self.current_col)
        result_color = "lightgreen" if test_passed else "red"
        current_element.set_element_style(result_color)
        test_result = "Passed" if test_passed else "Failed"
        self.TEXT_LOG.append(f"[Event]:Test({self.current_row}, {self.current_col}): {test_result}")

    def add_text(self, cnt):
        # self.TEXT_LOG.setFont(QFont(str(i), 15, 150))
        self.TEXT_LOG.append(str(cnt))

    def test_element(self, row, col):
        return choice([True, False])

    def setup_background_color(self):
        background_color = "QWidget { background-color: #E6E6E6; }"
        self.tab_testing.setStyleSheet(background_color)
        self.tab_sec.setStyleSheet(background_color)

    def setup_font(self):
        self.font = QtGui.QFont()
        self.font.setFamily("Century Gothic")
        self.font.setItalic(False)
        self.font.setPixelSize(14)
        self.setFont(self.font)
        QApplication.setFont(self.font)

    def reset_elements_and_log(self):
        for row_elements in self.elements:
            for element in row_elements:
                element.set_element_style("#E6E6E6")
        
        self.TEXT_LOG.clear()
        
class ui_manager(object):
    def __init__(self, width, height, window, window_title):
        super().__init__()
        self.width = width
        self.height = height
        self.window = window
        self.window.setWindowTitle(window_title)
        self.setup_ui()
        
    def setup_ui(self):
        self.window.setGeometry(100, 100, self.width, self.height)
        project_directory = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(project_directory, "aethertek_icon.png")
        self.window.setWindowIcon(QtGui.QIcon(icon_path))

class element_setting():
    def __init__(self, element, index):
        self.element = element
        self.element_index = index

    def set_element_style(self, color="#E6E6E6"):
        self.element.setStyleSheet(f"""
            border: 2px solid green;
            border-radius: 15px;
            background-color: {color};
        """)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    mainwindow = pluto_gelato_mainwindow()
    sys.exit(app.exec_())