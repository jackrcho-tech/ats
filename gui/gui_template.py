from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import QMessageBox, QFileDialog, QWidget
from tool.pather import pather


class message_dialog(QtWidgets.QDialog):
    def __init__(self, title, message, message_color, parent, dialog_width=500, dialog_height=150):
        super().__init__(parent)
        self.setWindowTitle(str(title))
        parent_geometry = self.parent().geometry()
        self.setGeometry(
            int(parent_geometry.x() + (parent_geometry.width() - dialog_width) / 2),
            int(parent_geometry.y() + (parent_geometry.height() - dialog_height) / 2),
            dialog_width,
            dialog_height
        )
        self.LABEL = QtWidgets.QLabel(self)
        font = QtGui.QFont()
        font.setPointSize(25)
        font.setFamily("Century Gothic")
        font.setBold(True)
        self.LABEL.setFont(font)
        self.LABEL.setText(message)
        self.LABEL.setStyleSheet("color: {}; padding:40px 130px;".format(str(message_color)))
        icon_path = pather.gen_base_path("aethertek_icon.png")
        self.setWindowIcon(QtGui.QIcon(icon_path))
        self.show()
        QtWidgets.QApplication.processEvents()

def open_file_dialog():
    options = QtWidgets.QFileDialog.Options()
    options |= QtWidgets.QFileDialog.DontUseNativeDialog
    file_dialog = QtWidgets.QFileDialog()
    file_dialog.setDirectory(pather.base_path())
    file_path, _ = file_dialog.getOpenFileName(None, "", "", "CSV Files (*.csv);;All Files (*)", options=options)
    if file_path:
        return file_path
    return None

def popup_message_box(title, message):
    msg = QtWidgets.QMessageBox()
    msg.setWindowTitle(title)
    msg.setText(message)
    msg.exec_()

def ask_new_or_existing(parent: QWidget = None):

    msg_box = QMessageBox(parent)
    msg_box.setWindowTitle("Report File")
    msg_box.setText("Generate new report or select existing report ?")
    
    new_btn = msg_box.addButton("New", QMessageBox.AcceptRole)
    existing_btn = msg_box.addButton("Select", QMessageBox.RejectRole)
    
    msg_box.exec_()
    
    if msg_box.clickedButton() == new_btn:
        return None
    elif msg_box.clickedButton() == existing_btn:
        file_path, _ = QFileDialog.getOpenFileName(
            parent, "Select", "", "Excel Files (*.xlsx);;All Files (*)"
        )
        if file_path:
            return file_path
        else:
            return None
    else:
        return None





