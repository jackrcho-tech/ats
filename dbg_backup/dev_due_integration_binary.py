import serial
import threading
import time
import signal
import re
import sys

from tool.ssh_remote import ssh_remote
local_file_path = '/home1/evan/ats_due/output.bin'
remote_file_path = '/home/root/output.bin'
remote_host = '192.168.17.84'
remote_username = 'root'
remote_password = 'analog'
ssh = ssh_remote(remote_host, remote_username, remote_password)





# topic: serial port
port = '/dev/ttyUSB0'
baud_rate = 115200
serial_port_zcu102 = serial.Serial(port, baud_rate, timeout=0)

b_fw_finished = False
b_fw_waiting = False
b_dump_finished = False
b_sigint = False

# fw config
test_config = {"DL_FFTS_IN_OUT": 
                         {"fw_waiting_term": "enabled - DL_FFTS_IN_OUT",
                          "path_golden": "/mnt/sd-mmcblk0p1/evan_tmp/20230608xsa_case1b_FFTS_inout_52us_202306092154_refine.txt.bin",
                          "md5_golden": "",
                          "test_case": "11"
                         },
               "DL_TIQH": 
                         {"fw_waiting_term": "enabled - DL_TIQH",
                          "path_golden": "/mnt/sd-mmcblk0p1/evan_tmp/20230608xsa_case1b_TIQH_52us_202306091145_refine.txt.bin",
                          "md5_golden": "",
                          "test_case": "3"
                         },
               "DL_FIQH": 
                         {"fw_waiting_term": "enabled - DL_FIQH",
                          "path_golden": "/mnt/sd-mmcblk0p1/evan_tmp/20230608xsa_case1b_FIQH_52us_202306091539_refine.txt.bin",
                          "md5_golden": "",
                          "test_case": "1"
                         }
              }

dump_finished_term = "Dump finish!"
fw_finished_term = "RU Controller is terminated !"
test_case = "DL_TIQH"
test_case = "DL_FIQH"
test_case = "DL_FFTS_IN_OUT"
fw_waiting_term = test_config[test_case]["fw_waiting_term"]

resource_zcu102 = "TCPIP::192.168.17.11::5060::SOCKET"
path_momory = "output.bin"
path_golden = test_config[test_case]["path_golden"]

# due config
scp = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.scp"
orstx = "C:\\Users\\andrew\\2022_0804\\test.orstx"
module = "0"
pcap = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.pcap"
rfra = "0"

# topic: regular expression
pattern_addr = r'buff addr: (\w+)'
pattern_len = r'buff_len: (\w+)'

buffer = b""

# topic: threading
def thread_reading_worker():
    global b_fw_finished
    global b_fw_waiting
    global b_dump_finished
    global serial_port_zcu102
    global buffer
    global buff_addr
    global buff_len
    global b_sigint
    global dump_finished_term
    global fw_finished_term
    global fw_waiting_term

    while b_fw_finished is False and b_sigint is False:
        data = serial_port_zcu102.read(8192)
        buffer += data
        while b"\n" in buffer and b_sigint is False:
            line, buffer = buffer.split(b"\n", 1)
            line = line.decode()
            print(line)
            if dump_finished_term in line:
                b_dump_finished = True
            if fw_waiting_term in line:
                b_fw_waiting = True
            # if "buff addr" in line:
                match = re.search(pattern_addr, line)
                if match:
                    buff_addr = match.group(1)
                    print("buff_addr={}".format(buff_addr))
                match = re.search(pattern_len, line)
                if match:
                    buff_len = match.group(1)
                    print("buff_len={}".format(buff_len))
            if fw_finished_term in line:
                print("check: fw_finished_term")
                b_fw_finished = True

    print("leaving thread_reading_worker")

