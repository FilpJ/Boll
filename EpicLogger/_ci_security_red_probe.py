"""Temporary negative-test probe for Security CI red/green verification.

Removed in the second commit of this PR; never shipped on main.
"""

import subprocess


def run_untrusted(user_input: str) -> None:
    eval(user_input)
    subprocess.call(user_input, shell=True)
