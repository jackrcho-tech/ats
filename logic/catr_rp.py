from device.ats_zna50 import ats_zna50
from device.ats_udc import ats_udc
from config.ats_params_catr_rp import ats_params_catr_rp
from logic.catr_core import catr_core
from tool.logger import logger
import time
import datetime
import math


class catr_rp(catr_core):
    def __init__(self):
        super().__init__()
        self._params = ats_params_catr_rp()

    def udc_connect(self, com):
        config = {}
        config["port_name"] = "COM" + com
        config["baudrate"] = 230400
        config["read_timeout"] = 3

        self._udc = ats_udc(config)
        return self._udc.open()

    def zna_connect(self, resource_ip):
        resource_name = "TCPIP0::{}::inst0::INSTR".format(resource_ip)
        try:
            self._vna = ats_zna50(resource_name)
        except:
            print("zna offline")
            return False
        else:
            # self._vna.init_rp()
            return True

    def preset(self):
        self._catr.reset()
        self._catr.set_system_power(1)
        self._udc.set_lo(self._params["freq_lo"])
        self.the_aim.set_internal_trx()


        self._vna.config("freq_start", vna_config["freq_start"])
        self._vna.config("freq_end", vna_config["freq_end"])
        self._vna.config("freq_step", vna_config["freq_step"])
        self._vna.initialize()

        # self._vna.config(self._params)

    def set_direction(self, direction):
        self.zna_direction = "S21" if direction == "tx" else "S12"
        self.the_aim.set_trx_port_mode(direction, "combine", "internal")
        self._udc.set_direction(direction)

    def set_pol(self, pol):
        self.the_aim.set_pol(pol)

    def set_beam(self, beam):
        self.the_aim.set_beam(beam, beam)


    def run(self):
        if self._params["testing_type"] == "single":
            rtn = self.run_single()
        elif self._params["testing_type"] == "sequential_beam":
            rtn = self.run_sequential_beam()
        return rtn

    def run_single(self):
        if self._params["type"] == "full":
            angle_start = -180
            angle_end = 180
        elif self._params["type"] == "half":
            angle_start = -90
            angle_end = 90
        rtn = {}
        direction = self._params["direction"][0]
        self.set_direction(direction)
        for cut in self._params["cut"]:
            if cut == "az":
                rtn_az = {}
                phi = 0
                self._catr.set_azim_pos(phi)
                rtn_az[phi] = {}
                for theta in range(angle_start, angle_end+1, 30):
                    self._catr.set_elev_pos(theta)
                    rtn_az[phi][theta] = {}
                    rtn_az[phi][theta]["osp_v"] = {}
                    self._osp.set_path_v()
                    rtn_az[phi][theta]["osp_v"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                    rtn_az[phi][theta]["osp_v"]["phase"] = self._vna.measure(self.zna_direction, 2)
                    rtn_az[phi][theta]["osp_h"] = {}
                    self._osp.set_path_h()
                    rtn_az[phi][theta]["osp_h"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                    rtn_az[phi][theta]["osp_h"]["phase"] = self._vna.measure(self.zna_direction, 2)
                rtn["az"] = rtn_az
            elif cut == "el":
                rtn_el = {}
                phi = -90
                self._catr.set_azim_pos(phi)
                rtn_el[phi] = {}
                for theta in range(angle_start, angle_end+1):
                    self._catr.set_elev_pos(theta)
                    rtn_el[phi][theta] = {}
                    rtn_el[phi][theta]["osp_v"] = {}
                    self._osp.set_path_v()
                    rtn_el[phi][theta]["osp_v"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                    rtn_el[phi][theta]["osp_v"]["phase"] = self._vna.measure(self.zna_direction, 2)
                    rtn_el[phi][theta]["osp_h"] = {}
                    self._osp.set_path_h()
                    rtn_el[phi][theta]["osp_h"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                    rtn_el[phi][theta]["osp_h"]["phase"] = self._vna.measure(self.zna_direction, 2)
                rtn["el"] = rtn_el
            # elif cut == "3d":
            #     rtn_3d = {}
            #     rtn["3d"] = rtn_3d
        return rtn

    def run_sequential_beam(self):
        if self._params["type"] == "full":
            angle_start = -180
            angle_end = 180
        elif self._params["type"] == "half":
            angle_start = -90
            angle_end = 90
        rtn = {}
        for dp in self._params["dp"]:
            if "tx" in dp:
                self.set_direction("tx")
            else:
                self.set_direction("rx")

            self.aim_check_temp(120, 55) # aimctl uccmd bfr_r_temperature 1
            # every dp ?

            if "v" in dp:
                self.set_pol("v")
            else:
                self.set_pol("h")

            for cut in self._params["cut"]:
                if cut == "az":
                    rtn_az = {}
                    phi = 0
                    rtn_az[phi] = {}
                    self._catr.set_azim_pos(phi)
                    for theta in range(angle_start, angle_end+1, 30):
                        rtn_az[phi][theta] = {}
                        self._catr.set_elev_pos(theta)
                        for beam in self._params["list_az"].split(","):
                            self.set_beam(beam)
                            rtn_az[phi][theta][beam] = {}
                            rtn_az[phi][theta][beam]["osp_v"] = {}
                            self._osp.set_path_v()
                            rtn_az[phi][theta][beam]["osp_v"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                            rtn_az[phi][theta][beam]["osp_v"]["phase"] = self._vna.measure(self.zna_direction, 2)
                            rtn_az[phi][theta][beam]["osp_h"] = {}
                            self._osp.set_path_h()
                            rtn_az[phi][theta][beam]["osp_h"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                            rtn_az[phi][theta][beam]["osp_h"]["phase"] = self._vna.measure(self.zna_direction, 2)
                    rtn["az"] = rtn_az
                elif cut == "el":
                    rtn_el = {}
                    phi = -90
                    rtn_el[phi] = {}
                    self._catr.set_azim_pos(phi)
                    for theta in range(angle_start, angle_end+1):
                        rtn_el[phi][theta] = {}
                        self._catr.set_elev_pos(theta)
                        for beam in self._params["list_el"].split(","):
                            self.set_beam(beam)
                            rtn_el[phi][theta][beam] = {}
                            rtn_el[phi][theta][beam]["osp_v"] = {}
                            self._osp.set_path_v()
                            rtn_el[phi][theta][beam]["osp_v"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                            rtn_el[phi][theta][beam]["osp_v"]["phase"] = self._vna.measure(self.zna_direction, 2)
                            rtn_el[phi][theta][beam]["osp_h"] = {}
                            self._osp.set_path_h()
                            rtn_el[phi][theta][beam]["osp_h"]["mlog"] = self._vna.measure(self.zna_direction, 1)
                            rtn_el[phi][theta][beam]["osp_h"]["phase"] = self._vna.measure(self.zna_direction, 2)
                    rtn["el"] = rtn_el
        return rtn

    def teardown(self):
        pass