# topic: signal handler
def signal_handler(signal, frame):
    global b_sigint

    print("Received ctrl+c, terminating...")
    b_sigint = True
    print("terminating 1...")
    serial_port_zcu102.write(b'\x03')
    print("terminating 2...")
    serial_port_zcu102.close()
    print("terminating 3...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

thread_reading = threading.Thread(target=thread_reading_worker)
thread_reading.start()

serial_port_zcu102.write("ru_ctr\n".encode())

while b_fw_waiting is False:
    time.sleep(0.1)

print("start due")

resource_zcu102 = "TCPIP::127.0.0.1::5060::SOCKET"
resource_zcu102 = "TCPIP::192.168.17.11::5060::SOCKET"
# topic: instrument control, VISA and SCPI commands
import pyvisa
rm = pyvisa.ResourceManager()
due = rm.open_resource(resource_zcu102)
due.write_termination = "\n"
due.read_termination = "\n"
idn = due.query("*IDN?")
print("due idn={}".format(idn))

ru_mac = ""
du_mac = ""
speed_ethernet = "1,1"
speed_mplane = ""
ref_clock = "1"
ptp_mode = "2"
ptp_multicast = "1"
ptp_domain = "24"
trigger_mode = "0"

due.query("ORAN:REST:INSTrument:CONFigure:RUMAC {};*OPC?".format(ru_mac))
due.query("ORAN:REST:INSTrument:CONFigure:DUMAC {};*OPC?".format(du_mac))
due.query("ORAN:REST:INSTrument:CONFigure:QSFP:SPEed {};*OPC?".format(speed_ethernet))
due.query("ORAN:REST:INSTrument:CONFigure:PTP:REFClock {};*OPC?".format(ref_clock))
due.query("ORAN:REST:INSTrument:CONFigure:PTP:MODe {};*OPC?".format(ptp_mode))
due.query("ORAN:REST:INSTrument:CONFigure:PTP:MULTicast {};*OPC?".format(ptp_multicast))
due.query("ORAN:REST:INSTrument:CONFigure:PTP:DOMain {};*OPC?".format(ptp_domain))
due.query("ORAN:REST:INSTrument:CONFigure:TRIGger:MODe {};*OPC?".format(trigger_mode))


due.query("ORAN:IMPOrt:WAVeform:CONFigure {},{};*OPC?".format(scp, orstx))
due.query("ORAN:REST:MODule{}:PCAP:LOAD {};*OPC?".format(module, pcap))
due.query("ORAN:REST:MODule{}:PLAYer:RFRAme {};*OPC?".format(module, rfra))
due.query("ORAN:REST:MODule{}:PLAYer:STARt;*OPC?".format(module))

while b_dump_finished is False:
    time.sleep(0.1)

serial_port_zcu102.write(b'\x03')

while b_fw_finished is False:
    time.sleep(0.1)

due.query("ORAN:REST:MODule{}:PLAYer:STOP;*OPC?".format(module))

serial_port_zcu102.timeout = 1

# topic: linux commands via serial port, including writing, reading and parsing
command_memread = "memread {} {}\n".format(buff_addr, buff_len)
serial_port_zcu102.write(command_memread.encode())
data = serial_port_zcu102.readline().decode().strip()
data = serial_port_zcu102.readline().decode().strip()
data = serial_port_zcu102.readline().decode().strip()
data = serial_port_zcu102.readline().decode().strip()

command_md5 = "md5sum {}\n".format(path_momory)
serial_port_zcu102.write(command_md5.encode())
data = serial_port_zcu102.readline().decode().strip()
data = serial_port_zcu102.readline().decode().strip()
md5_memory = (data.split())[0]
data = serial_port_zcu102.readline().decode().strip()

command_md5 = "md5sum {}\n".format(path_golden)
serial_port_zcu102.write(command_md5.encode())
data = serial_port_zcu102.readline().decode().strip()
data = serial_port_zcu102.readline().decode().strip()
md5_golden = (data.split())[0]
data = serial_port_zcu102.readline().decode().strip()

print("md5_memory={}\nmd5_golden={}\n".format(md5_memory, md5_golden))

if md5_memory == md5_golden:
    print("comparison passed !")
else:
    print("comparison failed !")
    ssh.file_download(remote_file_path, local_file_path)


serial_port_zcu102.close()








