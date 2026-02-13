

class ats_sync: 
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @property
    def waveform_ready(self):
        if self._waveform_ready is None:
            self.waveform_ready = False
        return self._waveform_ready

    @waveform_ready.setter
    def waveform_ready(self, value):
        self._waveform_ready = value

    @property
    def waveform_stop(self):
        if self._waveform_stop is None:
            self.waveform_stop = False
        return self._waveform_stop

    @waveform_stop.setter
    def waveform_stop(self, value):
        self._waveform_stop = value

    @property
    def pluto_demo_running(self):
        if self._pluto_demo_running is None:
            self.pluto_demo_running = False
        return self._pluto_demo_running

    @pluto_demo_running.setter
    def pluto_demo_running(self, value):
        self._pluto_demo_running = value

    @property
    def pluto_pc_abort(self):
        if self._pluto_pc_abort is None:
            self.pluto_pc_abort = False
        return self._pluto_pc_abort

    @pluto_pc_abort.setter
    def pluto_pc_abort(self, value):
        self._pluto_pc_abort = value

    @property
    def pluto_freqs_rf(self):
        if self._pluto_freqs_rf is None:
            self.pluto_freqs_rf = []
        return self._pluto_freqs_rf

    @pluto_freqs_rf.setter
    def pluto_freqs_rf(self, value):
        self._pluto_freqs_rf = value

    @property
    def pluto_freqs_if(self):
        if self._pluto_freqs_if is None:
            self.pluto_freqs_if = []
        return self._pluto_freqs_if

    @pluto_freqs_if.setter
    def pluto_freqs_if(self, value):
        self._pluto_freqs_if = value

    @property
    def pluto_freqs_enabled_rf(self):
        if self._pluto_freqs_enabled_rf is None:
            self.pluto_freqs_enabled_rf = []
        return self._pluto_freqs_enabled_rf

    @pluto_freqs_enabled_rf.setter
    def pluto_freqs_enabled_rf(self, value):
        self._pluto_freqs_enabled_rf = value

    @property
    def pluto_freqs_enabled_if(self):
        if self._pluto_freqs_enabled_if is None:
            self.pluto_freqs_enabled_if = []
        return self._pluto_freqs_enabled_if

    @pluto_freqs_enabled_if.setter
    def pluto_freqs_enabled_if(self, value):
        self._pluto_freqs_enabled_if = value

    @property
    def pluto_eirp_offset(self):
        if self._pluto_eirp_offset is None:
            self.pluto_eirp_offset = {}
        return self._pluto_eirp_offset

    @pluto_eirp_offset.setter
    def pluto_eirp_offset(self, value):
        self._pluto_eirp_offset = value

    @property
    def pluto_rft_abort(self):
        if self._pluto_rft_abort is None:
            self.pluto_rft_abort = False
        return self._pluto_rft_abort

    @pluto_rft_abort.setter
    def pluto_rft_abort(self, value):
        self._pluto_rft_abort = value

    @property
    def pluto_rft_pass(self):
        if self._pluto_rft_pass is None:
            self.pluto_rft_pass = False
        return self._pluto_rft_pass

    @pluto_rft_pass.setter
    def pluto_rft_pass(self, value):
        self._pluto_rft_pass = value

    @property
    def pluto_pc_pass(self):
        if self._pluto_pc_pass is None:
            self.pluto_pc_pass = False
        return self._pluto_pc_pass

    @pluto_pc_pass.setter
    def pluto_pc_pass(self, value):
        self._pluto_pc_pass = value

    @property
    def pluto_pc_amp_scan(self):
        if self._pluto_pc_amp_scan is None:
            self.pluto_pc_amp_scan = False
        return self._pluto_pc_amp_scan

    @pluto_pc_amp_scan.setter
    def pluto_pc_amp_scan(self, value):
        self._pluto_pc_amp_scan = value

    @property
    def catr_abort(self):
        if self._catr_abort is None:
            self.catr_abort = False
        return self._catr_abort

    @catr_abort.setter
    def catr_abort(self, value):
        self._catr_abort = value

    @property
    def catr_pass(self):
        if self._catr_pass is None:
            self.catr_pass = False
        return self._catr_pass

    @catr_pass.setter
    def catr_pass(self, value):
        self._catr_pass = value

    @property
    def catr_rp_abort(self):
        if self._catr_rp_abort is None:
            self.catr_rp_abort = False
        return self._catr_rp_abort

    @catr_rp_abort.setter
    def catr_rp_abort(self, value):
        self._catr_rp_abort = value

    @property
    def udc_abort(self):
        if self._udc_abort is None:
            self.udc_abort = False
        return self._udc_abort
    
    @udc_abort.setter
    def udc_abort(self, value):
        self._udc_abort = value

    @property
    def udc_pass(self):
        if self._udc_pass is None:
            self.udc_pass = False
        return self._udc_pass
    
    @udc_pass.setter
    def udc_pass(self, value):
        self._udc_pass = value

    @property
    def jr_abort(self):
        if self._jr_abort is None:
            self.jr_abort = False
        return self._jr_abort

    @jr_abort.setter
    def jr_abort(self, value):
        self._jr_abort = value

    @property
    def rr_abort(self):
        if self._rr_abort is None:
            self.rr_abort = False
        return self._rr_abort

    @rr_abort.setter
    def rr_abort(self, value):
        self._rr_abort = value

    @property
    def rr_ts_stop(self):
        if self._rr_ts_stop is None:
            self.rr_ts_stop = False
        return self._rr_ts_stop

    @rr_ts_stop.setter
    def rr_ts_stop(self, value):
        self._rr_ts_stop = value

    @property
    def except_notify(self):
        if self._except_notify is None:
            self.except_notify = [False, ""]
        return self._except_notify
    
    @except_notify.setter
    def except_notify(self, value):
        self._except_notify = value





