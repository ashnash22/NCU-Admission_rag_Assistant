"""
Global test configuration and fixtures for NCU Admission RAG pipeline.
"""
import os

# Prevent OpenMP runtime conflict aborts on Windows
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

# If network access to HF Hub is unavailable or restricted, prefer local cache without retrying
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

