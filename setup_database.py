#!/usr/bin/env python3
"""Entry point for WDS database delivery (analytical candidate)."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"02.5-database-engineering"/"analytical"))
from delivery import main
if __name__=="__main__":main()
