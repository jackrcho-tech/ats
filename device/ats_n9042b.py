from device.ats_sa import ats_sa
from logic.ats_sync import ats_sync
import time

class ats_n9042b(ats_sa):
    def __init__(self, resource_name):
        super().__init__(resource_name)

    