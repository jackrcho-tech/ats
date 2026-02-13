import os
import sys
from platform import system as _system 

def instance_check(method):
    def wrapper(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = cls()
        return method(cls, *args, **kwargs)
    return wrapper

class pather(object):
    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._gen_base_path()
            self._initialized = True

    def _gen_base_path(self):
        try:
            self.base_path = sys._MEIPASS
        except:
            self.base_path = os.path.dirname(os.path.abspath(__file__))
            self.log_path = os.path.join(os.path.dirname(self.base_path), "log")
            self.config_path = os.path.join(os.path.dirname(self.base_path), "config")
            self.dev_path = os.path.join(os.path.dirname(self.base_path), "dev")
        else:
            self.log_path = os.path.join(os.path.dirname(sys.executable), "log")
            self.config_path = os.path.join(os.path.dirname(sys.executable), "config")
            self.dev_path = os.path.join(os.path.dirname(sys.executable), "dev")

        # print("self.base_path={}".format(self.base_path))
        # print("self.log_path={}".format(self.log_path))

        if os.path.exists(self.log_path) is False:
            os.makedirs(self.log_path)

        if os.path.exists(self.config_path) is False:
            os.makedirs(self.config_path)

    @classmethod
    @instance_check
    def base_path(cls):
        return cls._instance.base_path

    @classmethod
    @instance_check
    def log_path(cls):
        return cls._instance.log_path

    @classmethod
    @instance_check
    def config_path(cls):
        return cls._instance.config_path

    @classmethod
    @instance_check
    def dev_path(cls):
        return cls._instance.dev_path

    @classmethod
    @instance_check
    def gen_base_path(cls, file_name):
        return os.path.join(cls._instance.base_path, file_name)

    @classmethod
    @instance_check
    def gen_log_path(cls, file_name):
        return os.path.join(cls._instance.log_path, file_name)

    @classmethod
    @instance_check
    def gen_config_path(cls, file_name):
        return os.path.join(cls._instance.config_path, file_name)

    @classmethod
    @instance_check
    def gen_dev_path(cls, file_name):
        return os.path.join(cls._instance.dev_path, file_name)

    





