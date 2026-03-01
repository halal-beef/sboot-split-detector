# S-Boot split detection tool

A (dirty written) tool to help find splits on sboot.bin images on Exynos devices to aid usbdl recovery

>[!CAUTION]
> Splits may be inaccurate, take them with a grain of salt.

## How it works

Assuming BL1 and EPBL location and then stealing the sign footer from EPBL and using it to
find other parts.

## Usage

```
❯ python detect-splits.py -h
usage: detect-splits.py [-h] -s SBOOT

Split detection program for Exynos bootloaders.

options:
  -h, --help         show this help message and exit
  -s, --sboot SBOOT  Path to the sboot.bin file
```

## Example outputs

```
❯ python detect-splits.py -s /home/umer/Downloads/p610/sboot.bin
Using file: /home/umer/Downloads/p610/sboot.bin
BL1 Size: 0x2000
EPBL Size: 0x13000

Initial Stage 2 sign footer: 070000000000000000000000
Type 0 Stage 2 sign footer: 070000000000000000000000
Type 1 Stage 2 sign footer: 070000000000000001000000
Type 2 Stage 2 sign footer: 070000000000000002000000

Type 0 sign footer found at 0x44000
Type 0 sign footer found at 0x1DA000
Type 0 sign footer found at 0x21A000
Type 0 sign footer found at 0x31A000

Travelling to find U-BOOT

Splits: 
BL1: 0x0-0x2000
EPBL: 0x2000-0x15000
BL2: 0x15000-0x44000
U-BOOT: 0x5A000-0x1DA000
EL3_MON: 0x1DA000-0x21A000
Unknown part: 0x21A000-0x31A000
```

```
❯ python detect-splits.py -s sboot-x1s.bin
Using file: sboot-x1s.bin
BL1 Size: 0x3000
EPBL Size: 0x13000
LK Detected

Initial Stage 2 sign footer: 160000000400000000000000
Type 0 Stage 2 sign footer: 160000000400000000000000
Type 1 Stage 2 sign footer: 160000000400000001000000
Type 2 Stage 2 sign footer: 160000000400000002000000

Type 0 sign footer found at 0x82000
Type 0 sign footer found at 0x35B000
Type 0 sign footer found at 0x39B000

Travelling to find LK

Splits: 
BL1: 0x0-0x3000
EPBL: 0x3000-0x16000
BL2: 0x16000-0x82000
LK: 0xDB000-0x35B000
EL3_MON: 0x35B000-0x39B000
```

```
❯ python detect-splits.py -s /home/umer/Documents/s21/sboot.bin
Using file: /home/umer/Documents/s21/sboot.bin
BL1 Size: 0x3000
EPBL Size: 0x13000
LK Detected

Initial Stage 2 sign footer: 130000000400000000000000
Type 0 Stage 2 sign footer: 130000000400000000000000
Type 1 Stage 2 sign footer: 130000000400000001000000
Type 2 Stage 2 sign footer: 130000000400000002000000

Type 0 sign footer found at 0xEC000
Type 0 sign footer found at 0x3AC000

Travelling to find LK

Splits: 
BL1: 0x0-0x3000
EPBL: 0x3000-0x16000
BL2: 0x16000-0xEC000
LK: 0xEC000-0x36C000
EL3_MON: 0x36C000-0x3AC000
```
