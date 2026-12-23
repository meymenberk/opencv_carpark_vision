# vs code'daki run butonuyla calistirmak icin
import os
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["main.py", "--video", "videos/Top view footage of the parking lot.mp4",
            "--line", "0,295,1280,295,up", "--line", "0,450,1130,450,down",
            "--min-area", "800", "--var-threshold", "80", "--stabilize", "--show-mask"]

import main

main.main()
