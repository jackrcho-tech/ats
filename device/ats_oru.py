import os
import math
import time
import scipy.io
import numpy as np
import threading
from device.ats_device import ats_device
from logic.ats_sync import ats_sync
from interface import iio_interface as iioi
from tool.pather import pather

import platform


class ats_oru(ats_device):
    def __init__(self, config):
        super().__init__()
        self._ctx = None
        self._tx_device = "axi-ad9081-tx-hpc"
        self._rx_device = "axi-ad9081-rx-hpc"
        self._sync = ats_sync()
        # print("ats_oru config={}".format(config))
        self._ctx = iioi.Context(config[0]["oru_url"])
        # self._ctx = iioi.Context("ip:192.168.10.9")

    def _convert(self, scale, val, offset=0):
        return ((val * scale + offset).astype(np.ushort)).astype(np.uint32);

    def config_scale(self, scale):
        ch = self._adc.find_channel("voltage1_i", True)
        ch.attrs["channel_nco_gain_scale"].value = str(scale)

        ch = self._adc.find_channel("voltage1_q", True)
        ch.attrs["channel_nco_gain_scale"].value = str(scale)

    def get_if_hz(self):
        return self.if_hz

    def config_device(self, config):
        self._config_record = config
        # print("config_device config={}".format(config))
        # read config:
        tx_channel_nco_frequencies = config["tx_channel_nco_frequencies"]
        tx_channel_nco_gain_scales = config["tx_channel_nco_gain_scales"]
        tx_channel_nco_phases = config["tx_channel_nco_phases"]
        tx_main_nco_frequencies = config["tx_main_nco_frequencies"]
        tx_main_nco_phases = config["tx_main_nco_phases"]

        self.if_hz = (float)(tx_main_nco_frequencies) + (float)(tx_channel_nco_frequencies)
        
        # set device
        # To Do: open all channel parameters
        self._adc = self._ctx.find_device(self._rx_device)
        
        ch = self._adc.find_channel("voltage0_i", True)
        ch.attrs["en"].value = "0"
        ch = self._adc.find_channel("voltage0_q", True)
        ch.attrs["en"].value = "0"



        ch = self._adc.find_channel("voltage1_i", True)
        ch.attrs["main_nco_frequency"].value = tx_main_nco_frequencies
        ch.attrs["channel_nco_frequency"].value = tx_channel_nco_frequencies
        ch.attrs["channel_nco_gain_scale"].value = tx_channel_nco_gain_scales
        ch.attrs["en"].value = "1"
        ch = self._adc.find_channel("voltage1_q", True)
        ch.attrs["main_nco_frequency"].value = tx_main_nco_frequencies
        ch.attrs["channel_nco_frequency"].value = tx_channel_nco_frequencies
        ch.attrs["channel_nco_gain_scale"].value = tx_channel_nco_gain_scales
        ch.attrs["en"].value = "1"
    
        
        ch = self._adc.find_channel("voltage2_i", True)
        ch.attrs["en"].value = "0"
        ch = self._adc.find_channel("voltage2_q", True)
        ch.attrs["en"].value = "0"

        ch = self._adc.find_channel("voltage3_i", True)
        ch.attrs["en"].value = "0"
        ch = self._adc.find_channel("voltage3_q", True)
        ch.attrs["en"].value = "0"

    def perform_mat(self, config):
        # if ats_sync.dbg() is True:
        #     print("perform_mat, config={}".format(config))
        # MATLAB waveform file

        mat_path = pather.gen_config_path(config["waveform"] + ".mat")
        
        data_title = config["waveform"] # "waveform1msBoost15dB"
        mat = scipy.io.loadmat(mat_path)
        mat_data = mat[data_title]
        mat_data_size = len(mat_data)

        mat_data_max = 0.0
    
        for i in range(mat_data_size):
            if math.fabs(mat_data[i][0].real) > mat_data_max:
                mat_data_max = math.fabs(mat_data[i][0].real)
            if math.fabs(mat_data[i][0].imag) > mat_data_max:
                mat_data_max = math.fabs(mat_data[i][0].imag)
        
        # if ats_sync.dbg() is True:
        #     print("mat_data_max={}\n".format(mat_data_max))
    
        if mat_data_max <= 1.0:
            mat_data_max = 1.0
        
        scale_dbfs = (float)(config["scale_dbfs"])
        full_scale = math.pow(10, scale_dbfs / 20.0)
    
        # if ats_sync.dbg() is True:
        #     print("full_scale={}\n".format(full_scale))
    
        scale = 32767.0 * full_scale / mat_data_max;
    
        # if ats_sync.dbg() is True:
        #     print("scale={}\n".format(scale))
    
        tx_data = np.zeros(mat_data_size, dtype="uint32")
        for i in range(mat_data_size):
            real = self._convert(scale, mat_data[i][0].real)
            imag = self._convert(scale, mat_data[i][0].imag) << 16
            tx_data[i] = real | imag
    
        dac = self._ctx.find_device(self._tx_device)
        ch = dac.find_channel("altvoltage0", True)
        ch.attrs["raw"].value = "0"
        for ch in dac.channels:
            if ch.index == 2 or ch.index == 3:
                ch.enabled = True
            else:
                ch.enabled = False

        # if ats_sync.dbg() is True:
        #     print("mat_data_size={}".format(mat_data_size))
        #     print("dac.sample_size={}".format(dac.sample_size))

        tx_channels = 2
        count = mat_data_size * tx_channels * 2;

        self.perform_buffer(dac, count, tx_data)
        

    def perform_buffer(self, dac, count, tx_data):
        buffer = iioi.Buffer(dac, count//dac.sample_size, True)
        tx_data_byte = bytearray(tx_data)
        buffer.write(tx_data_byte)
        buffer.push()
        self._sync.waveform_ready = True
        while self._sync.waveform_stop is False:
            time.sleep(1)
        self._sync.waveform_ready = False

        ch = self._adc.find_channel("voltage1_i", True)
        ch.attrs["en"].value = "0"
        ch = self._adc.find_channel("voltage1_q", True)
        ch.attrs["en"].value = "0"
        
    def send_waveform_thread(self):
        # To Do: classify API sequence
        self.perform_mat(self.config)

    def send_waveform(self):
        self._sync.waveform_ready = False
        self._sync.waveform_stop = False
        self.send_waveform_thread()

