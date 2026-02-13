from device.ats_s5040a import ats_s5040a
from device.ats_zcu102 import ats_zcu102
import signal
import sys
import time

oru = None


def signal_handler(signal, frame):
    print("Received ctrl+c, terminating...")
    oru.stop_all()
    print("Received ctrl+c, terminated")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)


config = {"xml_path": "/etc/ru-controller/",
          "serial_port_name": "/dev/ttyUSB4",
          "serial_port_baudrate": 115200, 
          "serial_port_read_timeout": 0, 
          "ssh_host": "192.168.17.46", 
          "ssh_user": "root", 
          "ssh_password": "analog",
          "conf_xml": {".//hmc7044/enabled": "false",
                       ".//ad9988/enabled": "false",
                       ".//cufw/enabled": "true"},
           "fw_dump_finished_term": "Dump finish!",
           "fw_terminated_term": "RU Controller is terminated !"}

# test_config = {"title":"DL case1b for FIQH regression",
#                "due_file_path": "C:\\Users\\ATS\\case1b\\",
#                "due_file_name": "case1b_FR2_200M_60K_TM31_phaseoff_40slots",
#                "fw_ready_term": "enabled - DL_FIQH",
#                "cufw_xml":{".//firmware/enabled": "true",
#                            ".//c-vlan-tag": "0",
#                            ".//u-vlan-tag": "0",
#                            ".//eaxc-id-value": "1",
#                            ".//board-version": "0",
#                            ".//cmpr-type": "0",
#                            ".//cmpr-dl-bit-length": "9",
#                            ".//cmpr-ul-bit-length": "9",
#                            ".//gps-en": "false",
#                            ".//gps-clkout": "false",
#                            ".//nco-freq-in-khz": "3800000",
#                            ".//bb-ctrl-word": "00 00 00 00",
#                            ".//test-replay-file-path": "/mnt/sd-mmcblk0p1/cufw/case1b_symb_0_1_2_3.bin",
#                            ".//test-buff-usage": "2",
#                            ".//test-case": "1",
#                            ".//test-start-symb": "0",
#                            ".//test-symb-num": "560",
#                            ".//test-replace-file-path": "/mnt/sd-mmcblk0p1/ats/case1b_symb_0_1_2_3.bin"},
#                "sha": "e84b3dee8617810666887c314dfc528248d4734f"}
#                # "sha": "c3583bcde5cf133ae000b8875a10ce7e0b1ad894"}

# test_config = {"title":"DL case1b for FFTS regression",
#                "due_file_path": "C:\\Users\\ATS\\case1b\\",
#                "due_file_name": "case1b_FR2_200M_60K_TM31_phaseoff_40slots",
#                "fw_ready_term": "enabled - DL_FFTS_IN_OUT",
#                "cufw_xml":{".//firmware/enabled": "true",
#                            ".//c-vlan-tag": "0",
#                            ".//u-vlan-tag": "0",
#                            ".//eaxc-id-value": "1",
#                            ".//board-version": "0",
#                            ".//cmpr-type": "0",
#                            ".//cmpr-dl-bit-length": "9",
#                            ".//cmpr-ul-bit-length": "9",
#                            ".//gps-en": "false",
#                            ".//gps-clkout": "false",
#                            ".//nco-freq-in-khz": "3800000",
#                            ".//bb-ctrl-word": "00 00 00 00",
#                            ".//test-replay-file-path": "/mnt/sd-mmcblk0p1/cufw/case1b_symb_0_1_2_3.bin",
#                            ".//test-buff-usage": "2",
#                            ".//test-case": "14",
#                            ".//test-start-symb": "0",
#                            ".//test-symb-num": "560",
#                            ".//test-replace-file-path": "/mnt/sd-mmcblk0p1/ats/case1b_symb_0_1_2_3.bin"},
#                "sha": "680c93efec55be6d4647c318fab0aece025d6aa1"}

test_config = {"title":"DL case1b for TIQH regression",
               "due_file_path": "C:\\Users\\ATS\\case1b\\",
               "due_file_name": "case1b_FR2_200M_60K_TM31_phaseoff_40slots",
               "fw_ready_term": "enabled - DL_TIQH",
               "cufw_xml":{".//firmware/enabled": "true",
                           ".//c-vlan-tag": "0",
                           ".//u-vlan-tag": "0",
                           ".//eaxc-id-value": "1",
                           ".//board-version": "0",
                           ".//cmpr-type": "0",
                           ".//cmpr-dl-bit-length": "9",
                           ".//cmpr-ul-bit-length": "9",
                           ".//gps-en": "false",
                           ".//gps-clkout": "false",
                           ".//nco-freq-in-khz": "3800000",
                           ".//bb-ctrl-word": "00 00 00 00",
                           ".//test-replay-file-path": "/mnt/sd-mmcblk0p1/cufw/case1b_symb_0_1_2_3.bin",
                           ".//test-buff-usage": "2",
                           ".//test-case": "3",
                           ".//test-start-symb": "0",
                           ".//test-symb-num": "560",
                           ".//test-replace-file-path": "/mnt/sd-mmcblk0p1/ats/case1b_symb_0_1_2_3.bin"},
               "sha": "32be3e732ac9036660f58d3be03d64c28042684c"}



# due = ats_s5040a()

oru = ats_zcu102(config)

oru.run(test_config)

# due.run(test_config)

while oru.fw_dump_finished() is False:
    time.sleep(1)

oru.stop_fw()

# due.stop()

oru.result()

oru.stop_all()

oru.close()

# due.close()















