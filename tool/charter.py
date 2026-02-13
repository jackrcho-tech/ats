import matplotlib.pyplot as plt
import numpy as np

class charter(object):
    def __init__(self):
        pass
        
    def draw(self, file_path):
        x = np.linspace(0, 10, 100)
        y1 = np.sin(x)
        y2 = np.cos(x)
        y3 = np.tan(x) / 10
        
        plt.figure(figsize=(6, 4))
        
        plt.plot(x, y1, label='sin(x)', color='blue')
        plt.plot(x, y2, label='cos(x)', color='green')
        plt.plot(x, y3, label='tan(x)/10', color='red')
        
        plt.xlabel('X Axis')
        plt.ylabel('Y Axis')
        
        plt.title('Multiple Curves on X/Y Axes')
        plt.grid(True)
        plt.legend()
        
        plt.savefig(file_path)
        plt.close()








