from device.ats_s5040a import ats_s5040a
from device.ats_zcu102 import ats_zcu102
import time

config = {
          "oru":{"power_switch":{
                    "ip": "192.168.17.17",
                    "user": "admin",
                    "password": "admin"},
                 "xml_path": "/etc/ru-controller/",
                 "serial_port_name": "/dev/ttyUSB4",
                 "serial_port_baudrate": 115200, 
                 "serial_port_read_timeout": 0, 
                 "ssh_host": "192.168.17.32", 
                 "ssh_user": "root", 
                 "ssh_password": "analog",
                 "conf_xml": {".//hmc7044/enabled": "false",
                              ".//ad9988/enabled": "false",
                              ".//cufw/enabled": "true"},
                 "fw_dump_finished_term": "Dump finish!",
                 "fw_terminated_term": "RU Controller is terminated !"},
          "due":{"ru_mac": "00:11:22:33:44:56"}
          }

due = ats_s5040a(config["due"])
        
print("1")
due.transform_pcap()
print("2")
due.download_pcap_plain()
print("3")


import subprocess

def transform_plain():
    command = "cd /home1/evan/aether5g_oru_regression/dev && ./get_rawiq_from_plain_ul_case1b.awk pusch_plain.txt > pusch_pattern.txt"
    subprocess.run(command, shell=True)

transform_plain()
print("4")

        # from tool.ssh_remote import ssh_remote

# ssh_host = "192.168.17.11"
# ssh_user = "administrator"
# ssh_password = "keysight4u"
# ssh = ssh_remote(ssh_host, ssh_user, ssh_password)
# pcap_due_path = "C:\\Users\\ATS\\caseU1b\\qqq.pcap"
# pcap_local_path = "/home1/evan/aether5g_oru_regression/record.pcap"
# ssh.file_download(remote_file_path, local_file_path)



# due: upframe_pcap_filter.bat qqq.pcap
# 17.18: scp administrator@192.168.17.11:/C:/Users/ATS/output.txt /home1/evan/


# working_directory = "/home1/evan/aether5g_oru_regression"

# import subprocess

# command = ["cd", working_directory]
# subprocess.call(command)

# command = ["./upframe_pcap_filter.bat", "qqq.pcap"]
# subprocess.call(command)

# command = ["./get_rawiq_from_plain_ul_case1b.awk", "output.txt"]
# with open('pusch_to_check.txt', 'w') as output_file:
#     result = subprocess.run(command, stdout=output_file)

# ./get_rawiq_from_plain_ul_case1b.awk xxx.txt > pusch_output.txt

# from ftplib import FTP
# ftp_server = "192.168.17.11"
# port = 22


# username = "administrator"
# password = "keysight4u"


# local_file_path = "/Users/yofan/Documents/qqq.pcap"
# remote_file_path = "C:\\Users\\andrew\\2023_0712\\captured 2024-03-13-22-59-24.pcap"


# ftp = FTP()
# ftp.connect(ftp_server, port)
# ftp.login(username, password)


# with open(local_file_path, "wb") as file:
#     ftp.retrbinary("RETR " + remote_file_path, file.write)


# ftp.quit()
