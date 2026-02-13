from logic.ats_sequencer import ats_sequencer
from logic.ats_sequencer_pc import ats_sequencer_pc
from config.ats_config_oru import ats_config_oru
from config.ats_config_oru_fr2 import ats_config_oru_fr2
from config.ats_config_oru_pc import ats_config_oru_pc
from config.ats_config_udc import ats_config_udc
from logic.ats_sequencer_udc import ats_sequencer_udc

# the_config = ats_config_oru()
# the_config = ats_config_oru_fr2()
# the_config = ats_config_oru_pc()
# the_sequencer = ats_sequencer_pc(the_config)
# the_sequencer.run_test_oru()
# the_sequencer.run_test_oru()

# the_config = ats_config_udc()
# the_sequencer = ats_sequencer(the_config)
# the_sequencer.run_test_udc()


# the_config = ats_config_udc()
the_sequencer = ats_sequencer_udc([])
the_sequencer.run_test()