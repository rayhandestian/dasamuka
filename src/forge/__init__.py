"""The workshop: everything needed to carve the file out of its own source.

Nothing here imports anything outside the standard library, and nothing here
calls a compressor or a transcendental function from it either: zlib's output
and libm's last digit differ between machines, and this file has to come out
the same on all of them.
"""
