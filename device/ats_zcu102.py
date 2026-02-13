from interface.ats_serial import ats_serial
from tool.ssh_remote import ssh_remote
from tool.logger import logger
from tool.pather import pather
from device.ats_power_switch import ats_power_switch
import time
import re
import serial
import threading
import os
import datetime

class ats_zcu102(object):
    def __init__(self, config):

        self._oru_config = config

        self._logger = logger

        ps_ip = config["power_switch"]["ip"]
        ps_user = config["power_switch"]["user"]
        ps_password = config["power_switch"]["password"]
        self.power_switch = ats_power_switch(ps_ip, ps_user, ps_password)
        self._ps_target = config["power_switch"]["target"]

        self._xml_path = config["xml_path"]
        self._conf_xml = config["conf_xml"]
        self._fw_dump_finished_term = config["fw_dump_finished_term"]
        self._fw_terminated_term = config["fw_terminated_term"]
        self._fw_ready_term = None

        self.state_reset()

        self._serial_port_name = config["serial_port_name"]
        self._serial_port_baudrate = config["serial_port_baudrate"]
        self._serial_port_read_timeout = config["serial_port_read_timeout"]
        self.config_serial_port()
        self._serial_lock = threading.Lock()

        if config["mb_message_enabled"].lower() == "true":
            self._mb_message_enabled = True
        else:
            self._mb_message_enabled = False

        self._prompt = config["prompt"]

        self._environment_files_path = config["enviromnet_files_path"]
        if config["system_setup_enabled"].lower() == "true":
            self.system_setup(config)
        if config["system_setup_enabled_minor"].lower() == "true":
            self.system_setup_minor(config)

        self._ssh_host = config["ssh_host"]
        self._ssh_user = config["ssh_user"]
        self._ssh_password = config["ssh_password"]
        

        self.pattern_addr = r'buff addr: (\w+)'
        self.pattern_len = r'buff_len: (\w+)'

        self.config_ssh()
        self.config_conf()
        self.preset_cufw()

    def preset_cufw(self):
        xml_path = os.path.join(os.path.dirname(self._xml_path), "cufw.xml")
        self._ssh.updata_xml(xml_path, self._oru_config["general_cufw_xml"])

    def system_setup(self, config):
        self._logger.print("zcu102 system setup start", "ORU")
        self._thread_reading = threading.Thread(target=self.thread_reading_worker)
        self._thread_reading.start()
        files_path = self._environment_files_path
        self.system_write_and_wait(command="cp {}/system_images/* /mnt/sd-mmcblk0p1/ && sync".format(files_path), timeout=60)
        self.system_write_and_wait(command="shutdown -h -P -t 0 now", wait_term="reboot: Power down", timeout=60)
        self.power_switch.power_cycle(self._ps_target, 60)
        self.system_write_and_wait(wait_term=self._prompt, timeout=200)
        self.system_write_and_wait(command="mkdir -p /etc/ru-controller")
        self.system_write_and_wait(command="mkdir -p /lib/firmware")
        self.system_write_and_wait(command="cp {}/*.xml /etc/ru-controller/".format(files_path))
        self.system_write_and_wait(command="cp {}/{} /lib/firmware/rpu0_cufw".format(files_path, config["rpu0_cufw"]))
        self.system_write_and_wait(command="cp {}/ru_ctr /usr/bin/".format(files_path))
        self.system_write_and_wait(command="cp {}/memread /usr/bin/".format(files_path))
        self.system_write_and_wait(command="cp {}/libaries/* /usr/lib/".format(files_path))
        self.stop_read_threading()
        self._logger.print("zcu102 system setup end\n", "ORU")

    def system_setup_minor(self, config):
        self._thread_reading = threading.Thread(target=self.thread_reading_worker)
        self._thread_reading.start()
        files_path = self._environment_files_path
        self.system_write_and_wait(command="mkdir -p /etc/ru-controller")
        self.system_write_and_wait(command="mkdir -p /lib/firmware")
        self.system_write_and_wait(command="cp {}/*.xml /etc/ru-controller/".format(files_path))
        self.system_write_and_wait(command="cp {}/{} /lib/firmware/rpu0_cufw".format(files_path, config["rpu0_cufw"]))
        self.system_write_and_wait(command="cp {}/ru_ctr /usr/bin/".format(files_path))
        self.system_write_and_wait(command="cp {}/memread /usr/bin/".format(files_path))
        self.system_write_and_wait(command="cp {}/libaries/* /usr/lib/".format(files_path))
        self.stop_read_threading()

    def system_reboot(self):

        self._logger.print("zcu102 system reboot start", "ORU")
        self.state_reset()
        self._thread_reading = threading.Thread(target=self.thread_reading_worker)
        self._thread_reading.start()
        files_path = self._environment_files_path
        self.system_write_and_wait(command="shutdown -h -P -t 0 now", wait_term="reboot: Power down", timeout=60)
        self.b_current_serial_checked = False
        retry_count = -1
        retry_limit = 5
        while self.b_current_serial_checked is False and retry_count < retry_limit:
            retry_count = retry_count + 1
            self.power_switch.power_cycle(self._ps_target)
            self.system_write_and_wait(wait_term=self._prompt, timeout=200)

        self.system_write_and_wait(command="mkdir -p /etc/ru-controller")
        self.system_write_and_wait(command="mkdir -p /lib/firmware")
        self.system_write_and_wait(command="cp {}/*.xml /etc/ru-controller/".format(files_path))
        self.system_write_and_wait(command="cp {}/{} /lib/firmware/rpu0_cufw".format(files_path, config["rpu0_cufw"]))
        self.system_write_and_wait(command="cp {}/ru_ctr /usr/bin/".format(files_path))
        self.system_write_and_wait(command="cp {}/memread /usr/bin/".format(files_path))
        self.system_write_and_wait(command="cp {}/libaries/* /usr/lib/".format(files_path))
        self.system_write_and_wait(command="ifconfig eth1 192.168.17.81")
        self.stop_read_threading()
        self._logger.print("zcu102 system setup end\n", "ORU")

        time.sleep(5)

        self.config_ssh()
        self.config_conf()
        self.preset_cufw()

    def state_reset(self):
        self.kp = False
        self.b_fw_ready = False
        self.b_fw_dump_finished = False
        self.b_fw_terminated = False
        self.stop_reading_worker = False

        self.current_serial_check_term = ""
        self.b_current_serial_checked = False

        self.buff_addr = ""
        self.buff_len = ""

        # command = "rm output.bin"
        # self.system_write(command)

    def config_serial_port(self):
        self._serial_port = ats_serial(self._serial_port_name, self._serial_port_baudrate, self._serial_port_read_timeout)

    def config_ssh(self):
        self._ssh = ssh_remote(self._ssh_host, self._ssh_user, self._ssh_password)

    def system_write(self, command):
        self._serial_port.write("{}\n".format(command))

    def system_write_and_wait(self, command="", wait_term="#", timeout=10):

        self.b_current_serial_checked = False
        self.current_serial_check_term = wait_term
        if len(command) > 0:
            self._serial_port.write("{}\n".format(command))
        time_start = time.time()
        while self.b_current_serial_checked is False and time.time() - time_start < timeout:
            time.sleep(0.1)
        # self._logger.print("self.b_current_serial_checked = {}".format(self.b_current_serial_checked))
        return self.b_current_serial_checked


    def close(self):
        self.stop_all()
        self._serial_port.close()

    def config_conf(self):
        xml_path = os.path.join(os.path.dirname(self._xml_path), "conf.xml")
        self._ssh.updata_xml(xml_path, self._conf_xml)

    def config(self, config):
        self._fw_ready_term = config["fw_ready_term"]
        self._cufw_xml = config["cufw_xml"]
        if "sha" in config.keys():
            self._sha = config["sha"]
        else:
            self._sha = None
        self._title = config["title"]

        xml_path = os.path.join(os.path.dirname(self._xml_path), "cufw.xml")
        self._ssh.updata_xml(xml_path, self._cufw_xml)
        time.sleep(3)

    
    def pre_run(self, config):
        self._logger.print("state reset", "ORU")
        self.state_reset()

        self._logger.print("config XML", "ORU")
        self.config(config)
        self._logger.print("config XML done", "ORU")

        self._thread_reading = threading.Thread(target=self.thread_reading_worker)
        self._thread_reading.start()

        time.sleep(1)

        self._logger.print("perform ru_ctr", "ORU")
        self.system_write("ru_ctr")

    def run(self, config):

        self.pre_run(config)

        retry = 3
        while self.b_fw_ready is False and retry > 0:
            timeout = 5
            time_start = time.time()
            while time.time() - time_start < timeout:
                if self.b_fw_ready is True:
                    break
                time.sleep(1)
            if self.b_fw_ready is True:
                break
            retry = retry - 1
            self.stop_all()
            time.sleep(3)
            self.pre_run(config)
        time.sleep(3)

        if self.b_fw_ready is True:
            self._logger.print("fw ready", "ORU")
        else:
            self._logger.print("fw NOT ready", "ORU")
        return self.b_fw_ready

    def fw_ready(self):
        return self.b_fw_ready

    def fw_terminated(self):
        return self.b_fw_terminated

    def fw_dump_finished(self):
        return self.b_fw_dump_finished

    def stop_all(self):
        # self._logger.print("zcu102 stop_all")
        if self.b_fw_terminated is False:
            self.stop_fw()
        self.stop_read_threading()

    def stop_read_threading(self):
        self.stop_reading_worker = True
        # time.sleep(5)
        if self._thread_reading.is_alive():
            self._thread_reading.join(20)

    def stop_fw(self):
        self._logger.print("stop fw", "ORU")
        self.system_write("\x03")

        timeout = 180
        time_start = time.time()
        while self.b_fw_terminated is False and time.time() - time_start < timeout:
            time.sleep(1)
        if self.b_fw_terminated is False:
            self._logger.print("fw termination abnormal", "ORU")
        else:
            self._logger.print("fw terminated", "ORU")
        return self.b_fw_terminated


    def check_sha(self):
        if self._sha is not None:
            result = "FAILED"
            current_sha = ""
            try:
                current_sha = self.mem_compare()
            except Exception as e:
                self._logger.print("mem_compare exception:{}".format(e))
            else:
                if current_sha == self._sha:
                    result = "PASSED"
            return [result, current_sha]
            

    def mem_compare(self):

        self.current_serial_check_line = ""
        command = "memread {} {}".format(self.buff_addr, self.buff_len)
        self.system_write(command)
        
        self.b_current_serial_checked = False
        self.current_serial_check_term = "  output.bin"
        command = "sha1sum output.bin"
        # self.current_serial_check_term = "  /etc/ru-controller/aim.xml"
        # command = "sha1sum /etc/ru-controller/aim.xml"
        self.system_write(command)

        # to do: timeout mechanism
        while self.b_current_serial_checked is False and self.kp is False:
            time.sleep(0.1)

        # self._logger.print("self.current_serial_check_line = {}".format(self.current_serial_check_line))
        current_sha = self.current_serial_check_line.replace("  output.bin\r\n", "")
        if current_sha != self._sha:
        # if True:
            # prefix = "passed"
            if current_sha != self._sha:
                prefix = "failed"
            current_time = datetime.datetime.now()
            time_string = current_time.strftime("%Y_%m_%d_%H_%M_%S")
            file_name = "{}_output_{}_{}.bin".format(prefix, self._title, time_string)
            local_file_path = pather.gen_log_path(file_name)
            local_file_path = local_file_path.replace(" ", "_")
            remote_file_path = "output.bin"
            self._ssh.file_download(remote_file_path, local_file_path)
        return current_sha

    def thread_reading_worker(self):
        while self.stop_reading_worker is False:
            self._serial_lock.acquire()
            if self._serial_port.data_in_waiting() is True:
                line = self._serial_port.read_line()
                self._serial_lock.release()
                if self._mb_message_enabled is True:
                    self._logger.print("{}".format(line), "MB")
            else:
                self._serial_lock.release()
                time.sleep(0.1)
                continue

            if "Kernel panic".lower() in line.lower():
                self.kp = True

            if len(self.current_serial_check_term) > 0:
                # self._logger.print("self.current_serial_check_term={}".format(self.current_serial_check_term))
                if self.current_serial_check_term in line:
                    self.current_serial_check_line = line
                    self.b_current_serial_checked = True
                    self.current_serial_check_term = ""
            if self._fw_dump_finished_term in line:
                time.sleep(3)
                self._logger.print("fw dump finish", "ORU")
                self.b_fw_dump_finished = True
            if self._fw_ready_term is not None and self._fw_ready_term in line:
                # self._logger.print("fw ready")
                self.b_fw_ready = True
                if self._sha is not None:
                    match = re.search(self.pattern_addr, line)
                    if match:
                        self.buff_addr = match.group(1)
                        self._logger.print("buff_addr = {}".format(self.buff_addr), "ORU")
                    match = re.search(self.pattern_len, line)
                    if match:
                        self.buff_len = match.group(1)
                        self._logger.print("buff_len = {}".format(self.buff_len), "ORU")
            if self._fw_terminated_term in line:
                # self._logger.print("fw terminate")
                time.sleep(1)
                self.b_fw_terminated = True


