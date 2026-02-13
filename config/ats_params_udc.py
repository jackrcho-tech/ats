

class ats_params_udc: 
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @property
    def rf_min(self):
        if self._rf_min is None:
            self.rf_min = 0.0
        return self._rf_min

    @rf_min.setter
    def rf_min(self, value):
        self._rf_min = value

    @property
    def rf_max(self):
        if self._rf_max is None:
            self.rf_max = 0.0
        return self._rf_max

    @rf_max.setter
    def rf_max(self, value):
        self._rf_max = value

    @property
    def rf_step(self):
        if self._rf_step is None:
            self.rf_step = 0.0
        return self._rf_step

    @rf_step.setter
    def rf_step(self, value):
        self._rf_step = value

    @property
    def if_min(self):
        if self._if_min is None:
            self.if_min = 0.0
        return self._if_min

    @if_min.setter
    def if_min(self, value):
        self._if_min = value

    @property
    def if_max(self):
        if self._if_max is None:
            self.if_max = 0.0
        return self._if_max

    @if_max.setter
    def if_max(self, value):
        self._if_max = value

    @property
    def if_step(self):
        if self._if_step is None:
            self.if_step = 0.0
        return self._if_step

    @if_step.setter
    def if_step(self, value):
        self._if_step = value
    
    @property
    def lo_min(self):
        if self._lo_min is None:
            self.lo_min = 0.0
        return self._lo_min

    @lo_min.setter
    def lo_min(self, value):
        self._lo_min = value

    @property
    def lo_max(self):
        if self._lo_max is None:
            self.lo_max = 0.0
        return self._lo_max

    @lo_max.setter
    def lo_max(self, value):
        self._lo_max = value

    @property
    def lo_step(self):
        if self._lo_step is None:
            self.lo_step = 0.0
        return self._lo_step

    @lo_step.setter
    def lo_step(self, value):
        self._lo_step = value
    
    @property
    def amp_min(self):
        if self._amp_min is None:
            self.amp_min = 0.0
        return self._amp_min

    @amp_min.setter
    def amp_min(self, value):
        self._amp_min = value

    @property
    def amp_max(self):
        if self._amp_max is None:
            self.amp_max = 0.0
        return self._amp_max

    @amp_max.setter
    def amp_max(self, value):
        self._amp_max = value

    @property
    def amp_step(self):
        if self._amp_step is None:
            self.amp_step = 0.0
        return self._amp_step

    @amp_step.setter
    def amp_step(self, value):
        self._amp_step = value
    
    @property
    def mode(self):
        if self._mode is None:
            self.mode = ""
        return self._mode

    @mode.setter
    def mode(self, value):
        self._mode = value

    @property
    def product(self):
        if self._product is None:
            self.product = ""
        return self._product
    
    @product.setter
    def product(self, value):
        self._product = value

    @property
    def channel(self):
        if self._channel is None:
            self.channel = ""
        return self._channel
    
    @channel.setter
    def channel(self, value):
        self._channel = value
    
    @property
    def sn(self):
        if self._sn is None:
            self.sn = ""
        return self._sn

    @sn.setter
    def sn(self, value):
        self._sn = value