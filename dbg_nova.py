import serial
import threading
import time
import queue

from interface.ats_serial import ats_serial
from tool.logger import logger
from tool.pather import pather


_logger = logger
_logger.enable_seq = True

serial_port = ats_serial("/dev/cu.usbserial-141301", 115200, 180)
serial_lock = threading.Lock()
check_term = "[BFR_INIT] g_curr_module_bitmap = 0x1,"
finish_term = "ATK_DONE_OK"
stop_reading_worker = False
found_check_term = False
found_finish_event = threading.Event()
check_line_queue = queue.Queue()

def thread_reading_worker():
    while stop_reading_worker is False:
        serial_lock.acquire()
        if serial_port.data_in_waiting() is True:
            line = serial_port.read_line()
            serial_lock.release()
            # _logger.seq("{}".format(line), "NOVA")
        else:
            serial_lock.release()
            time.sleep(0.1)
            continue
        if check_term in line:
            found_check_term = True
            check_line_queue.put(line)
            _logger.print("found check_line={}".format(line))
        if finish_term in line:
            found_finish_event.set()
            _logger.print("found_finish_term")
            break


loop_cpunt = 100
timeout = 180
fail_count = 0

for count in range(loop_cpunt):
    stop_reading_worker = False
    found_check_term = False
    found_finish_event.clear()
    check_line = ""
    thread_reading = threading.Thread(target=thread_reading_worker)
    thread_reading.start()
    serial_port.write("aimctl ticmd restart\r\n")
    time_start = time.time()
    while not found_finish_event.is_set() and time.time() - time_start < timeout:
        # _logger.print("[INFO] while loop, found_finish_term={}".format(found_finish_term))
        time.sleep(1)
    # _logger.print("[INFO] leave loop, found_finish_term={}".format(found_finish_term))
    stop_reading_worker = True
    if thread_reading.is_alive():
        _logger.print("is_alive")
        thread_reading.join(20)
    try:
        check_line = check_line_queue.get_nowait()
    except:
        check_line = ""
    if "ret = 0x0" in check_line:
        result = "PASS"
    else:
        result = "FAIL"
        fail_count = fail_count + 1
    _logger.print("result = {}, test count = {}, result line = {}".format(result, count + 1, check_line))
    _logger.print("fail_count = {}".format(fail_count))

