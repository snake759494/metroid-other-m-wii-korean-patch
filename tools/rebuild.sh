#!/bin/bash
set -e
cd /d/wii/메트로이드_아더엠/work
export PYTHONIOENCODING=utf-8
python ../tools/py/build.py
[ -d num ] || ../tools/wit/wit.exe extract original.iso num --psel data --files "-sound/" --files "-movie/" -q
python ../tools/py/mkimg.py
rm -rf num
rm -f dec.iso
../tools/wit/wit.exe copy original.iso dec.iso --enc decrypt --psel whole -q
python ../tools/py/patchiso.py dec.iso
O=patched.iso
rm -f $O
../tools/wit/wit.exe copy dec.iso $O --enc encrypt --psel whole -q
rm -f dec.iso
python ../tools/py/inject.py fixtmd $O
../tools/wit/wit.exe verify $O --psel data 2>&1 | tail -2
