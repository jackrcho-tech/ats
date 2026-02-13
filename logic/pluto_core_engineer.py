import time
import requests
import os
import datetime
from device.ats_cmp200 import ats_cmp200
from device.ats_gelato import ats_gelato
from device.ats_iris import ats_iris
from device.ats_switch import ats_switch
from device.ats_slide_m2 import ats_slide_m2
from device.ats_cmw100 import ats_cmw100
from device.ats_znb8 import ats_znb8
from device.ats_power_switch import ats_power_switch
from device.ats_udc import ats_udc
from logic.ats_sync import ats_sync
from tool.logger import logger

py_path = os.path.dirname(os.path.realpath(__file__)) + "\\"
sys_log_path = py_path + "sys_log.txt"

MAX_SG_POWER = -15.0
# MIDDLE_FREQ_IF = "4300E+6"

class pluto_core_engineer(object):
    def __init__(self, product_type="gelato"):
        self._logger = logger
        self._slide = None
        self._product_type = product_type
        self._retry_timeout = 600
        self._sync = ats_sync()
        self._aim_connect = False
        self._switch_connect_1 = False
        self._switch_connect_2 = False
        self.action_initiate()
        self.sg_power = {}
        self.sa_power = {}

    def teardown(self):
        try:
            self._cmw100.close()
        except:
            self._logger.seq("cmw100 close failed")
        try:
            self._the_aim.close()
        except:
            self._logger.seq("aim close failed")
        try:
            self._the_switch_1.close()
        except:
            self._logger.seq("switch 1 close failed")
        try:
            self._the_switch_2.close()
        except:
            self._logger.seq("switch 2 close failed")
        try:
            self._udc.close()
        except:
            self._logger.seq("UDC close failed")
        

    def action_initiate(self):
        self._cmw100 = ats_cmw100()
        try:
            self._vna = ats_znb8()
        except Exception as e:
            self._logger.seq("znb8 not appeared: {}".format(e))
        else:
            self._vna.rf_off_all(1)
            self._vna.rf_off_all(2)

    def action_aim(self, config):
        if config['pol'] == 'v':
            pol_v_beam = config['beam']
            pol_h_beam = 0
        elif config["pol"] == "h":
            pol_v_beam = 0
            pol_h_beam = config["beam"]

        self._the_aim.set_phase_beam(pol_v_beam, pol_h_beam, self._current_dir)
        self._the_aim.set_direction(self._current_dir)

    def action_switch(self, config):
        if config["index"] == "1":
            self._the_switch_1.set_port(config["port"])
        elif config["index"] == "2":
            self._the_switch_2.set_port(config["port"])

    def action_udc(self):
        self._udc.set_direction(self._current_dir)

    def slide_handle_exception(self):
        self.slide_close()
        self.slide_power_cycle()

    def slide_open(self):
        if self._slide is not None:
            self._logger.seq("slide_open passed due to reopen")
            return
        time_start = time.time()
        while time.time() - time_start < self._retry_timeout:
            try:
                self._logger.seq("slide_open try")
                self._slide = ats_slide_m2()
            except:
                self._logger.seq("slide_open exception")
                self.slide_handle_exception()
                continue
            break
        self._logger.seq("slide_open done")

    def slide_close(self):
        if self._slide is not None:
            self._slide.close_all()
            self._slide = None
        self._logger.seq("slide_close")

    def action_slide(self, config):
        x_pos = config["x"]
        y_pos = config["y"]
        time_start = time.time()
        while time.time() - time_start < self._retry_timeout:
            try:
                self._slide.pmove([x_pos, y_pos])
            except:
                self._logger.seq("slide pmove exception")
                self.slide_handle_exception()
                self.slide_open()
                continue
            break
        if time.time() - time_start > self._retry_timeout:
            self._logger.seq("action_slide handling exception timeout")
            raise Exception("action_slide handling exception timeout")
        time.sleep(0.3)

    def instrument_prepare(self):
        if self._current_dir == "tx":
            self._cmw100.config_pluto_tx_64qam()
        else:
            self._cmw100.config_pluto_rx()
    
    def instument_freq(self, freq):
        self._cmw100.sg_config("freq", freq)
        self._cmw100.sa_config("freq", freq)

    def instrument_port(self, config):
        switch_index = config["switch"]["index"]
        pol = config["aim"]["pol"]
        if self._current_dir == "tx":
            if pol == "v":
                self._cmw100.sg_config("port", "ON, OFF, OFF, OFF, OFF, OFF, OFF, OFF")
                self._cmw100.sa_config("port", "2")
            else:
                self._cmw100.sg_config("port", "OFF, OFF, ON, OFF, OFF, OFF, OFF, OFF")
                self._cmw100.sa_config("port", "4")
        else:
            if pol == "v":
                self._cmw100.sg_config("port", "OFF, ON, OFF, OFF, OFF, OFF, OFF, OFF")
                self._cmw100.sa_config("port", "1")
            else:
                self._cmw100.sg_config("port", "OFF, OFF, OFF, ON, OFF, OFF, OFF, OFF")
                self._cmw100.sa_config("port", "3")

    def instrument_power_range(self, sg_power=None, sa_power=None):
        if sg_power is not None:
            self._cmw100.sg_config("level", sg_power)
        if sa_power is not None:
            self._cmw100.sa_config("exp_power", sa_power)
        self._logger.seq("sg power={} , sa expected power={}".format(sg_power, sa_power))

    def tune_power_tx(self, config):

        # self._logger.seq("\n\ninstrument_measure_tx_1 start\n\n")

        freq = self._current_freq["if"]
        pol = config["aim"]["pol"]
        DEFAULT_SG_POWER = -30.0
        self.sg_power["tx"][freq][pol] = DEFAULT_SG_POWER
        self._logger.seq("set sg_power[tx][{}][{}]={}".format(freq, pol, self.sg_power["tx"][freq][pol]))
        tx_power = self.instrument_measure_tx(config)
        cali_tx_power = tx_power - config["instru"]["eirp_offset"]["tx"][freq]
        self._logger.seq("[TUNE POWER TX] check point A")
        self._logger.seq("[TUNE POWER TX] tx_power={}".format(tx_power))
        self._logger.seq("[TUNE POWER TX] eirp_offset={}".format(config["instru"]["eirp_offset"]["tx"][freq]))
        self._logger.seq("[TUNE POWER TX] cali_tx_power={}".format(cali_tx_power))
        if cali_tx_power < config["criteria"]["eirp"]:
            difference = config["criteria"]["eirp"] - cali_tx_power
            self.sg_power["tx"][freq][pol] = self.sg_power["tx"][freq][pol] + difference
            self._logger.seq("set sg_power[tx][{}][{}]={}".format(freq, pol, self.sg_power["tx"][freq][pol]))
            if self.sg_power["tx"][freq][pol] >= MAX_SG_POWER:
                self._logger.seq("[TUNE POWER TX] tune MAX during difference")
                self.sg_power["tx"][freq][pol] = MAX_SG_POWER
                self._logger.seq("set sg_power[tx][{}][{}]={}".format(freq, pol, self.sg_power["tx"][freq][pol]))
                return
            self._logger.seq("[TUNE POWER TX] difference={}".format(difference))
            tx_power = self.instrument_measure_tx(config)
            cali_tx_power = tx_power - config["instru"]["eirp_offset"]["tx"][freq]
            self._logger.seq("[TUNE POWER TX] check point B")
            self._logger.seq("[TUNE POWER TX] tx_power={}".format(tx_power))
            self._logger.seq("[TUNE POWER TX] eirp_offset={}".format(config["instru"]["eirp_offset"]["tx"][freq]))
            self._logger.seq("[TUNE POWER TX] cali_tx_power={}".format(cali_tx_power))
            while cali_tx_power < config["criteria"]["eirp"]:
                if self.sg_power["tx"][freq][pol] >= MAX_SG_POWER:
                    self._logger.seq("[TUNE POWER TX] tune MAX during 0.5")
                    self.sg_power["tx"][freq][pol] = MAX_SG_POWER
                    self._logger.seq("set sg_power[tx][{}][{}]={}".format(freq, pol, self.sg_power["tx"][freq][pol]))
                    return
                self._logger.seq("[TUNE POWER TX] add 0.5")
                self.sg_power["tx"][freq][pol] = self.sg_power["tx"][freq][pol] + 0.5
                self._logger.seq("set sg_power[tx][{}][{}]={}".format(freq, pol, self.sg_power["tx"][freq][pol]))
                tx_power = self.instrument_measure_tx(config)
                cali_tx_power = tx_power - config["instru"]["eirp_offset"]["tx"][freq]
                self._logger.seq("[TUNE POWER TX] check point C")
                self._logger.seq("[TUNE POWER TX] tx_power={}".format(tx_power))
                self._logger.seq("[TUNE POWER TX] eirp_offset={}".format(config["instru"]["eirp_offset"]["tx"][freq]))
                self._logger.seq("[TUNE POWER TX] cali_tx_power={}".format(cali_tx_power))

    def instrument_measure_tx(self, config):

        # self._logger.seq("\n\ninstrument_measure_tx start\n\n")
        freq = self._current_freq["if"]
        pol = config["aim"]["pol"]
        self.instrument_power_range(self.sg_power["tx"][freq][pol], 0)
        self.instrument_prepare()
        self._cmw100.measure_pluto_tx()
        tx_power = self._cmw100.tx_power()
        self._logger.seq("instrument_measure_tx 1st time tx_power={}".format(tx_power))
        sa_power = tx_power + 15.0
        self.instrument_power_range(self.sg_power["tx"][freq][pol], sa_power)
        self.instrument_prepare()
        self._cmw100.measure_pluto_tx()
        tx_power = self._cmw100.tx_power()
        self._logger.seq("instrument_measure_tx 2nd time tx_power={}".format(tx_power))
        return tx_power

    def instrument_measure_rx_1(self, config):

        # self._logger.seq("\n\ninstrument_measure_rx_1 start\n\n")

        freq = self._current_freq["if"]
        pol = config["aim"]["pol"]
        DEFAULT_SG_POWER = -20.0
        DEFAULT_SA_POWER = 0.0
        self.sg_power["rx"][freq][pol] = DEFAULT_SG_POWER

        tx_power = self.instrument_measure_rx(config)

        cali_tx_power = tx_power - config["instru"]["eirp_offset"]["rx"][self._current_freq["if"]]
        # self._logger.seq("[rxa] cali_tx_power={}".format(cali_tx_power))
        # self._logger.seq("tx_power={}".format(tx_power))
        # self._logger.seq("eirp_offset={}".format(config["instru"]["eirp_offset"]["rx"][self._current_freq["if"]]))
        # if cali_tx_power < config["criteria"]["eirp"]:
        #     difference = config["criteria"]["eirp"] - cali_tx_power
        #     self.sg_power["rx"][freq][pol] = self.sg_power["rx"][freq][pol] + difference
        #     self.sa_power["rx"][freq][pol] = self.sg_power["rx"][freq][pol] + difference
        #     self._logger.seq("tune RX sg power[{}][{}]={}".format(freq, pol, self.sg_power["rx"][freq][pol]))
        #     self._logger.seq("tune RX sa power[{}][{}]={}".format(freq, pol, self.sa_power["rx"][freq][pol]))
        #     tx_power = self.instrument_measure_rx(config)
        #     cali_tx_power = tx_power - config["instru"]["eirp_offset"]["rx"][self._current_freq["if"]]
            # while cali_tx_power < config["criteria"]["eirp"]:
            #     if self.sg_power["rx"][freq][pol] >= MAX_SG_POWER:
            #         break
            #     self._logger.seq("add 0.5")
            #     self.sg_power["rx"][freq][pol] = self.sg_power["rx"][freq][pol] + 0.5
            #     self.sa_power["rx"][freq][pol] = self.sg_power["rx"][freq][pol] + 0.5
            #     self._logger.seq("tune RX sg power[{}][{}]={}".format(freq, pol, self.sg_power["rx"][freq][pol]))
            #     self._logger.seq("tune RX sa power[{}][{}]={}".format(freq, pol, self.sa_power["rx"][freq][pol]))
            #     tx_power = self.instrument_measure_rx(config)
            #     cali_tx_power = tx_power - config["instru"]["eirp_offset"]["rx"][self._current_freq["if"]]
        
        # self._logger.seq("final RX sg power[{}][{}]={}".format(freq, pol, self.sg_power["rx"][freq][pol]))
        # self._logger.seq("final RX sa power[{}][{}]={}".format(freq, pol, self.sa_power["rx"][freq][pol]))
        # self._logger.seq("\n\ninstrument_measure_rx_1 end\n\n")
        return tx_power

    def instrument_measure_rx(self, config):
        # self._logger.seq("\n\ninstrument_measure_rx start\n\n")

        freq = self._current_freq["if"]
        pol = config["aim"]["pol"]
        # self.instrument_power_range(self.sg_power["rx"][freq][pol], self.sa_power["rx"][freq][pol])
        self.instrument_power_range(self.sg_power["rx"][freq][pol], 0)
        self.instrument_prepare()
        tx_power = self._cmw100.measure_pluto_rx()
        self._logger.seq("instrument_measure_rx tx_power={}".format(tx_power))

        # self._logger.seq("\n\ninstrument_measure_rx end\n\n")

        return tx_power
        
    def instrument_measure(self, config):

        # self._logger.seq("\n\ninstrument_measure start, config = {}\n\n".format(config))

        direction = self._current_dir
        beam = config["aim"]["beam"]
        pol = config["aim"]["pol"]
        freq = self._current_freq["if"]

        
        if beam == "1":
            if pol == "v":
                self.sg_power[direction][freq] = {}

        middle_freq_if = self._sync.pluto_freqs_if[1]
        if direction == "tx":
            if freq == middle_freq_if:
                if beam == "1":
                    self.tune_power_tx(config)
                else:
                    self.sg_power[direction][freq][pol] = self.sg_power[direction][middle_freq_if][pol]
            else:
                self.sg_power[direction][freq][pol] = -20.0


            # self._logger.seq("\n\nwatch self.sg_power = {}\n\n".format(self.sg_power))
            tx_power = self.instrument_measure_tx(config)
            cali_tx_power = tx_power - config["instru"]["eirp_offset"][direction][freq]
            evm = self._cmw100.evm()
            self._logger.seq("[TX MEASURE RESULT] tx_power = {}, cali_tx_power = {}, evm = {}".format(tx_power, cali_tx_power, evm))
            rtn = {"evm": evm, "eirp": cali_tx_power}
        else:
            # if beam == "1":
            #     if pol == "v":
            #     tx_power = self.instrument_measure_rx(config)
            # else:
            self.sg_power[direction][freq][pol] = -20.0

            tx_power = self.instrument_measure_rx(config)
            cali_tx_power = tx_power - config["instru"]["eirp_offset"]["rx"][self._current_freq["if"]]
            # gain = cali_tx_power - self.sg_power["rx"][freq][pol]
            gain = cali_tx_power - self.sg_power[direction][freq][pol]
            self._logger.seq("[RX MEASURE RESULT] tx_power = {}, cali_tx_power = {}, gain = {}".format(tx_power, cali_tx_power, gain))
            rtn = {"gain": gain}

        rtn["sg_power"] = self.sg_power[direction][freq][pol]
        return rtn

    def preset(self):
        self.sg_power["tx"] = {}
        self.sa_power["tx"] = {}
        self.sg_power["rx"] = {}
        self.sa_power["rx"] = {}
    
    def run(self, config):
        rtn = {}
        self.action_slide(config["slide"])
        for direction in ["tx", "rx"]:
            
            self._current_dir = direction
            self.action_switch(config["switch"])
            self.instrument_port(config)
            self.action_udc()
            self.action_aim(config["aim"]) 
            rtn[direction] = {}
            for freq in config["freq"]:
                if freq["rf"] not in self._sync.pluto_freqs_enabled_rf:
                    continue
                self._logger.seq("========================================================================================================================")
                self._logger.seq("CORE RUN START: beam={}, pol={}, direction={}, freq={}".format(config["aim"]["beam"], config["aim"]["pol"], direction, freq))
                self._current_freq = freq
                self.instument_freq(freq["if"])
                rtn[direction][freq["rf"]] = self.instrument_measure(config)
                self._logger.seq("CORE RUN END: beam={}, pol={}, direction={}, freq={}".format(config["aim"]["beam"], config["aim"]["pol"], direction, freq))
                self._logger.seq("CORE RUN RESULT: rtn={}, ".format(rtn[direction][freq["rf"]]))
                self._logger.seq("========================================================================================================================\n\n")
        return rtn

    def slide_reset_position(self):
        self.action_slide({"x": 0, "y": 0})

    def aim_connect(self, com):
        if self._product_type == "gelato":
            self._the_aim = ats_gelato("COM" + str(com), 230400, 180)
        elif self._product_type == "iris":
            self._the_aim = ats_iris("COM" + str(com), 230400, 180)
        else:
            return False
        if self._the_aim.open() is True:
            # self._logger.seq("aim is opened")
            self._the_aim.pluto_rft_init()
            self._aim_connect = True
            return True
        return False

    def aim_disconnect(self, com):
        self._the_aim.close()

    def aim_save_fbs(self):
        return self._the_aim.save_fbs()

    def switch_connect(self, index, com):
        if index == 1:
            self._the_switch_1 = ats_switch("COM" + str(com))
            if self._the_switch_1.open() is True:
                self._switch_connect_1 = True   
                return self._switch_connect_1
        if index == 2:
            self._the_switch_2 = ats_switch("COM" + str(com))
            if self._the_switch_2.open() is True:
                self._switch_connect_2 = True        
                return self._switch_connect_2
        return False

    def udc_connect(self, com):
        config = {}
        config["port_name"] = "COM" + str(com)
        config["baudrate"] = 230400
        config["read_timeout"] = 3
        config["lo"] = 21.6
        if self._product_type == "gelato":
            config["lo"] = 21.6
        elif self._product_type == "iris":
            config["lo"] = 24

        self._udc = ats_udc(config)
        if self._udc.open() is True:
            self._udc.pluto_init()
            return True
        return False
    
    def device_check(self):
        if self._aim_connect is True and self._switch_connect_1 is True and self._switch_connect_2 is True:
            return True
        return False
    
    def slide_power_cycle(self):
        return
        url = "http://192.168.17.72/cgi-bin/control2.cgi?user=admin&passwd=admin&target=2&control=0"
        response = requests.get(url)
        self._logger.seq(response.text)
        response.close()
        time.sleep(10)
    
        url = "http://192.168.17.72/cgi-bin/control2.cgi?user=admin&passwd=admin&target=2&control=1"
        response = requests.get(url)
        self._logger.seq(response.text)
        response.close()
        time.sleep(10)






