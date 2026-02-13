from device.ats_instrument import ats_instrument
from logic.ats_sync import ats_sync
import time


# s5040a_resource_name = "TCPIP::192.168.99.10::5060::SOCKET"

s5040a_resource_name = "TCPIP::192.168.17.11::5060::SOCKET"


class ats_s5040a(ats_instrument):
    def __init__(self):
        super().__init__(s5040a_resource_name)
        self.set_write_termination("\n")
        self.set_read_termination("\n")
    
    # # Setup => Instrument Configuration
    # def setup_instrument(self):
    #     self.setup_instrument_ports()
    #     self.setup_instrument_time_sync()
    #     self.setup_instrument_trigger_out()
    #     self.setup_instrument_connectivity()

    # # Setup => Instrument Configuration => Ports
    # def setup_instrument_ports(self):
    #     pass

    # # Setup => Instrument Configuration => Time Sync
    # def setup_instrument_time_sync(self):
    #     pass
        
    # # Setup => Instrument Configuration => Trigger Out
    # def setup_instrument_trigger_out(self):
    #     pass

    # # Setup => Instrument Configuration => Connectivity
    # def setup_instrument_connectivity(self):
    #     pass

    # # Setup => C/U Plane Builder Configuration
    # def setup_cu(self):
    #     self.setup_cu_flow()
    #     self.setup_cu_compression()
    #     self.setup_cu_coupling()
    #     self.setup_cu_numerology()
    #     self.setup_cu_beamforming()
    #     self.setup_cu_timing()
    #     self.setup_cu_options()
    #     self.setup_cu_dss()
    #     self.setup_cu_load_balancing()
    #     self.setup_cu_optimization()

    
    # Setup => Instrument Configuration
    def setup_instrument(self):
        self.setup_instrument_ports()
        self.setup_instrument_time_sync()
        self.setup_instrument_trigger_out()
        self.setup_instrument_connectivity()

    # Setup => Instrument Configuration => Ports
    def setup_instrument_ports(self):
        pass

    # Setup => Instrument Configuration => Time Sync
    def setup_instrument_time_sync(self):
        pass
        
    # Setup => Instrument Configuration => Trigger Out
    def setup_instrument_trigger_out(self):
        pass

    # Setup => Instrument Configuration => Connectivity
    def setup_instrument_connectivity(self):
        pass

    # Setup => C/U Plane Builder Configuration
    def setup_cu(self):
        self.setup_cu_flow()
        self.setup_cu_compression()
        self.setup_cu_coupling()
        self.setup_cu_numerology()
        self.setup_cu_beamforming()
        self.setup_cu_timing()
        self.setup_cu_options()
        self.setup_cu_dss()
        self.setup_cu_load_balancing()
        self.setup_cu_optimization()


    # Setup => C/U Plane Builder Configuration => Flow/eAxC
    def setup_cu_flow(self):
        pass


    def setup_cu_flow_dl_table_size(self, size):
        self.write("ORAN:CONFigure:FLOW:DOWNlink:TABLe:SIZE {}".format(size))
        
    def setup_cu_flow_entry(self, flow_id, eaxc_id, compression_sd, compression_method, iq_bitwidth):
        assert compression_sd in ["STATIC", "DYNAMIC"]
        assert compression_method in ["NONE", "BFP", "BS", "ML", "MOD"]
        assert iq_bitwidth in range(1, 17)
        self.write("ORAN:CONFigure:FLOW:DOWNlink:ENTRy {},{},4, 4, 4, 4,{},{},{}".format(flow_id, eaxc_id, compression_sd, compression_method, iq_bitwidth))

    # Setup => C/U Plane Builder Configuration => Compression
    def setup_cu_compression(self):
        pass

    # Setup => C/U Plane Builder Configuration => C/U-Plane Coupling
    def setup_cu_coupling(self):
        pass

    # Setup => C/U Plane Builder Configuration => Numerology
    def setup_cu_numerology(self):
        pass


    def setup_cu_numerology_scheme(self, scheme):
        self.write("ORAN:CONFigure:NUMErology:SLOT:ID:SCHEme {}".format(scheme))
        
    def setup_cu_numerology_bandwidth(self, bandwidth):
        # e.g. FR1_5, FR1_10
        self.write("ORAN:CONFigure:NUMErorlogy:RECOver:IQFLow:BANDwidth {}".format(bandwidth))
        
    def setup_cu_numerology_mu(self, mu):
        assert mu in [0, 1, 2]
        self.write("ORAN:CONFigure:NUMErology:RECOver:IQFLow:MU {}".format(mu))
        
    def setup_cu_numerology_prach_option(self, p_option):
        assert p_option in [0, 1]
        self.write("ORAN:CONFigure:NUMErology:PRACh:IQOPtion {}".format(p_option))

    def setup_cu_numerology_preamble_format(self, p_format):
        assert p_format in ["0", "1", "2", "3", "A1", "A2", "A3", "B1", "B4", "C0", "C2", "A1B1", "A2B2", "A3B3"]
        self.write("ORAN:CONFigure:NUMErology:PRACh:PREAmble:FORMat {}".format(p_format))

    def setup_cu_numerology_scs(self, scs):
        self.write("ORAN:CONFigure:NUMErology:PRACh:SCS {}".format(scs))

    def setup_cu_numerology_offset(self, offset):
        self.write("ORAN:CONFigure:NUMErology:PRACh:FREQuecy:OFFSet {}".format(offset))

    def setup_cu_numerology_lte_option(self, l_option):
        assert l_option in [0, 1]
        self.write("ORAN:CONFigure:NUMErology:LTE:IQOPtion {}".format(l_option))

    def setup_cu_numerology_lte_option_addnull(self, add_null):
        assert add_null in [0, 1]
        self.write("ORAN:CONFigure:NUMErology:LTE:IQOPtion:ADDNull {}".format(add_null))


    # Setup => C/U Plane Builder Configuration => Beamforming
    def setup_cu_beamforming(self):
        pass

    # Setup => C/U Plane Builder Configuration => Timing
    def setup_cu_timing(self):
        pass

    def setup_cu_timing_delay(self, delay):
        # delay in microsecond
        self.write("ORAN:CONFigure:TIMing:STIMulus:ALIGn:DELay {}".format(delay))

    def setup_cu_timing_boundary(self, boundary):
        assert boundary in [0, 1]
        self.write("ORAN:CONFigure:TIMing:STIMulus:ALIGn:CPLAne:TIMe {}".format(boundary))

    def setup_cu_timing_dl_cplane(self, dc_ns):
        self.write("ORAN:CONFigure:TIMing:DOWNlink:TIMing:DLCPlane:TIMe {} ns".format(dc_ns))

    def setup_cu_timing_dl_uplane(self, du_ns):
        self.write("ORAN:CONFigure:TIMing:DOWNlink:TIMing:DLUPlane:TIMe {} ns".format(du_ns))

    def setup_cu_timing_ul_cplane(self, uc_ns):
        self.write("ORAN:CONFigure:TIMing:UPlink:TIMing:ULCPlane:TIMe {} ns".format(uc_ns))

    def setup_cu_timing_ul_uplane(self, uu_ns):
        self.write("ORAN:CONFigure:TIMing:UPlink:TIMing:ULUPlane:TIMe {} ns".format(uu_ns))

    # Setup => C/U Plane Builder Configuration => Options
    def setup_cu_options(self):
        pass

    def setup_cu_options_mtu(self, mtu):
        self.write("ORAN:CONFigure:OPTions:MTU {}".format(mtu))

    def setup_cu_options_dis_vlan_tags(self, dis_vlan_tags):
        assert dis_vlan_tags in [0, 1]
        self.write("ORAN:CONFigure:OPTions:VLAN:TAGs:ENABle:ID {}".format(dis_vlan_tags))

    def setup_cu_options_vlan_id(self, vlan_id):
        self.write("ORAN:CONFigure:OPTions:VLAN:ID {}".format(vlan_id))

    def setup_cu_options_seq_id_zero(self, seq_id_zero):
        assert seq_id_zero in [0, 1]
        self.write("ORAN:CONFigure:OPTions:SEQuence:IDZERO:ENABle {}".format(seq_id_zero))
        
    def setup_cu_options_remask(self, remask):
        assert remask in [0, 1]
        self.write("ORAN:CONFigure:OPTions:REMAsk:ENABle {}".format(remask))

    def setup_cu_options_syminc(self, syminc):
        assert syminc in [0, 1]
        self.write("ORAN:CONFigure:OPTions:SYMinc:ENABle {}".format(syminc))
        
    def setup_cu_options_rb_indicator(self, rb_indicator):
        assert rb_indicator in [0, 1]
        self.write("ORAN:CONFigure:OPTions:RBINdicator:ENABle {}".format(rb_indicator))
        
    def setup_cu_options_ex_type_6(self, ex_type_6):
        assert ex_type_6 in [0, 1]
        self.write("ORAN:CONFigure:OPTions:Extension:TYPESIX:ENABle {}".format(ex_type_6))
        
    def setup_cu_options_ex_type_10(self, ex_type_10):
        assert ex_type_10 in [0, 1]
        self.write("ORAN:CONFigure:OPTions:EXTension:TYPETEN:ENABle {}".format(ex_type_10))
    
    def setup_cu_options_prach_type_3_1_message(self, prach_type_3_1_message):
        assert prach_type_3_1_message in [0, 1]
        self.write("ORAN:CONFigure:OPTions:PRACH:TYPETHREE:TYPEONE:ENABle {}".format(prach_type_3_1_message))
        
    def setup_cu_options_force_single_section(self, force_single_section):
        assert force_single_section in [0, 1]
        self.write("ORAN:CONFigure:OPTions:SINGle:SECTion {}".format(force_single_section))
        
    def setup_cu_options_type_0_message(self, type_0_message):
        assert type_0_message in ["NONE", "0", "UNSLOT", "1", "UNPRB", "2"]
        self.write("ORAN:CONFigure:OPTions:CPLAn:TYPEZERO:MESSage {}".format(type_0_message))
        
    def setup_cu_options_create_uu(self, create_uu):
        assert create_uu in [0, 1]
        self.write("ORAN:CONFigure:OPTions:UPLAn:CREAte {}".format(create_uu))

    def setup_cu_options_fs_adj(self, fs_adj):
        self.write("ORAN:CONFigure:OPTions:DIGital:POWer:ADJust {}".format(fs_adj))
        
    def setup_cu_options_fixed_256q_scal(self, fixed_256q_scal):
        assert fixed_256q_scal in [0, 1]
        self.write("ORAN:CONFigure:OPTions:DIGital:POWer:QAM:Fixed {}".format(fixed_256q_scal))

    def setup_cu_options_add_iqp_scal(self, add_iqp_scal):
        self.write("ORAN:CONFigure:OPTions:DIGital:POWer:IQ:SCALing {}".format(add_iqp_scal))

    def setup_cu_options_add_iqp_scal_carrier(self, carrier, add_iqp_scal):
        self.write("ORAN:CONFigure:OPTions:IQ:NR::SCALing:DBfs:CARRier carrier index,scaling {},{}".format(carrier, add_iqp_scal))

    # Setup => C/U Plane Builder Configuration => DSS
    def setup_cu_dss(self):
        pass

    # Setup => C/U Plane Builder Configuration => Load Balancing
    def setup_cu_load_balancing(self):
        pass

    # Setup => C/U Plane Builder Configuration => Optimization
    def setup_cu_optimization(self):
        pass

    # File => Recall => Signal Studio Project
    def recall_scp(self, scp):
        # ORAN:IMPO:WAV 'C:\ORAN FILES\A1-5_PN9_BLER.scp'
        self.write("ORAN:IMPOrt:WAVeform '{}'".format(scp))
        
    # File => Recall => Open RAN Studio Setup
    def recall_orstx(self):
        pass

    # Load .scp file and .orstx file into the Open RAN Studio software.
    def recall_scp_orstx(self, scp, orstx):
        # ORAN:IMPO:WAV:CONF 'C:\temp\test.scp','C:\temp\config.orstx'
        self.write("ORAN:IMPOrt:WAVeform:CONFigure '{}','{}'".format(scp, orstx))

    # Export O-RAN Stimulus File
    def export_pcap(self):
        self.write("ORAN:EXPort:STIMulus")

    # Load Stimulus
    def load_pcap(self, module, pcap):
        # ORAN:REST:MODule[n]:PCAP:LOAD 'stimulus.pcap'
        # ORAN:REST:MOD0:PCAP:LOAD 'C:\ORAN FILES\stimulus.pcap'
        self.write("ORAN:REST:MODule{}:PCAP:LOAD '{}'".format(module, pcap))

    def play(self, module):
        self.write("ORAN:REST:MODule{}:PLAYer:STARt".format(module))

    def stop(self, module):
        self.write("ORAN:REST:MODule{}:PLAYer:STOP".format(module))

    # Single/Continuous Sweep
    def sweep(self, module, rfra):
        # ORAN:REST:MODule0:PLAYer:RFRAme 0|1
        # ORAN:REST:MOD0:PLAY:RFRA 0
        assert rfra in [0, 1]
        self.write("ORAN:REST:MODule{}:PLAYer:RFRAme {}".format(module, rfra))

    # Record Length (in units of Radio Frames)
    def record_length(self, module, rfra):
        # ORAN:REST:MODule0:RECorder:RFRAme
        # ORAN:REST:MOD0:REC:RFRA 1
        self.write("ORAN:REST:MODule{}:RECorder:RFRAme {}".format(module, rfra))

    # Return the current state of the player.
    def player_state(self, module):
        # ORAN:REST:MODule[n]:PLAYer:STATe?
        # ORAN:REST:MOD0:PLAY:STAT?
        result = self.query("ORAN:REST:MODule{}:PLAYer:STATe?".format(module))
        print("player_state={}".format(result))

    def service_state(self):
        result = self.query("ORAN:REST:SERVice:STATe?")
        print("service_state={}".format(result))
        return result

    def version(self):
        result = self.query("ORAN:REST:VERsion?")
        print("version={}".format(result))
        return result

    def idn(self):
        result = self.query("*IDN?")
        print("IDN={}".format(result))
        return result

    def rest_start(self):
        self.write("ORAN:REST:SERVice:STARt")

    def rest_stop(self):
        self.write("ORAN:REST:SERVice:STOP")

    def load_configuration(self):
        self.scp = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.scp"
        self.orstx = "C:\\Users\\andrew\\2022_0804\\test.orstx"
        self.module = "0"
        self.pcap = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.pcap"
        self.rfra = "0"
        self.recall_scp_orstx(self.scp, self.orstx)
        self.load_pcap(self.module, self.pcap)
        
    def start(self):
        self.sweep(self.module, self.rfra)
        self.play(self.module)
        
    def instrument_configuration(self):
        ru_mac = ""
        du_mac = ""
        speed_ethernet = "1,1"
        speed_mplane = ""
        ref_clock = "1"
        ptp_mode = "2"
        ptp_multicast = "1"
        ptp_domain = "24"
        trigger_mode = "0"

        self.query("ORAN:REST:INSTrument:CONFigure:RUMAC {};*OPC?".format(ru_mac))
        self.query("ORAN:REST:INSTrument:CONFigure:DUMAC {};*OPC?".format(du_mac))
        self.query("ORAN:REST:INSTrument:CONFigure:QSFP:SPEed {};*OPC?".format(speed_ethernet))
        self.query("ORAN:REST:INSTrument:CONFigure:PTP:REFClock {};*OPC?".format(ref_clock))
        self.query("ORAN:REST:INSTrument:CONFigure:PTP:MODe {};*OPC?".format(ptp_mode))
        self.query("ORAN:REST:INSTrument:CONFigure:PTP:MULTicast {};*OPC?".format(ptp_multicast))
        self.query("ORAN:REST:INSTrument:CONFigure:PTP:DOMain {};*OPC?".format(ptp_domain))
        self.query("ORAN:REST:INSTrument:CONFigure:TRIGger:MODe {};*OPC?".format(trigger_mode))
