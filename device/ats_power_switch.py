import requests
import time
from tool.logger import logger

# _IP = "192.168.17.27"
# _USER = "admin"
# _PASSWORD = "admin"


class ats_power_switch(object):
    def __init__(self, ip, user, password):
        self._logger = logger
        self._ip = ip
        self._user = user
        self._password = password

    def control(self, target, on_off_control):

        url = ("http://{}/cgi-bin/control2.cgi?user={}&passwd={}&target={}&control={}".format(self._ip, self._user, self._password, target, on_off_control))
        response = requests.get(url)
        # self._logger.print(response.text)
        response.close()

    def power_cycle(self, target, interval=400):
        self._logger.print("power switch power cycle start")
        self.control(target, 0)
        time.sleep(interval)
        self.control(target, 1)
        self._logger.print("power switch power cycle end\n")