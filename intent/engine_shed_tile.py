# 引擎直证:仓核四格 (4,4),(5,4),(4,5),(5,5) 能不能种?
import sys; sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); import kagsim
g = kagsim.Game(1000003)
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
g.step({"farmer": ["PASS"], "hands": [], "market": [["BUY_SEED", "WHEAT", 2]]}, PASS)
o = g.observe(0); print("seeds", o["private"]["seeds"]["WHEAT"], "farmer", o["farms"][0]["farmer"], "tile(4,4)", o["farms"][0]["tiles"][4][4])
g.step({"farmer": ["PLANT", "WHEAT"], "hands": [], "market": []}, PASS)
o = g.observe(0); print("after PLANT at (4,4): tile", o["farms"][0]["tiles"][4][4], "seeds", o["private"]["seeds"]["WHEAT"])
g.step({"farmer": ["EAST"], "hands": [], "market": []}, PASS); g.step({"farmer": ["PLANT", "WHEAT"], "hands": [], "market": []}, PASS)
o = g.observe(0); print("after PLANT at (5,4): tile", o["farms"][0]["tiles"][4][5], "farmer", o["farms"][0]["farmer"])
