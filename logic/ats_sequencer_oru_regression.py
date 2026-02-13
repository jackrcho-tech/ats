from device.ats_s5040a import ats_s5040a
from device.ats_zcu102 import ats_zcu102
from device.ats_n9042b_eth import ats_n9042b_eth
from logic.ats_sequencer import ats_sequencer
from tool.logger import logger
from tool.pather import pather
import time
import subprocess
import os
import datetime
# import threading

class ats_sequencer_oru_regression(ats_sequencer):
    def __init__(self, config):
        super().__init__(config)
        self._logger = logger
        self._oru = ats_zcu102(config["oru"])
        if config["oru"]["system_setup_enabled"].lower() == "true":
            config["due"]["system_setup_enabled"] = "true"
        self._due = ats_s5040a(config["due"])
        try:
            self._sa = ats_n9042b_eth()
        except:
            self._logger.print("SA offline")
        if config["sw"]["log_enabled"].lower() == "true":
            self._logger.enable_seq = True
        self.results = []

    def preset(self):
        self._oru.preset_cufw()

    def run(self):
        for config in self.config["testing_items"]:

            # if "reboot" in config.keys():
            #     if config["reboot"].lower() == "true":
            #         self._oru.system_reboot()
            #         self._due.system_setup()

            result = {}
            title = config["title"]
            result["title"] = title
            result["retried"] = retry_count = 0
            test_type = config["test_type"]

            current_time = datetime.datetime.now()
            result["timestamp"] = config["timestamp"] = current_time.strftime("%Y_%m_%d_%H_%M_%S")

            retry_limit = 0
            if "retry" in config.keys():
                retry_limit = config["retry"]
            
            if config["enabled"].lower() != "true":
                result["result"] = ["SKIPPED"]
                self.results.append(result)
                continue

            self._logger.print("========{} start========".format(title))

            while retry_count <= retry_limit:
                b_running = False
                try:
                    b_running = self._oru.run(config)
                except Exception as e:
                    self._logger.print("oru running exception: {}".format(e))
                    self._logger.print("oru running exception: oru system_reboot")
                    self._oru.system_reboot()
                    self._logger.print("oru running exception: oru system_reboot done")
                    self._logger.print("oru running exception: due system_setup")
                    self._due.system_setup()
                    self._logger.print("oru running exception: due system_setup done")
                    continue
                else:
                    if b_running is False:
                        self._logger.print("oru running returned flase, break")
                        result["result"] = ["oru running returned flase, break"]
                        break

                self._due.run(config)

                if test_type == "1":
                    timeout = config["dump_timeout"]
                    time_start = time.time()
                    while self._oru.fw_dump_finished() is False and time.time() - time_start < timeout:
                        time.sleep(1)
                elif test_type == "2":
                    result["result"] = self.evm_measure(config)
                
                if self._oru.stop_fw() is False:
                    self._oru.system_reboot()
                    self._due.system_setup()
                    self._logger.print("reboot system due to stop fw exception")
                    continue

                self._due.stop()
                    
                if test_type == "1":
                    if self._oru.fw_dump_finished() is False and retry_limit > 0 :
                        result["result"] = ["FAILED", "timeout"]
                        retry_count = retry_count + 1
                        self._logger.print("Retry occurred[{}]: {}".format(retry_count, title))
                        continue
                    else:
                        result["result"] = self._oru.check_sha()
                elif test_type == "3":
                    result["result"] = self.check_iq(config)
                
                self._oru.stop_all()

                if retry_limit > 0 and result["result"][0] != "PASSED":
                    self._oru.system_reboot()
                    self._due.system_setup()
                    retry_count = retry_count + 1
                    self._logger.print("Retry(reboot) occurred[{}]: {}".format(retry_count, title))
                    continue
                else:
                    break

            result["retried"] = retry_count
            self.results.append(result)
            self._logger.print("========{} result: {}========\n".format(title, result))
        self.stop()

    def check_iq(self, config):
        self._due.transform_pcap(config)
        file_path = pather.gen_dev_path("output.txt")
        self.delete_file(file_path)
        result = self._due.download_pcap_plain()
        if result[0] is not True:
            self._due.download_failed_pcap(config)
            return ["FAILED", "Exception: {}".format(result[1])]
        self.transform_plain(config["awk"])

        file_path = pather.gen_dev_path("awk_output.txt")
        result = subprocess.run(["sha1sum", file_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode == 0:
            current_sha = result.stdout.decode().strip().split()[0]
            if current_sha == config["sha"]:
                return ["PASSED", current_sha]
            else:
                file_name = "failed_output_{}_{}.txt".format(config["title"], config["timestamp"])
                file_name = file_name.replace(" ", "_")
                command = "cp {} {}".format(pather.gen_dev_path("output.txt"), pather.gen_log_path(file_name))
                subprocess.run(command, shell=True)
                file_name = "failed_awk_output_{}_{}.txt".format(config["title"], config["timestamp"])
                file_name = file_name.replace(" ", "_")
                command = "cp {} {}".format(pather.gen_dev_path("awk_output.txt"), pather.gen_log_path(file_name))
                subprocess.run(command, shell=True)
                self._due.download_failed_pcap(config)
                return ["FAILED", current_sha]
        else:
            self._logger.print("sha1sum exception")
            return ["FAILED", "sha1sum exception"]
        
        return ["FAILED", "Unexpected result"]

    def stop(self):
        self._oru.close()
        self._due.close()

        result_lines = []
        result_lines.append(["Time", "Title", "Result", "Retry"])


        self._logger.print("========Regression Test Finished>>>>>>>>")
        current_time = datetime.datetime.now()
        csv_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")

        for result in self.results:
            self._logger.print("{}\t{}".format(result["title"], result["result"]))
            result_lines.append([result["timestamp"], result["title"], result["result"], result["retried"]])
        self._logger.print("<<<<<<<<Regression Test Finished========\n")
        
        self._logger.csv("oru_regression_result", csv_time, result_lines, "a")

    def evm_measure(self, config):
        self._sa.load_screen(config["sa_file_path"])
        values = self._sa.fetch_evm()
        self._logger.print("sa result = {}".format(values))
        result = "PASSED" if values["EVM (RMS)"] < config["evm_spec"] else "FAILED"
        return [result, values]

    def delete_file(self, file_path):
        if os.path.exists(file_path):
            os.remove(file_path)

    def check_file_exist(self, file_path, timeout = 0):
        if os.path.exists(file_path):
            return True

        start_time = time.time()
        while time.time() - start_time < timeout:
            if os.path.exists(file_path):
                return True
            else:
                time.sleep(0.1)
        return False

    def transform_plain(self, awk):

        self.delete_file(pather.gen_dev_path("awk_output.txt"))
        self._logger.print("Transform plain text to IQ pattern")
        command = "cd {} && ./{} output.txt > awk_output.txt".format(pather.dev_path(), awk)
        subprocess.run(command, shell=True)
        self.check_file_exist(pather.gen_dev_path("awk_output.txt"), 200)








