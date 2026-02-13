from device.ats_instrument import ats_instrument
import time

ats1800c_resource_name = "TCPIP::169.254.2.10::200::SOCKET"


class ats_1800c(ats_instrument):
    def __init__(self, resource_name=ats1800c_resource_name):
        super().__init__(resource_name)
        self.set_write_termination("\x00")
        self.set_read_termination("\x00")
    
    ####################################################################
    # system
    #################################################################### 
    def reset(self):
        expected_rtn = "1"
        self.write_and_read("*RST", expected_rtn)
        time.sleep(2)

    def set_dut_power(self, power):
        assert power in [0, 1]
        expected_rtn = "1"
        self.write_and_read("CONT:SYST:DUT:APOW {}".format(power), expected_rtn)
        time.sleep(0.5)
    
    def get_system_error(self):
        expected_rtn = "AZI, 0, ELE, 0"
        self.write_and_read("SYST:ERR?", expected_rtn)

    def get_system_state(self):
        return self.query("SYST:STAT?")

    def set_system_power(self, power):
        assert power in [0, 1]
        expected_rtn = "1"
        self.write_and_read("CONT:SYST:APOW {}".format(power), expected_rtn)
        time.sleep(0.5)

    def get_system_power(self):
        return self.query("CONT:SYST:APOW?")

    def get_temperature(self):
        return self.query("CONT:SYST:TEMP?")

    ####################################################################
    # azimuth
    #################################################################### 
    def get_azim_pos(self):
        return self.query("SENS:AZIM:POS?")

    def get_azim_busy(self):
        command = "SENS:AZIM:BUSY?"
        expected_rtn = "0"
        
        self.writing_n_waiting(command, expected_rtn)
        

    def set_azim_pos(self, target):
        print("set_azim_pos1")
        command = "CONT:AZIM:POS:TARG {}".format(target)
        print("set_azim_pos2")
        expected_rtn = "1"
        self.write_and_read(command, expected_rtn)
        print("set_azim_pos3")
        self.trigger_azim_start()
        print("set_azim_pos4")

    def trigger_azim_start(self):
        expected_rtn = "1"
        self.write_and_read("CONT:AZIM:STAR", expected_rtn)
        self.get_azim_busy()
        # self.get_system_error()

    def trigger_azim_stop(self):
        self.write("CONT:AZIM:STOP")
        time.sleep(0.5)

    ####################################################################
    # elevation
    #################################################################### 
    def get_elev_pos(self):
        return self.query("SENS:ELEV:POS?")

    def get_elev_busy(self):
        command = "SENS:ELEV:BUSY?"
        expected_rtn = "0"
        self.writing_n_waiting(command, expected_rtn)

    def set_elev_pos(self, target):
        print("set_elev_pos1")
        command = "CONT:ELEV:POS:TARG {}".format(target)
        expected_rtn = "1"
        self.write_and_read(command, expected_rtn)
        print("set_elev_pos2")
        self.trigger_elev_start()
        print("set_elev_pos3")

    def trigger_elev_start(self):
        expected_rtn = "1"
        self.write_and_read("CONT:ELEV:STAR", expected_rtn)
        
        self.get_elev_busy()
        
        # self.get_system_error()
        

    def trigger_elev_stop(self):
        expected_rtn = "1"
        self.write_and_read("CONT:ELEV:STOP", expected_rtn)
        time.sleep(0.5)

    ####################################################################
    # feed switcher
    #################################################################### 
    def set_fesw_power(self, power):
        assert power in [0, 1]
        self.write("CONT:FESW:APOW {}".format(power))
        time.sleep(0.5)

    def get_fesw_power(self):
        return self.query("CONT:FESW:APOW?")

    def set_fesw_pos(self, target):
        assert target in [1, 2, 3, 4]
        self.write("CONT:FESW:POS:TARG {}".format(target))
        time.sleep(0.5)
        self.trigger_fesw_start()
        time.sleep(0.5)

    def get_fesw_busy(self):
        return self.query("SENS:FESW:BUSY?")

    def trigger_fesw_start(self):
        self.write("CONT:FESW:STAR")
        time.sleep(0.5)
        while self.get_fesw_busy() == 1:
            time.sleep(0.5)

    def trigger_fesw_stop(self):
        self.write("CONT:FESW:STOP")
        time.sleep(0.5)

    def writing_n_waiting(self, command, expected_rtn):

        while True:
            self.write(command)
            print("catr write={}".format(command))
            qq = self.read()
            print("catr read={}".format(qq))
            if expected_rtn in qq:
                break
            time.sleep(0.5)

    def write_and_read(self, command, expected_rtn):
        self.write(command)
        print("catr write={}".format(command))
        while True:
            qq = self.read()
            print("catr read={}".format(qq))
            if expected_rtn in qq:
                break
            time.sleep(0.5)






















