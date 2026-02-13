###############################################################

# atk_bk_to_petalinux
# scp F:\evan\Unicorn_20240202_4pcs\aim.xml root@10.10.50.10:/etc/ru-controller/

# echo set-aim > /etc/ru-controller/cmd

# export PATH=/sbin/:$PATH; stop-aim; devmem 0x43c00044 32 0x00050005; multi-boot-tool 4372lo 5200000; devmem 0x0d000000 32 0x01; echo stop > /sys/class/remoteproc/remoteproc0/state ; kill -9 `pgrep ru_ctr`; ru_ctr &;

###############################################################
# import paramiko
# import xml.etree.ElementTree as ET
# from tool.pather import pather

# host = "10.10.50.10"
# username = "root"
# password = "root"
# port = 22
# remote_file_path = "/etc/ru-controller/aim.xml"
# local_file_path = pather.gen_config_path("aim.xml")
# _ssh = paramiko.SSHClient()
# _ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
# _ssh.connect(host, port, username, password)
# sftp = _ssh.open_sftp()
# # remote_file = sftp.file(remote_file_path, 'r')
# sftp.get(remote_file_path, local_file_path)

# tree = ET.parse(local_file_path)
# root = tree.getroot()
# finding_key = "test-mode"
# for element in root.iter(finding_key):
#     print(element.text)
#     element.text = "1"
#     print(element.text)
# tree.write(local_file_path)
# sftp.put(local_file_path, remote_file_path)
# # remote_file.close()
# sftp.close()
# _ssh.close()
###############################################################
###############################################################
# from tool.ssh_remote import ssh_remote

# remote_file_path = "/etc/ru-controller/aim.xml"
# host = "10.10.50.10"
# username = "root"
# password = "root"
# ssh = ssh_remote(host, username, password)
# # ssh.updata_xml([["test-mode", "0"]])
# ssh.updata_xml([["trx-control", "1 0 0 0 0 0 0", "1 0"], ["trx-control", "1 1 0 0 0 0 0", "1 1"]])
###############################################################

host = "10.10.50.10"
username = "root"
password = "root"
com = "20"
from device.ats_unicorn import ats_unicorn
aim = ats_unicorn(host, username, password, "COM{}".format(com))

aim.set_rf_path("0", "0", "1", "1", "1")