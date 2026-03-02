import argparse
import os
import sys
import struct
from enum import Enum

# Pretty much every Exynos image has the order set as
# BL1, EPBL, BL2, U-BOOT / S-LK, EL3_MON (afaik)
# Every image after BL1 is classed as a "STAGE 2" Image,
# With EPBL being classed as a fixed-size "STAGE 2" Image.

class BlTypes(Enum):
    BL1 = 0
    EPBL = 1
    BL2 = 2
    MAIN_BL = 3
    EL3_MON = 4

BLOCK_SIZE = 512
LK_SIZE = 0x280000
UBOOT_SIZE = 0x180000
UBOOT_SIZE_2 = 0xD1000

sboot_bytes = None

def write_u32(value):
    return struct.pack('<I', value)

def detect_regions():
    is_lk = b"Samsung LK Boot" in sboot_bytes
    is_exy7 = b"EXYNOS7" in sboot_bytes

    bl1_blocks = struct.unpack('<I', sboot_bytes[0:4])[0]
    bl1_size = bl1_blocks * BLOCK_SIZE

    # Stolen check from like every BROM
    if bl1_blocks > 0x276:
        print("Error: BL1 block size too large")
        sys.exit(-1)

    print(f"BL1 Size: 0x{bl1_size:X}")

    # Fixed size STAGE 2 images also specify the size
    epbl_blocks = struct.unpack('<I', sboot_bytes[bl1_size:bl1_size + 4])[0]
    epbl_size = epbl_blocks * BLOCK_SIZE

    if not b"daeh" in sboot_bytes[bl1_size:bl1_size + epbl_size]:
        print("Failed to find header marker in EPBL")
        sys.exit(-1)

    print(f"EPBL Size: 0x{epbl_size:X}")

    if is_lk:
        print("LK Detected")

    print()

    splits = [
        [0x0, bl1_size],
        [bl1_size, bl1_size + epbl_size]
    ]

    # The good part about having a pretty known size to a STAGE 2 image
    # is that we can copy it's sign footer and use it to pretty reliably
    # search for other parts

    sig_size = 512

    # Trust me.
    stage_two_sign_footer_off = (bl1_size + epbl_size) - sig_size - 16
    init_stage_two_sign_footer = sboot_bytes[stage_two_sign_footer_off:stage_two_sign_footer_off + 12] # Don't bother copying sig, type nor key index, it changes
    if init_stage_two_sign_footer == b"\x00" * 12:
        sig_size = 256
        stage_two_sign_footer_off = (bl1_size + epbl_size) - sig_size - 16
        init_stage_two_sign_footer = sboot_bytes[stage_two_sign_footer_off:stage_two_sign_footer_off + 12] # Don't bother copying sig, type nor key index, it changes

    print(f"Initial Stage 2 sign footer: {init_stage_two_sign_footer.hex()}")

    type_zero_stage_two_sign_footer = bytearray(init_stage_two_sign_footer)
    type_zero_stage_two_sign_footer[8:12] = write_u32(0)

    type_one_stage_two_sign_footer = bytearray(init_stage_two_sign_footer)
    type_one_stage_two_sign_footer[8:12] = write_u32(1)

    type_two_stage_two_sign_footer = bytearray(init_stage_two_sign_footer)
    type_two_stage_two_sign_footer[8:12] = write_u32(2)

    sign_footers = [type_zero_stage_two_sign_footer, type_one_stage_two_sign_footer, type_two_stage_two_sign_footer]

    print(f"Type 0 Stage 2 sign footer: {type_zero_stage_two_sign_footer.hex()}")
    print(f"Type 1 Stage 2 sign footer: {type_one_stage_two_sign_footer.hex()}")
    print(f"Type 2 Stage 2 sign footer: {type_two_stage_two_sign_footer.hex()}")
    print()

    offsets = []

    for sign_footer in sign_footers:
        if len(offsets) != 0:
            start = offsets[-1]
        else:
            start = bl1_size + epbl_size

        while True:
            idx = sboot_bytes.find(sign_footer, start)
            if idx == -1:
                break

            start = idx + sig_size + 16

            if len(offsets) != 0:
                if start - offsets[-1] < 0x1000:
                    continue

            # Align
            start = (start + 0xFFF) & ~0xFFF

            if start >= len(sboot_bytes):
                continue

            print(f"Type {sign_footers.index(sign_footer)} sign footer found at 0x{start:X}")

            offsets.append(start)


    bl_size = UBOOT_SIZE

    if is_exy7:
        bl_size = UBOOT_SIZE_2
        print()
        print("Exynos7 bootloader detected! Set new U-BOOT Size")

    print()
    if is_lk:
        print("Travelling to find LK")
        bl_size = LK_SIZE
    else:
        print("Travelling to find U-BOOT")

    print()

    bl_start = offsets[0]

    i = offsets[0]

    while i < len(sboot_bytes) - offsets[0]:
        if sboot_bytes[i:i + 1] != b"\x00":
            if i % 0x200 != 0:
                print(f"Removed false sign footer in area 0x{i:X}")
                print()

                offsets.pop(0)
                if not offsets:
                    break

                i = offsets[0]
                continue

            bl_start = i
            break

        i += 1

    print("Splits: ")

    for i, offset in enumerate(offsets):

        if i + 2 == BlTypes.MAIN_BL.value:
                splits.append([bl_start, bl_start + bl_size])

                if i == len(offsets) - 1:
                    splits.append([bl_start + bl_size, offset])
        else:
            splits.append([splits[i + 1][1], offset])

    for i, split in enumerate(splits):
        if split[0] > split[1]:
            break

        try:
            if i == BlTypes.MAIN_BL.value:
                if is_lk:
                    print(f"LK: 0x{split[0]:X}-0x{split[1]:X}")
                else:
                    print(f"U-BOOT: 0x{split[0]:X}-0x{split[1]:X}")
            else:
                print(f"{BlTypes(i).name}: 0x{split[0]:X}-0x{split[1]:X}")
        except:
            print(f"Unknown part: 0x{split[0]:X}-0x{split[1]:X}")

def main():
    global sboot_bytes

    parser = argparse.ArgumentParser(description="Split detection program for Exynos bootloaders.")
    parser.add_argument('-s', '--sboot', type=str, help="Path to the sboot.bin file", required=True)

    args = parser.parse_args()

    if args.sboot:
        if os.path.isfile(args.sboot):
            sboot_handle = open(args.sboot, "rb")

            print(f"Using file: {args.sboot}")
            sboot_bytes = bytearray(sboot_handle.read())
            sboot_handle.close()
            detect_regions()
        else:
            print(f"Error: The file {args.sboot} does not exist or is not a valid file.")
            sys.exit(-1)

if __name__ == "__main__":
    main()
