import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.rd_report_gui import rd_report_gui
from tool.logger import logger


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.aboutToQuit.connect(logger.seq_close)
    ui = rd_report_gui()
    sys.exit(app.exec_())
