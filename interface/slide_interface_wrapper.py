import os
from platform import system as _system
# from ctypes import (
#     CDLL as _cdll,
#     windll,
#     c_char_p,
#     c_uint,
#     c_int,
#     c_long,
#     c_char,
#     c_ubyte,
#     c_double,
#     c_ushort,
#     c_void_p, 
#     POINTER as _POINTER,
#     WINFUNCTYPE,
#     byref as _byref
# )
from ctypes import *


class slide_interface_wrapper(object):
    def __init__(self):
        self._dll_path = os.path.dirname(os.path.realpath(__file__)) + "\\ETH0416S.dll"
        self._dll = None
        self._dll = CDLL(self._dll_path)
        self.bind_functions()

    # def en_dll(self):
    #     if self._dll is None:
    #         return False

    # def load(self):
    #     if self._dll is None:
    #         self._dll = _cdll(self._dll_path)
    #         print("load self._dll={}".format(self._dll))
            # self.bind_functions()

    def __del__(self):
        try:
            self.close_all()
        except Exception as e:
            print("__del__ exception {}".format(e))
        windll.kernel32.FreeLibrary(self._dll._handle)
        # del self._dll
        self._dll = None

    def handler_path(self):
        return 

    def _check(self, result, func, arguments):
        if result == 0:
            return result
        raise OSError(result, os.strerror(result))

    def bind_functions(self):
        self._ethcard_init_ip = self._dll.ETH0416S_EthCardInitIP
        self._ethcard_init_ip.argtypes = (c_char_p, )
        self._ethcard_init_ip.restype = c_int
        self._ethcard_init_ip.errcheck = self._check
        
        self._set_current_card = self._dll.ETH0416S_SetCurrentCard
        self._set_current_card.argtypes = (c_int, )
        self._set_current_card.restype = c_int
        self._set_current_card.errcheck = self._check
        
        self._set_soft_limit = self._dll.ETH0416S_SetSoftLimit
        self._set_soft_limit.argtypes = (c_ushort, c_char, c_long, c_long)
        self._set_soft_limit.restype = c_int
        self._set_soft_limit.errcheck = self._check
        
        self._read_count = self._dll.ETH0416S_read_count
        self._read_count.argtypes = (c_ushort, c_ubyte, POINTER(c_int))
        self._read_count.restype = c_int
        self._read_count.errcheck = self._check
        
        self._home_move = self._dll.ETH0416S_home_move
        self._home_move.argtypes = (c_ushort, c_ubyte, c_ubyte)
        self._home_move.restype = c_int
        self._home_move.errcheck = self._check

        self._check_done = self._dll.ETH0416S_check_done
        self._check_done.argtypes = (c_ushort, )
        self._check_done.restype = c_int
        
        self._set_profile = self._dll.ETH0416S_set_profile
        self._set_profile.argtypes = (c_ushort, c_uint, c_uint, c_double)
        self._set_profile.restype = c_int
        self._set_profile.errcheck = self._check
        
        self._pmove = self._dll.ETH0416S_pmove
        self._pmove.argtypes = (c_ushort, c_int, c_char)
        self._pmove.restype = c_int
        self._pmove.errcheck = self._check
        
        self._limit_logic = self._dll.ETH0416S_LimitLogic
        self._limit_logic.argtypes = (c_uint, c_uint)
        self._limit_logic.restype = c_int
        self._limit_logic.errcheck = self._check

        self._close_all = self._dll.ETH0416S_CloseAll
        self._close_all.restype = c_int
        self._close_all.errcheck = self._check
        
        self._decel_stop = self._dll.ETH0416S_decel_stop
        self._decel_stop.argtypes = (c_ushort, )
        self._decel_stop.restype = c_int
        self._decel_stop.errcheck = self._check

    def decel_stop(self, axis):
        axis = c_ushort(axis)
        rtn = self._decel_stop(axis)
        # print("decel_stop {}, rtn={}".format(axis, rtn))

    def close_all(self):
        rtn = self._close_all()
        # print("close_all, rtn = {}".format(rtn))

    def release_dll(self):
        rtn = windll.kernel32.FreeLibrary(self._dll._handle)
        # print("release_dll")
        # print("rtn = {}".format(rtn))
    
    def load_dll(self):
        self._dll = _cdll(self._path)
        # print("load_dll")
        # print("_dll = {}".format(_dll))
    
    def ethcard_init_ip(self, ip_address):
        _ip_address = ip_address.encode('utf-8')
        rtn = self._ethcard_init_ip(_ip_address)
        # print("ethcard_init_ip({})".format(ip_address))
        # print("rtn = {}".format(rtn))
        return rtn

    def set_current_card(self, serial_num):
        rtn = self._set_current_card(serial_num)
        # print("set_current_card({})".format(serial_num))
        # print("rtn = {}".format(rtn))
        return rtn
    
    def limit_logic(self, NO):
        rtn = self._limit_logic(NO, 0)
        # print("self._limit_logic({}, {})".format(NO, 0))
        # print("rtn = {}".format(rtn))
        return rtn
    
    def set_soft_limit(self, axis, stop_mode, pos_val, neg_val):
        rtn = self._set_soft_limit(axis, stop_mode, pos_val, neg_val)
        # print("set_soft_limit({}, {}, {}, {})".format(axis, stop_mode, pos_val, neg_val))
        # print("rtn = {}".format(rtn))
        return rtn

    def read_count(self, axis, encoder_mode):
        axis = c_ushort(axis)
        encoder_mode = c_ubyte(encoder_mode)
        count = c_int()
        self._read_count(axis, encoder_mode, byref(count))
        rtn = count.value
        # print("read_count({}, {})".format(axis, encoder_mode))
        # print("rtn = {}".format(rtn))
        return rtn
    
    def home_move(self, axis, home_dir, mode):
        rtn = self._home_move(axis, home_dir, mode)
        # print("home_move({}, {}, {})".format(axis, home_dir, mode))
        # print("rtn = {}".format(rtn))
        return rtn

    def check_done(self, axis):
        rtn = self._check_done(axis)
        return rtn
    
    def set_profile(self, axis, start_speed, speed, acc_time):
        rtn = self._set_profile(axis, start_speed, speed, acc_time)
        # print("set_profile({}, {}, {}, {})".format(axis, start_speed, speed, acc_time))
        # print("rtn = {}".format(rtn))
        return rtn
    
    def pmove(self, axis, dist, pos_mode):
        dist_int = c_int(int(dist))
        rtn = self._pmove(axis, dist_int, pos_mode)
        # print("pmove({}, {}, {})".format(axis, dist, pos_mode))
        # print("rtn = {}".format(rtn))
        return rtn

