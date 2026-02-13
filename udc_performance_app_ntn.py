import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.gui_udc_performance_ntn import gui_udc_performance_ntn
from tool.logger import logger

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.aboutToQuit.connect(logger.seq_close)
    ui = gui_udc_performance_ntn()
    sys.exit(app.exec_())
