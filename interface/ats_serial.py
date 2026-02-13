import time
import os
import serial
import serial.tools.list_ports
import threading

class ats_serial(object):
    def __init__(self, port_name, baudrate = 115200, read_timeout = 0):
        # self._terminated_chr = "\r\n"
        self._timeout = read_timeout
        self._serial_port = serial.Serial(port_name, baudrate, timeout=read_timeout)

    def write_in_thread(self, command_string):
        try:
            self._serial_port.write(command_string.encode())
        except Exception as e:
            print("ats_serial write_in_thread exception")
            raise Exception("ats_serial write_in_thread exception")

    def write(self, command_string):
        write_thread = threading.Thread(target=self.write_in_thread, args=(command_string,))
        write_thread.start()
        write_thread.join(timeout=10)
        if write_thread.is_alive():
            print("ats_serial write exception")
            raise Exception("ats_serial write exception")

    def flush(self):
        while self._serial_port.in_waiting > 0:
            self._serial_port.read(self._serial_port.in_waiting)

    def data_in_waiting(self):
        return self._serial_port.in_waiting > 0
    
    def read_line(self):
        return self._serial_port.readline().decode('utf-8', errors='ignore')

    def read(self, end_string, cs=True):
        start = time.time()
        reading_lines = ""
        while time.time() - start < self._timeout:
            reading_line = self._serial_port.readline().decode('utf-8', errors='ignore')
            # print("\n[serial port read]: {}\n".format(reading_line))
            # print("reading_line={}".format(reading_line))
            reading_lines += reading_line
            if isinstance(end_string, str):
                if end_string in reading_lines:
                    break
                elif cs is False:
                    if end_string.lower() in reading_lines.lower():
                        break
            elif isinstance(end_string, list):
                found = False
                for a_string in end_string:
                    if a_string in reading_lines:
                        found = True
                        break
                if found is True:
                    break
        # print("\nSerial port reading: {}\n".format(reading_lines))
        if time.time() - start > self._timeout:
            raise Exception("ats_serial read exceed timeout")
        return reading_lines

    def close(self):
        self._serial_port.close()

