import interface.slide_interface as slide
import threading
import time

axis_map = {"x": {"index": 0, "pulse": 13333}, 
            "y": {"index": 1, "pulse": 7778}}
profile_start_speed = 1
profile_speed = 3
profile_acc_time = 0.1
soft_limit_stop_mode = 1
soft_limit_pos = 60
soft_limit_neg = -60
home_move_direction = 2
home_move_mode = 5
pmove_posi_mode = 0
slide_ip = "192.168.1.55"

class ats_slide(object):
    def __init__(self):
        self._x_pre_pos = 0
        self._y_pre_pos = 0

        self.set_current_card()
        self.set_soft_limit()
        self.set_profile()
        
    def close_all(self):
        slide.decel_stop(0)
        slide.decel_stop(1)
        slide.close_all()

    def release_dll(self):
        slide.release_dll()

    def load_dll(self):
        slide.load_dll()

    def home_sequence(self):
        self.home_move()
        self.home_offset()

    def ethcard_init_ip(self):
        return slide.ethcard_init_ip(slide_ip)
        
    def set_current_card(self):
        serial = self.ethcard_init_ip()
        slide.set_current_card(serial)
        slide.limit_logic(0)
    
    # def set_soft_limit_home(self):
    #     slide.set_soft_limit(0, 0, 0, 0)
    #     slide.set_soft_limit(1, 0, 0, 0)

    def set_soft_limit(self):
        slide.set_soft_limit(0, soft_limit_stop_mode, soft_limit_pos * axis_map["x"]["pulse"], soft_limit_neg * axis_map["x"]["pulse"])
        slide.set_soft_limit(1, soft_limit_stop_mode, soft_limit_pos * axis_map["y"]["pulse"], soft_limit_neg * axis_map["y"]["pulse"])

    def home_move(self):
        slide.home_move(0, home_move_direction, home_move_mode)
        slide.home_move(1, home_move_direction, home_move_mode)
        move_thread = threading.Thread(target=self.move_checker)
        move_thread.start()
        move_thread.join()

    def set_profile(self):
        slide.set_profile(0, profile_start_speed, profile_speed * axis_map["x"]["pulse"], profile_acc_time)
        slide.set_profile(1, profile_start_speed, profile_speed * axis_map["y"]["pulse"], profile_acc_time)

    def pmove(self, dist):
        slide.pmove(0, (dist[0] - self._x_pre_pos) * axis_map["x"]["pulse"], pmove_posi_mode)
        slide.pmove(1, (dist[1] - self._y_pre_pos) * axis_map["y"]["pulse"], pmove_posi_mode)
        self._x_pre_pos = dist[0]
        self._y_pre_pos = dist[1]

        check_thread = threading.Thread(target=self.move_checker)
        check_thread.start()
        check_thread.join()

    def check_done(self, axis):
       return slide.check_done(axis)
    
    def home_offset(self):
        axis_x_val = 28.6
        axis_y_val = 29.5
        self.pmove([axis_x_val, axis_y_val])
        self._x_pre_pos = 0
        self._y_pre_pos = 0

        
    def move_checker(self):
        while True:
            is_moving = self.check_done(0)
            if is_moving == 1:
                time.sleep(0.1)
                continue
            is_moving = self.check_done(1)
            if is_moving == 1:
                time.sleep(0.1)
                continue
            break







