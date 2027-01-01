#!/bin/bash
# The encoder for Linux, from glibc 2.35 on, and for Windows, at the same time.
set -euo pipefail
cd "$(dirname "$0")/.."
# the older Linux first: both read what it fetches
( source kit/tools/package/linux/environment; PATH=$PWD/command/older-linux:$PATH JOBS=$(nproc) command/build-codecs linux ) 
JOBS=$(nproc) command/build-codecs windows
