import threading
from device.ats_oru import ats_oru
from device.ats_n9021b import ats_n9021b
from device.ats_m9384b import ats_m9384b

from logic.ats_sequencer import ats_sequencer



class ats_sequencer_oru(ats_sequencer):
    def __init__(self, config, dummy=False):
        super().__init__(config)
        if dummy is False:
            self._oru = ats_oru(self.config.general_config)
            self._sa = ats_n9021b()

    def _write_result(self):
        self.config.write_result(self.result_to_write)

    def _determine_result(self, result, test_config):

        print("\n====RESULT {}====".format(test_config))

        spec = self.config.specification_config
        print("spec={}".format(spec))
        # To Do: find a better way for csv writing
        for item in result.keys():
            title = test_config + ": " + item
            print("\ntitle={}".format(title))
            self.result_to_write[title] = {}
            self.result_to_write[title]["TS 38.141-1"] = spec[title]["TS 38.141-1"]
            self.result_to_write[title]["high_limit"] = high_limit = spec[title]["high_limit"]
            self.result_to_write[title]["low_limit"] = low_limit = spec[title]["low_limit"]
            self.result_to_write[title]["value"] = result[item]
            self.result_to_write[title]["unit"] = spec[title]["unit"]
            if float(low_limit) < result[item] < float(high_limit):
                self.result_to_write[title]["result"] = "PASS"
            else:
                self.result_to_write[title]["result"] = "FAIL"

            print("{}: value={}, result = {}".format(title, self.result_to_write[title]["value"], self.result_to_write[title]["result"]))

        print("========\n")

    def perform_waveform(self):
        self._waveform_thread = threading.Thread(target = self._oru.send_waveform)
        self._waveform_thread.start()

    def disperform_waveform(self):
        self._waveform_thread.join(timeout=10)

    def perform_sa_test(self, nr5g_test, test_config):
        nr5g_test = nr5g_test.lower()
        result = {}
        # To Do: Determine naming between 5G NR FR2 and SA items
        if nr5g_test == "evm":
            result = self._sa.modulation_analysis()
        elif nr5g_test == "chp":
            result = self._sa.channel_power()
        elif nr5g_test == "obw":
            result = self._sa.occupied_bw()
        elif nr5g_test == "acp":
            result = self._sa.acp()
        elif nr5g_test == "sem":
            result = self._sa.sem()
        else:
            raise Exception("test_type errors occurred")
        if len(result):
            self._determine_result(result, test_config)

    def perform_sa_test_dummy(self, nr5g_test, test_config):
        nr5g_test = nr5g_test.lower()
        result = {}
        # To Do: Determine naming between 5G NR FR2 and SA items
        if nr5g_test == "evm":
            result = {"Channel Power (Active)":0.1,
                      "Channel Power (Total)":0.2,
                      "EVM (RMS)":0.3,
                      "EVM (Peak)":0.4,
                      "Frequency Error (RMS)":0.5,
                      "Frequency Error (Worst)":0.6,
                      "Symbol Clock Error":0.6,
                      "IQ Offset":0.7}
        elif nr5g_test == "chp":
            result = {"Channel Power":0.1,
                      "Power Spectral Density":0.2}
        elif nr5g_test == "obw":
            result = {"Occupied Bandwidth":0.1,
                      "Total Power":0.2,
                      "Span":0.3,
                      "Spectrum Trace Points":0.4,
                      "Res BW":0.5,
                      "Transmit Frequency Error":0.6,
                      "x DB Bandwidth":0.7}
        elif nr5g_test == "acp":
            result = {"Lower ACP A":0.1,
                      "Upper ACP A":0.2,
                      "Lower ACP B":0.3,
                      "Upper ACP B":0.4}
        elif nr5g_test == "sem":
            result = {"absolute peak power negative offset A":-75,
                      "minimum margin from limit line negative offset A":-75,
                      "absolute peak power positive offset A":-75,
                      "minimum margin from limit line positive offset A":-75,
                      "absolute peak power negative offset B":-75,
                      "minimum margin from limit line negative offset B":-75,
                      "absolute peak power positive offset B":-75,
                      "minimum margin from limit line positive offset B":-75,
                      "absolute peak power negative offset C":-75,
                      "minimum margin from limit line negative offset C":-75,
                      "absolute peak power positive offset C":-75,
                      "minimum margin from limit line positive offset C":-75,
                      "absolute peak power negative offset D":-75,
                      "minimum margin from limit line negative offset D":-75,
                      "absolute peak power positive offset D":-75,
                      "minimum margin from limit line positive offset D":-75}
        else:
            raise Exception("test_type errors occurred")
        if len(result):
            self._determine_result(result, test_config)

    def run_test(self):
        self.result_to_write = {}
        for test_config in self.config.test_config:
            oru_config_title = test_config["oru_config"]
            for oru_config in self.config.oru_config:
                if oru_config["oru_config"] == oru_config_title:
                    self._oru.config = oru_config
            sa_config_title = test_config["sa_config"]
            for sa_config in self.config.sa_config:
                if sa_config["sa_config"] == sa_config_title:
                    self._sa.config = sa_config
            # to do: skip redundant configuration
            self.perform_waveform()
            self.perform_sa_test(test_config["5gnr_config"], test_config["test_config"])
            self.disperform_waveform()
        self._write_result()

    def run_test_dummy(self):
        self.result_to_write = {}
        for test_config in self.config.test_config:
            self.perform_sa_test_dummy(test_config["5gnr_config"], test_config["test_config"])
        self._write_result()

    def dbg_waveform(self):
        for index in range(len(self.configs)):
            the_config = self.configs[index]
            self._oru.config = the_config
            self.perform_waveform()
