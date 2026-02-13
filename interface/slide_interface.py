import os
from platform import system as _system
from ctypes import (
    CDLL as _cdll,
    windll,
    c_char_p,
    c_uint,
    c_int,
    c_long,
    c_char,
    c_ubyte,
    c_double,
    c_ushort,
    c_void_p, 
    POINTER as _POINTER,
    WINFUNCTYPE,
    byref as _byref
)

def handler_path():
    py_path = os.path.dirname(os.path.realpath(__file__))
    if _system() == "Darwin":
        py_path = py_path + "/"
    elif _system() == "Windows":
        py_path = py_path + "\\"
    else:
        py_path = py_path + "/"
    return py_path

def _check(result, func, arguments):
    if result == 0:
        return result
    raise OSError(result, os.strerror(result))

_path = handler_path() + 'ETH0416S.dll'
_dll = _cdll(_path)

_ethcard_init_ip = _dll.ETH0416S_EthCardInitIP
_ethcard_init_ip.argtypes = (c_char_p, )
_ethcard_init_ip.restype = c_int
_ethcard_init_ip.errcheck = _check

_set_current_card = _dll.ETH0416S_SetCurrentCard
_set_current_card.argtypes = (c_int, )
_set_current_card.restype = c_int
_set_current_card.errcheck = _check

_set_soft_limit = _dll.ETH0416S_SetSoftLimit
_set_soft_limit.argtypes = (c_ushort, c_char, c_long, c_long)
_set_soft_limit.restype = c_int
_set_soft_limit.errcheck = _check

_read_count = _dll.ETH0416S_read_count
_read_count.argtypes = (c_ushort, c_ubyte, _POINTER(c_int))
_read_count.restype = c_int
_read_count.errcheck = _check

_home_move = _dll.ETH0416S_home_move
_home_move.argtypes = (c_ushort, c_ubyte, c_ubyte)
_home_move.restype = c_int
_home_move.errcheck = _check

_check_done = _dll.ETH0416S_check_done
_check_done.argtypes = (c_ushort, )
_check_done.restype = c_int

_set_profile = _dll.ETH0416S_set_profile
_set_profile.argtypes = (c_ushort, c_uint, c_uint, c_double)
_set_profile.restype = c_int
_set_profile.errcheck = _check

_pmove = _dll.ETH0416S_pmove
_pmove.argtypes = (c_ushort, c_int, c_char)
_pmove.restype = c_int
_pmove.errcheck = _check

_limit_logic = _dll.ETH0416S_LimitLogic
_limit_logic.argtypes = (c_uint, c_uint)
_limit_logic.restype = c_int
_limit_logic.errcheck = _check

_close_all = _dll.ETH0416S_CloseAll
_close_all.restype = c_int
_close_all.errcheck = _check

_decel_stop = _dll.ETH0416S_decel_stop
_decel_stop.argtypes = (c_ushort, )
_decel_stop.restype = c_int


def decel_stop(axis):
    axis = c_ushort(axis)
    rtn = _decel_stop(axis)
    print("decel_stop {}, rtn={}".format(axis, rtn))

def close_all():
    rtn = _close_all()
    print("close_all rtn={}".format(rtn))

def ethcard_init_ip(ip_address):
    _ip_address = ip_address.encode('utf-8')
    rtn = _ethcard_init_ip(_ip_address)
    print("ethcard_init_ip({})".format(ip_address))
    print("rtn = {}".format(rtn))
    return rtn

def set_current_card(serial_num):
    rtn = _set_current_card(serial_num)
    print("set_current_card({})".format(serial_num))
    print("rtn = {}".format(rtn))
    return rtn

def limit_logic(NO):
    rtn = _limit_logic(NO, 0)
    print("_limit_logic({}, {})".format(NO, 0))
    print("rtn = {}".format(rtn))
    return rtn

def set_soft_limit(axis, stop_mode, pos_val, neg_val):
    rtn = _set_soft_limit(axis, stop_mode, pos_val, neg_val)
    print("set_soft_limit({}, {}, {}, {})".format(axis, stop_mode, pos_val, neg_val))
    print("rtn = {}".format(rtn))
    return rtn

def read_count(axis, encoder_mode):
    axis = c_ushort(axis)
    encoder_mode = c_ubyte(encoder_mode)
    count = c_int()
    _read_count(axis, encoder_mode, _byref(count))
    rtn = count.value
    print("read_count({}, {})".format(axis, encoder_mode))
    print("rtn = {}".format(rtn))
    return rtn

def home_move(axis, home_dir, mode):
    rtn = _home_move(axis, home_dir, mode)
    print("home_move({}, {}, {})".format(axis, home_dir, mode))
    print("rtn = {}".format(rtn))
    return rtn

def check_done(axis):
    rtn = _check_done(axis)
    # print("check_done({})".format(axis))
    # print("rtn = {}".format(rtn))
    return rtn

def set_profile(axis, start_speed, speed, acc_time):
    rtn = _set_profile(axis, start_speed, speed, acc_time)
    print("set_profile({}, {}, {}, {})".format(axis, start_speed, speed, acc_time))
    print("rtn = {}".format(rtn))
    return rtn

def pmove(axis, dist, pos_mode):
    dist_int = c_int(int(dist))
    rtn = _pmove(axis, dist_int, pos_mode)
    print("pmove({}, {}, {})".format(axis, dist, pos_mode))
    print("rtn = {}".format(rtn))
    return rtn

