"""Root conftest.py - ensures the app package is importable from project root."""
import sys
import os
 
# Add the project root to sys.path so `from app import ...` works
sys.path.insert(0, os.path.dirname(__file__))