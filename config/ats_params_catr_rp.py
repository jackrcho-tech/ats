

class ats_params_catr_rp(dict): 
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    # @property
    # def testing_type(self):
    #     if self._testing_type is None:
    #         self.testing_type = ""
    #     return self._testing_type

    # @testing_type.setter
    # def testing_type(self, value):
    #     self._testing_type = value

    # @property
    # def common_config(self):
    #     if self._common_config is None:
    #         self.common_config = {}
    #     return self._common_config

    # @common_config.setter
    # def common_config(self, value):
    #     self._common_config = value

    # @property
    # def single_config(self):
    #     if self._single_config is None:
    #         self.single_config = {}
    #     return self._single_config

    # @single_config.setter
    # def single_config(self, value):
    #     self._single_config = value

    # @property
    # def sequential_beam_config(self):
    #     if self._sequential_beam_config is None:
    #         self.sequential_beam_config = {}
    #     return self._sequential_beam_config
    
    # @sequential_beam_config.setter
    # def sequential_beam_config(self, value):
    #     self._sequential_beam_config = value

    # @property
    # def sequential_element_config(self):
    #     if self._sequential_element_config is None:
    #         self.sequential_element_config = {}
    #     return self._sequential_element_config
    
    # @sequential_element_config.setter
    # def sequential_element_config(self, value):
    #     self._sequential_element_config = value

