
import random


class ats_sa_dummy(object):
    
    def prepare(self, config):
        pass

    def prepare_catr(self, config):
        pass

    def prepare_evm(self, config):
        pass

    def ccar_ref(self, config):
        pass

    def measure_evm(self, config):
        lower = 1.2
        upper = 2.5
        evm = round(random.uniform(lower, upper), 2)
        lower = -20.0
        upper = -10.0
        power = round(random.uniform(lower, upper), 2)
        return {
                "evm": evm,
                "power": power
               }

    def restart(self, config):
        pass

    def fetch_evm_cc(self, cc):
        lower = 1.2
        upper = 2.5
        evm = round(random.uniform(lower, upper), 2)
        lower = -20.0
        upper = -10.0
        power = round(random.uniform(lower, upper), 2)
        return {
                "evm": evm,
                "power": power
               }


    def measure(self, config):
        lower = 1.2
        upper = 2.5
        evm = round(random.uniform(lower, upper), 2)
        lower = -20.0
        upper = -10.0
        power = round(random.uniform(lower, upper), 2)
        return {
                "evm": evm,
                "power": power
               }

    def measure_channel_power(self, config):
        lower = -20.0
        upper = -10.0
        power = round(random.uniform(lower, upper), 2)
        return power


    def load_screen(self, path):
        pass

    def fetch_evm(self):
        pass

    def close(self):
        pass


    
