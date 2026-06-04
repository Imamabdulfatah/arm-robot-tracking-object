"""Modul koneksi robot DUCO."""

from siasun.cobot.client import DucoCobot
from siasun.cobot.operations import create_default_op

__all__ = [
    "DucoCobot",
    "create_default_op",
]
