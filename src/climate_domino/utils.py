"""Shared logging and reproducibility helpers."""
import logging
import random
import numpy as np
def get_logger(name: str) -> logging.Logger: return logging.getLogger(name)
def set_seed(seed: int) -> None:
    random.seed(seed); np.random.seed(seed)
