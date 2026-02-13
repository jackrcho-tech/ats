from device.ats_instrument import ats_instrument
from logic.ats_sync import ats_sync
from tool.logger import logger
from tool.pather import pather
from tool.ssh_remote import ssh_remote
import time
import os
import subprocess
import datetime

# s5040a_resource_name = "TCPIP::192.168.99.10::5060::SOCKET"

s5040a_resource_name = "TCPIP::192.168.17.11::5060::SOCKET"


class ats_s5040a(ats_instrument):
    def __init__(self, config=None):
        super().__init__(s5040a_resource_name)
        self.set_timeout(300000)
        self._logger = logger
        self.set_write_termination("\n")
        self.set_read_termination("\n")
        self.module = "0"
        self.rfra_play = "0"
        self.rfra_record = "1"
        self._use = False
        self.ru_mac = config["ru_mac"]
        if config["system_setup_enabled"].lower() == "true":
            self.system_setup()
        self._ssh_host = "192.168.17.11"
        self._ssh_user = "administrator"
        self._ssh_password = "keysight4u"
        self._ssh = ssh_remote(self._ssh_host, self._ssh_user, self._ssh_password)

        self._last_scp = ""
        self._last_orstx = ""
        self._last_pcap = ""


    def system_setup(self, timeout=30):
        self._logger.print("DUE setup start", "DUE")

        self.query_2("ORAN:REST:SERVice:STOP")
        time.sleep(2)
        self.query_2("ORAN:REST:SERVice:STARt")
        
        # self.query_2("ORAN:REST:INSTrument:CONFigure:RUMAC {}".format(self.ru_mac))
        # self.query_2("ORAN:REST:MODule{}:CONFigure".format(self.module))

        self.query_3("ORAN:REST:MODule{}:CONFigure".format(self.module))

        time.sleep(80)

        
        # service_state = self.query("ORAN:REST:SERVice:STATe?")
        # self._logger.print("REST service state = {}".format(service_state), "DUE")

        # ptp_state = self.query("ORAN:REST:MODule{}:PTP:STATe?".format(self.module))
        # self._logger.print("ptp state = {}".format(ptp_state), "DUE")

        

        # time_start = time.time()
        # while ptp_state == "0" and time.time() - time_start < timeout:
        #     ptp_state = self.query("ORAN:REST:MODule{}:PTP:STATe?".format(self.module))
        #     self._logger.print("ptp state = {}".format(ptp_state))
        #     time.sleep(1)
        # self._logger.print("ptp state = {}".format(ptp_state))
        self._logger.print("DUE setup end", "DUE")

    def close(self):
        self.stop()
        self.reset_instru_config_xml()
        super().close()

    def config(self, scp, orstx, pcap):
        self._logger.print("Enter Config", "DUE")
        if self._last_scp != scp or self._last_orstx != orstx:
            self.query_2("ORAN:IMPOrt:WAVeform:CONFigure {},{}".format(scp, orstx))
            self._last_scp = scp
            self._last_orstx = orstx
        if self._last_pcap != pcap:
            self.query_2("ORAN:REST:MODule{}:PCAP:LOAD {}".format(self.module, pcap))
            self._pcap = pcap
        self._logger.print("Leave Config", "DUE")

    def start_play(self):
        self.query_2("ORAN:REST:MODule{}:PLAYer:RFRAme {}".format(self.module, self.rfra_play))
        self.query_2("ORAN:REST:MODule{}:PLAYer:STARt".format(self.module))

    def delete_win_file(self, path):
        command = "if exist {} del {}".format(path, path)
        self._ssh.write_command(command)

    def start_record_pr(self): # play => record
        self.delete_win_file("C:\\Users\\ATS\\record.pcap")
        self.delete_win_file("C:\\Users\\ATS\\output.txt")
        self.start_play()
        time.sleep(3)
        self.query_2("ORAN:REST:MODule{}:RECorder:RFRAme {}".format(self.module, self.rfra_record))
        self.query_2("ORAN:REST:MODule{}:RECorder:STARt".format(self.module))
        time.sleep(3)
        self.query_2("ORAN:REST:MODule{}:RECorder:STOP".format(self.module))
        time.sleep(3)
        pcap_saving = "C:\\Users\\ATS\\record.pcap"
        self.query_2("ORAN:REST:MODule{}:PCAP:SAVE {}".format(self.module, pcap_saving))
        time.sleep(3)

    def start_record_rp(self): # record => play
        self.delete_win_file("C:\\Users\\ATS\\record.pcap")
        self.delete_win_file("C:\\Users\\ATS\\output.txt")
        
        self.rfra_play = "1"
        self.query_2("ORAN:REST:MODule{}:PLAYer:RFRAme {}".format(self.module, self.rfra_play))
        self.query_2("ORAN:REST:MODule{}:RECorder:RFRAme {}".format(self.module, self.rfra_record))
        # time.sleep(5)
        self.query_2("ORAN:REST:MODule{}:RECorder:STARt".format(self.module))
        # self.start_play()
        # time.sleep(2)
        self.query_2("ORAN:REST:MODule{}:PLAYer:STARt".format(self.module))
        time.sleep(2)
        self.query_2("ORAN:REST:MODule{}:RECorder:STOP".format(self.module))
        time.sleep(2)
        pcap_saving = "C:\\Users\\ATS\\record.pcap"
        self.query_2("ORAN:REST:MODule{}:PCAP:SAVE {}".format(self.module, pcap_saving))
        time.sleep(2)

    def stop_play(self):
        if self._use == False:
            return
        self.query_2("ORAN:REST:MODule{}:PLAYer:STOP".format(self.module))

    # def stop_record(self):
    #     if self._use == False:
    #         return
    #     self.stop_play()
    #     self.query("ORAN:REST:MODule{}:RECorder:STOP;*OPC?".format(self.module))
    #     pcap_saving = "C:\\Users\\ATS\\pusch.pcap"
    #     self.query("ORAN:REST:MODule{}:PCAP:SAVE {};*OPC?".format(self.module, pcap_saving))
    #     time.sleep(3)
        

    def run(self, config):
        if "due_scp" not in config.keys():
            self._use = False
            return
        else:
            self._use = True

        scp = config["due_scp"]
        orstx = config["due_orstx"]
        pcap = config["due_pcap"]

        self.config(scp, orstx, pcap)

        if config["test_type"] == "3":
            if "record_logic" in config.keys():
                if config["record_logic"] == "rp":
                    self.start_record_rp()
            else:
                self.start_record_pr()
        elif config["test_type"] == "1" or config["test_type"] == "2":
            if "rfra_play" in config.keys():
                self.rfra_play = config["rfra_play"]
            else:
                self.rfra_play = 0
            self.start_play()

    def stop(self):
        self.stop_play()

    def transform_pcap(self, config):
        self._logger.print("Transform pcap to plain", "DUE")
        working_directory = "C:\\Users\\ATS"
        command = "cd {} && {} record.pcap".format(working_directory, config["bat"])
        self._ssh.write_command(command, 400)
        
    def download_failed_pcap(self, config):
        self._logger.print("Download recorded pcap", "DUE")
        remote_path = "C:\\Users\\ATS\\record.pcap"
        current_time = datetime.datetime.now()
        time_string = config["timestamp"]
        title = config["title"]
        
        file_name = "failed_{}_{}.pcap".format(title, time_string)
        local_path = pather.gen_log_path(file_name)
        local_path = local_path.replace(" ", "_")
        try:
            self._ssh.file_download(remote_path, local_path)
        except Exception as e:
            self._logger.print("Download recorded pcap exception:{}".format(e))

    def download_pcap_plain(self):
        self._logger.print("Download plain text", "DUE")
        remote_path = "C:\\Users\\ATS\\output.txt"
        local_path = pather.gen_dev_path("output.txt")
        try:
            self._ssh.file_download(remote_path, local_path)
        except Exception as e:
            return [False, "Download plain text exception occurred: {}".format(e)]
        else:
            return [True, ""]


    def reset_instru_config_xml(self):
        self._ssh.due_reset_instru_config_xml()


