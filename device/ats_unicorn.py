from tool.ssh_remote import ssh_remote
from tool.pather import pather
from interface.ats_serial import ats_serial
import time
import re
import threading
import xml.etree.ElementTree as ET
from device.ats_aim import ats_aim

class ats_unicorn(ats_aim):
    def __init__(self, host_addr="10.10.50.10", username="root", password="root", port_name="", baudrate=115200, read_timeout=120):
        super().__init__(port_name, baudrate, read_timeout)
        self._terminated_character = "\n"
        self.open()
        self._end_string = "ATK_DONE_OK"
        self._aim_xml_path = "/etc/ru-controller/aim.xml"
        self.config_ssh(host_addr, username, password)
        self.init_aim()

    def serial_check(self, term, timeout=120):
        time_start = time.time()
        while time.time() - time_start < timeout:
            rtn = self.read(term)
            if term in rtn:
                return True
        return False

    def config_ssh(self, host_addr, username, password):
        print("host_addr={}".format(host_addr))
        self.local_file_path = pather.gen_config_path("aim.xml")
        remote_host = host_addr
        remote_username = username
        remote_password = password
        self._ssh = ssh_remote(remote_host, remote_username, remote_password)

    def config_aim_xml(self, xml_data):
        self._ssh.updata_xml(self._aim_xml_path, xml_data)
        self.set_aim()

    def aim_command(self, command):
        self._ssh.write_command(command)

    def stop_aim(self):
        self.aim_command("echo stop-aim > /etc/ru-controller/cmd")

    def set_aim(self):
        self.aim_command("echo set-aim > /etc/ru-controller/cmd")

    def init_aim(self, band="1"):
        band = "devmem 0x0d000000 32 {};".format(band)
        lo = "multi-boot-tool 4372lo 8000000 > /dev/ttyPS0;"
        # export PATH=/sbin/:$PATH; echo stop-aim > /etc/ru-controller/cmd; devmem 0x43c00044 32 0x00050005;multi-boot-tool 4372lo 8000000 > /dev/ttyPS0;devmem 0x0d000000 32 1;devmem 0x0d000100 32 0;echo stop > /sys/class/remoteproc/remoteproc0/state ; rm -rf /var/lib/ru-controller/aim-unicorn-beam-* ;kill -9 `pgrep ru_ctr`; ru_ctr > /dev/console 2>&1 &
        # export PATH=/sbin/:$PATH; echo stop-aim > /etc/ru-controller/cmd; devmem 0x43c00044 32 0x00050005;multi-boot-tool 4372lo 8000000 > /dev/ttyPS0;devmem 0x0d000000 32 1;devmem 0x0d000100 32 0;echo stop > /sys/class/remoteproc/remoteproc0/state ; rm -rf /var/lib/ru-controller/aim-unicorn-beam-* ;kill -9 `pgrep ru_ctr`; ru_ctr > /dev/console 2>&1 &
        # command = "export PATH=/sbin/:$PATH; echo stop-aim > /etc/ru-controller/cmd; devmem 0x43c00044 32 0x00050005; " + lo + " " + band + " " + "echo stop > /sys/class/remoteproc/remoteproc0/state ; kill -9 `pgrep ru_ctr`;ru_ctr &"
        # command = "export PATH=/sbin/:$PATH; echo stop-aim > /etc/ru-controller/cmd; devmem 0x43c00044 32 0x00050005; multi-boot-tool 4372lo 8000000 > /dev/ttyPS0;  devmem 0x0d000100 32 0;devmem 0x0d000000 32 1;echo stop > /sys/class/remoteproc/remoteproc0/state ; rm -rf /var/lib/ru-controller/aim-unicorn-beam-* ;kill -9 `pgrep ru_ctr`; ru_ctr > /dev/console 2>&1 &"
        # command = "export PATH=/sbin/:$PATH; echo stop-aim > /etc/ru-controller/cmd; devmem 0x43c00044 32 0x00050005;" + lo + band + "devmem 0x0d000100 32 0;echo stop > /sys/class/remoteproc/remoteproc0/state ; rm -rf /var/lib/ru-controller/aim-unicorn-beam-* ;echo evan hhi; kill  `pgrep ru_ctr`; sleep 3 ;kill -9 `pgrep ru_ctr`; ru_ctr > /dev/console 2>&1 &"
        command = "export PATH=/sbin/:$PATH; echo stop-aim > /etc/ru-controller/cmd; devmem 0x43c00044 32 0x00050005;" + lo + band + "devmem 0x0d000100 32 0;echo stop > /sys/class/remoteproc/remoteproc0/state"
        print("unicorn reset: {}".format(command))
        self.aim_command(command)
        command = "export PATH=/sbin/:$PATH; rm -rf /var/lib/ru-controller/aim-unicorn-beam-* ;kill  `pgrep ru_ctr` > /dev/ttyPS0 ;sleep 4;kill -9 `pgrep ru_ctr` > /dev/ttyPS0 ; ru_ctr > /dev/ttyPS0 &"
        print("unicorn init: {}".format(command))
        self.aim_command(command)
        self.serial_check("Unicorn initialization is done")
        
    def set_phase_beam(self, polvFreq, polvBeam, polhFreq, polhBeam, direction="tx"):
        pass

    def set_direction(self, direction):
        assert direction in ["tx", "rx"]
        if direction == "tx":
            self.config_aim_xml({"test-mode": "1",
                                 "spdt-control": "0 0 1"})
        else:
            self.config_aim_xml({"test-mode": "2",
                                 "spdt-control": "1 0 1"})

    def set_rf_path(self, direction, pol, aim, unit, element):
        self.write_and_read("aimctl uccmd admv4828_w_bypass_ch {}_{}_{}_{}_{}_{}_{}_{}_{}_{}".format(aim, pol, direction, unit, element, 0, 0, 0, 0, 1))
        # if direction == "0":
        #     tm_direction = "1"
        #     spdt = "0 0 1"
        # else:
        #     tm_direction = "2"
        #     spdt = "1 0 1"
        # rf_path = "{} {} {} {} {} {} {} {}".format(aim, pol, direction, unit, element, 0, 0, 0)
        # aim_pol = "{} {}".format(aim, pol)
        # self.config_aim_xml({"test-mode": tm_direction,
        #                      "spdt-control": spdt,
        #                      "params": rf_path,
        #                      "trx-control": [rf_path, aim_pol]})
        # rtn = self.serial_check("ATK_DONE_OK")
        # print("serial_check={}".format(rtn))
    
    def set_lo(self, lo, lo_double=False): # 2xLO-> lo_double, else 4xLO
        if lo_double is True: # 2xLO
            _lo = (float)(lo) * 2
            multiple = 2
            self.write_and_read("aimctl lo {} 0x40".format((lo*1000000)))
        elif lo_double is False: # 4xLO
            multiple = 4
            _lo = lo
            self.write_and_read("aimctl lo {}".format((lo*1000000)))
        command = "aimctl uccmd admv1128_w_lo_filter {}_{}".format(multiple, _lo)
        self.write_and_read(command)

    def set_pol(self, pol):
        if pol.lower() == "v":
            command = "aimctl uccmd bfr_w_ch_on_off 1_1_0"
        else:
            command = "aimctl uccmd bfr_w_ch_on_off 1_0_0"
        self.write_and_read(command)

    def set_beam(self, vid, hid):
        command = "aimctl uccmd bfr_w_beam_sw_hv {}_{}".format(vid, hid)
        self.write_and_read(command)

    def set_trx_port_mode(self, direction="tx", common_port="1", mode="internal"): 
        if direction.lower() == "tx":
            _direction = 0
        elif direction.lower() == "rx":
            _direction = 1
        if common_port.lower() == "combine":
            _port = 0
        elif common_port.lower() == "branch":
            _port = 1
        if mode.lower() == "internal":
            _mode = 0
        elif mode.lower() == "external":
            _mode = 1
        command = "aimctl uccmd unicorn_w_trx_set {}_{}_{}".format(_direction, _port, _mode)
        self.write_and_read(command)

    def set_lo_side(self, direction="tx", side="low"):
        if direction.lower() == "tx":
            _direction = "0"
        elif direction.lower() == "rx":
            _direction = "1"
        if side.lower() == "low":
            _side = "0"
        elif side.lower() == "high":
            _side = "1"
        command = "aimctl uccmd admv1128_w_side_lo {}_{}".format(_direction, _side)
        self.write_and_read(command)

    def initialize_catr(self, params):
        band = params["band"]
        lo = params["lo"]
        lo_double = params["lo_double"]
        side = params["side"]
        common_port = params["common_port"]
        mode = params["mode"]
        self.write_and_read("aimctl uccmd admv4828_w_tc_enable 0")
        self.set_nvm_band(band)
        self.init_aim1()
        self.set_lo(lo, lo_double)
        self.set_lo_side(side)
        self.set_trx_port_mode(common_port, mode)
        self.set_phase_beam()

    def get_temperature(self):
        rtn = self.write_and_read("aimctl uccmd admv4828_r_temperature 1")
        pattern = r'\[(\d+)\]'
        match = re.search(pattern, rtn)
        extracted_number = match.group(1)
        return (int)(extracted_number)
    
    def set_nvm_band(self, band = "0"):
        self.write_and_read("aimctl uccmd admv4828_w_band {}".format(band))
    
    def upload_needed_file(self):
        aim_number = 4
        for i in range(aim_number):
            local_path = pather.gen_config_path("data.bin.{}".format(i+1))
            self._ssh.file_upload(local_path, self._remote_path)
            local_path = pather.gen_config_path("aim-unicorn-beam-{}.csv".format(i+1))
            self._ssh.file_upload(local_path, self._remote_path)

    def init_aim1(self):
        self.write_and_read("aimctl restart")

    def set_internal_trx(self):
        self.write("aimctl uccmd unicorn_rw_mem 0x43c00024_0x000FFFF3")
        # temp
        self.write("aimctl uccmd udc_w_lo_filter 4_5.125")












