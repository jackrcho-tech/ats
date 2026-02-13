import threading
import time
import numpy as np
import csv
import datetime
import math
import os
from device.ats_n9021b import ats_n9021b
from device.ats_m9384b import ats_m9384b
from device.ats_ats1800c import ats_ats1800c
from device.ats_osp220 import ats_osp220
from logic.ats_sequencer import ats_sequencer

class ats_sequencer_catr(ats_sequencer):
    def __init__(self, config):
        super().__init__(config)
        try:
            self._sg = ats_m9384b()
        except:
            print("sg offline")
        try:
            self._sa = ats_n9021b()
        except:
            print("sa offline")
        try:
            self._catr = ats_ats1800c()
        except:
            print("catr offline")
        try:
            self._osp = ats_osp220()
        except:
            print("osp offline")

        self.params()
        self.initiate()

    def params(self):
        self.range_azim = range(0, 360+1, 15)
        self.range_elev = range(0, 170+1, 15)
        self.range_pol = ["Fe40_V", "Fe40_H"]

    def initiate(self):
        self._catr.reset()
        self._catr.set_system_power(1)
        self._catr.set_fesw_power(1)
        self._catr.set_fesw_pos(1)
        self._osp.set_path("Fe40_V")
        self.load_loss()
        config = {}
        config["sgen_path"] = "D:\\test8.sgen"
        self._sg.prepare(config)
        config = {}
        self._sa.prepare(config)

    def _load_loss(self):
        self._loss_dict = {}
        csv_path = self.py_path + "loss.csv"
        if os.path.exists(csv_path) is False:
            return

        with open(csv_path, "r") as csv_file:
            csv_reader = csv.reader(csvfile)
            for row in csv_reader:
                if len(row):
                    self._loss_dict[row[0]] = row[1]

    def theta(self, degree):
        radian = math.radians(degree)
        return math.sin(radian)

    def run(self):
        eirp_sum = 0
        self.initiate()
        config = {}
        config["freq"] = 4
        config["amp"] = -10

        finding = "{}".format(config["freq"])
        if finding in self._loss_dict.keys():
            print("sg cali before={}".format(amp))
            config["amp"] += (float)(self._loss_dict[finding])
            print("sg cali after={}".format(amp))

        self._sg.generate(config)

        for pos_azim in self.range_azim:
            self._catr.set_azim_pos(pos_azim)
            for pos_elev in self.range_elev:
                self._catr.set_elev_pos(pos_elev)
                for pol in self.range_pol:
                    self._osp.set_pol(pol)
                    eirp = self._sa.measure(config)

                    if finding in self._loss_dict.keys():
                        print("sg cali before={}".format(amp))
                        eirp += (float)(self._loss_dict[finding])
                        print("sg cali after={}".format(amp))
                        

                    eirp = eirp * self.theta(pos_elev)
                    eirp_sum += eirp
                    print("pos_azim={}, pos_elev={}, pol={}, result={}dBm".format(pos_azim, pos_elev, pol, result))
        self._sg.end()
        trp = math.pi
        trp /= (2 * len(range_azim) * len(range_elev))
        trp *= eirp_sum
        print("trp={}".format(trp))














        
        
