
import serial
import threading
import time
import signal
import re
import sys

port = '/dev/ttyUSB0'
baud_rate = 115200
serial_port_zcu102 = serial.Serial(port, baud_rate, timeout=0)

b_fw_finished = False
b_dump_finished = False
b_sigint = False

dump_finished_term = "Dump finish!"
fw_finished_term = "RU Controller is terminated !"

buffer = b""

pattern_addr = r'buff addr: (\w+)'
pattern_len = r'buff_len: (\w+)'


def thread_reading_worker():
    global b_fw_finished
    global b_dump_finished
    global serial_port_zcu102
    global buffer
    global buff_addr
    global buff_len
    global b_sigint

    while b_fw_finished is False and b_sigint is False:
        try:
            data = serial_port_zcu102.read(1024)
        except:
            continue
        buffer += data
        while b"\n" in buffer and b_sigint is False:
            line, buffer = buffer.split(b"\n", 1)
            print(line)
            if dump_finished_term in line:
                b_dump_finished = True
            if "buff addr" in line:
                match = re.search(pattern_addr, line)
                if match:
                    buff_addr = match.group(1)
                    print("buff_addr={}".format(buff_addr))
                match = re.search(pattern_len, line)
                if match:
                    buff_len = match.group(1)
                    print("buff_len={}".format(buff_len))
            if fw_finished_term in line:
                b_fw_finished = True

    print("leaving thread_reading_worker")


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

serial_port_zcu102.write("ru_ctr\n")



import pyvisa
rm = pyvisa.ResourceManager()
due = rm.open_resource("TCPIP::192.168.17.11::5060::SOCKET")
due.write_termination = "\n"
due.read_termination = "\n"
idn = due.query("*IDN?")
print("due idn={}".format(idn))
ptp_state = due.query("ORAN:REST:MODule0:PTP:STATe?")
print("due ptp_state={}".format(ptp_state))
due.close()

scp = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.scp"
orstx = "C:\\Users\\andrew\\2022_0804\\test.orstx"
module = "0"
pcap = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.pcap"
rfra = "0"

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


num_buff_addr = int(buff_addr, 16)
num_buff_len = int(buff_len, 16)

reading_byte = 8
devmem_format = reading_byte * 8

num_buff_len = num_buff_len/reading_byte

print("num_buff_addr={}".format(num_buff_addr))
print("num_buff_len={}".format(num_buff_len))

print("Reading memory ...")

mem_data_all = []
for index in range(num_buff_len):
    if b_sigint is True:
        break
    addr = num_buff_addr + index * reading_byte
    # command = "devmem 0x{} {}\r\n".format(format(addr, 'x'), "b")
    command = "devmem 0x{} {}\r\n".format(format(addr, 'x'), devmem_format)
    # print("command={}".format(command))
    serial_port_zcu102.write(command)
    data = serial_port_zcu102.readline().strip()
    print("data1={}".format(data))
    data = serial_port_zcu102.readline().strip()
    print("data2={}".format(data))

    hex_string = data[2:][::-1]
    byte_list = [hex_string[i:i+2][::-1] for i in range(0, len(hex_string), 2)]
    print("byte_list={}".format(byte_list))
    mem_data_all.extend(byte_list)
    
    data = serial_port_zcu102.readline().strip()
    print("data3={}".format(data))




def read_lines_after_keyword(filename, keyword, start_line, end_line):
    lines_to_read = []
    with open(filename, 'r') as file:
        lines = file.readlines()

        keyword_index = -1
        for i, line in enumerate(lines):
            if keyword in line:
                keyword_index = i
                break

        if keyword_index != -1:
            start_index = keyword_index + start_line
            end_index = keyword_index + end_line + 1

            if start_index >= 0 and end_index <= len(lines):
                lines_to_read = lines[start_index:end_index]

    return lines_to_read


symbol_index = 0
# filename = "/Users/yofan/Documents/due/20230608xsa_case1b_FIQH_52us_202306091539.txt"
filename = "/home1/evan/ats_due/20230608xsa_case1b_FIQH_52us_202306091539.txt"
keyword = "Read Symbol {} from MB".format(symbol_index)
start_line = 4
end_line = 828
rtn = read_lines_after_keyword(filename, keyword, start_line, end_line)
# print("rtn={}".format(rtn))

sort_order = [3, 2, 1, 0, 7, 6, 5, 4, 11, 10, 9, 8, 15, 14, 13, 12]

golden_data_all = []

for line in rtn:
    hex_string = line.replace(" ", "").replace("\n", "")
    hex_string = hex_string[4:]
    byte_list = [hex_string[i:i+2] for i in range(0, len(hex_string), 2)]
    byte_list = [byte_list[index] for index in sort_order]  
    golden_data_all.extend(byte_list)


# print("golden_data_all={}".format(golden_data_all))


len_mem = len(mem_data_all)
len_golden = len(golden_data_all)
print("len_mem={}".format(len(mem_data_all)))
print("len_golden={}".format(len(golden_data_all)))

b_perfect_match = True
# if len_mem == len_golden:
if True:
    for index in range(len_mem):
        if mem_data_all[index] != golden_data_all[index]:
            b_perfect_match = False
            print("differ:\nmem_data_all[{}]={}\ngolden_data_all[{}]={}".format(index, mem_data_all[index], index, golden_data_all[index]))

if b_perfect_match is True:
    print("perfectly matched !")




serial_port_zcu102.close()

