"""Narrow source-support checks; these do not prove semantic entailment."""
import re

from .leads import ascii_digits


def unsupported_clock_times(reply, evidence):
    pattern = r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?!\d)"
    def clocks(text):
        return {tuple(map(int, value.split(":"))) for value in re.findall(pattern, ascii_digits(text))}
    return bool(clocks(reply) - clocks(" ".join(e["quote"] for e in evidence)))
