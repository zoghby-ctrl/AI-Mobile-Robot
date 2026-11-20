"""Laptop-side camera preview for the robot demo (issue #28).

Vision runs independently of motion: this package never sends commands to the
robot, never opens a serial/network connection to it, and needs no hardware.
"""
