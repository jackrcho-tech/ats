

class ats_params_catr: 
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @property
    def bw_rf_map(self):
        if self._bw_rf_map is None:
            self.bw_rf_map = {}
        return self._bw_rf_map

    @bw_rf_map.setter
    def bw_rf_map(self, value):
        self._bw_rf_map = value

    @property
    def rf_compensation(self):
        if self._rf_compensation is None:
            self.rf_compensation = {}
        return self._rf_compensation

    @rf_compensation.setter
    def rf_compensation(self, value):
        self._rf_compensation = value

    @property
    def test_items(self):
        if self._test_items is None:
            self.test_items = []
        return self._test_items

    @test_items.setter
    def test_items(self, value):
        self._test_items = value

    @property
    def bandwidth(self):
        if self._bandwidth is None:
            self.bandwidth = []
        return self._bandwidth

    @bandwidth.setter
    def bandwidth(self, value):
        self._bandwidth = value

    @property
    def product(self):
        if self._product is None:
            self.product = ""
        return self._product

    @product.setter
    def product(self, value):
        self._product = value

    @property
    def evm_spec(self):
        if self._evm_spec is None:
            self.evm_spec = 0.0
        return self._evm_spec

    @evm_spec.setter
    def evm_spec(self, value):
        self._evm_spec = value

    @property
    def pol(self):
        if self._pol is None:
            self.pol = []
        return self._pol

    @pol.setter
    def pol(self, value):
        self._pol = value

    @property
    def side(self):
        if self._side is None:
            self.side = ""
        return self._side

    @side.setter
    def side(self, value):
        self._side = value

    @property
    def lo(self):
        if self._lo is None:
            self.lo = 0.0
        return self._lo

    @lo.setter
    def lo(self, value):
        self._lo = value

    @property
    def sn(self):
        if self._sn is None:
            self.sn = ""
        return self._sn

    @sn.setter
    def sn(self, value):
        self._sn = value

    @property
    def angle_interval(self):
        if self._angle_interval is None:
            self.angle_interval = 0.0
        return self._angle_interval

    @angle_interval.setter
    def angle_interval(self, value):
        self._angle_interval = value

    @property
    def freq_dut(self):
        if self._freq_dut is None:
            self.freq_dut = 0
        return self._freq_dut

    @freq_dut.setter
    def freq_dut(self, value):
        self._freq_dut = value

    @property
    def amp_sg_v(self):
        if self._amp_sg_v is None:
            self.amp_sg_v = {}
        return self._amp_sg_v

    @amp_sg_v.setter
    def amp_sg_v(self, value):
        self._amp_sg_v = value

    @property
    def amp_sg_h(self):
        if self._amp_sg_h is None:
            self.amp_sg_h = {}
        return self._amp_sg_h

    @amp_sg_h.setter
    def amp_sg_h(self, value):
        self._amp_sg_h = value

    @property
    def lo_double(self):
        if self._lo_double is None:
            self.lo_double = ""
        return self._lo_double

    @lo_double.setter
    def lo_double(self, value):
        self._lo_double = value

    @property
    def nvm_band(self):
        if self._nvm_band is None:
            self.nvm_band = ""
        return self._nvm_band
    
    @nvm_band.setter
    def nvm_band(self, value):
        self._nvm_band = value

    @property
    def common_port(self):
        if self._common_port is None:
            self.common_port = ""
        return self._common_port
    
    @common_port.setter
    def common_port(self, value):
        self._common_port = value

    @property
    def mode(self):
        if self._mode is None:
            self.mode = ""
        return self._mode

    @mode.setter
    def mode(self, value):
        self._mode = value