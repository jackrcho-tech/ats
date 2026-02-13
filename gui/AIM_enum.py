from enum import IntEnum

class input_pol_type(IntEnum):
    POL_V = 0
    POL_H = 1

class input_beam_index(IntEnum):
    BEAM_0 = 0
    BEAM_1 = 1
    BEAM_42 = 42
    BEAM_48 = 48

class input_beam_state(IntEnum):
    OFF = 0
    ON = 1
    