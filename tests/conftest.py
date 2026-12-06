import os, sys
# Ensure MyCAD root is in sys.path
MYCAD_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MYCAD_ROOT not in sys.path:
    sys.path.insert(0, MYCAD_ROOT)
