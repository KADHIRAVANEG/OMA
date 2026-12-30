# Target A AVR stack and static SRAM accounting

This is an offline link-map and instruction review of the existing
ATmega2560 firmware, not a measured watermark, hardware test, memory
safety proof, or fabrication/flash approval. The result applies to
the specified build, not every compiler or arbitrary corrupted state.

## Identify the build

Source cutoff:
[`80a5e88203e611bb99d91b3bc673cfb6ed437795`](https://github.com/KADHIRAVANEG/OMA/commit/80a5e88203e611bb99d91b3bc673cfb6ed437795).
The project sources were cross-compiled from a detached clean worktree
on 2026-12-30 with GNU AVR GCC 14.2.0 and avr-libc 2.2.1. The
Debian trixie packages were obtained using the signed package index
and extracted in a disposable directory:

| Package version | SHA-256 of the downloaded Debian package |
| --- | --- |
| [gcc-avr 1:14.2.0-2 amd64](https://packages.debian.org/trixie/gcc-avr) | `e1c9985199b9329bcb3efd7a720e9f0b82b8705e80efc883945e0f4be6a915fd` |
| [binutils-avr 2.43.50.20250108-1 amd64](https://packages.debian.org/trixie/binutils-avr) | `d1b81c9a828371037a22a6daa75d1c88ac22941df2f9d729b2305b57cc940854` |
| [avr-libc 1:2.2.1-1 all](https://packages.debian.org/trixie/avr-libc) | `7a5574cd3dad522d72de1304c4e9c15b730b217a7d6a5182c2d7e296ba6b528f` |

Use the existing Makefile MCU, optimization, flags and both translation
units. In a disposable output directory, independently compile a normal
ELF and a report-only ELF, then compare their loadable Intel HEX bytes:

```sh
# From firmware/; use the specified toolchain on PATH.
out=$(mktemp -d)
mkdir "$out/plain" "$out/report"
avr-gcc -std=gnu11 -Os -Wall -Wextra -Werror -mmcu=atmega2560 \
  -DF_CPU=16000000UL -Iinclude src/oma_protocol.c src/mega2560.c \
  -o "$out/plain/oma.elf"
avr-gcc -std=gnu11 -Os -Wall -Wextra -Werror -mmcu=atmega2560 \
  -DF_CPU=16000000UL -fstack-usage -Wl,-Map,"$out/report/oma.map" \
  -Iinclude src/oma_protocol.c src/mega2560.c -o "$out/report/oma.elf"
for dir in plain report; do
  avr-objcopy -O ihex -R .eeprom "$out/$dir/oma.elf" "$out/$dir/oma.hex"
done
cmp "$out/plain/oma.hex" "$out/report/oma.hex"
avr-size -A "$out/report/oma.elf"
avr-nm -n -S "$out/report/oma.elf"
avr-objdump -d "$out/report/oma.elf" > "$out/report/oma.dis"
cat "$out/report/"*.su
sha256sum "$out/plain/oma.hex" "$out/report/oma.hex"
```

For this run both HEX files were byte-identical, with SHA-256
`53a87b75bb4eeff90a94c98fe6016f10ff82bd04a1e82fa4a0971097574e004e`.
The two ELF files were also equal in this checkout. Their digest was
`758a133915f24023df25b6d17ad7f6526eae9e30342c2da751df97851ef766e6`;
debug metadata can depend on the build environment. This is not a claim
that the binary matches earlier AVR GCC 7.3.0 or hosted builds.
No compiled artifacts or vendor toolchain are redistributed.

## Stack charges on the reviewed paths

The [ATmega2560 datasheet, Sections 7.6, 7.8.1 and 8.2](https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/ATmega640-1280-1281-2560-2561-Datasheet-DS40002211A.pdf)
gives an 8 KiB SRAM region and three-byte saved return address for
this MCU's calls and interrupts. The linker places SRAM at data
addresses 0x0200-0x21ff. The startup code sets the stack pointer to
0x21ff and copies/clears static data before calling main. The map
shows .data 238 B, .bss 270 B and .noinit 0 B, contiguous from
0x0200 through 0x03fb, totaling 508 B. .text is 6,354 B; the ELF
debug sections are not allocated SRAM. No heap allocator is linked
on the reviewed paths.

[GCC's stack-usage report](https://gcc.gnu.org/onlinedocs/gcc-13.1.0/gcc/Developer-Options.html#index-fstack-usage)
is per function, not the complete active call chain. The two
application translation units give main 674 B (dynamic, bounded),
oma_receive 24 B, retain_header_suffix 14 B, oma_frame 12 B,
oma_console_seal 7 B and the two ISR entries 10/14 B (static).
The 352-byte diagnostic buffer is already in the main allocation;
adding it separately would double count it. The main disassembly
at 0x09a2-0x09ae allocates 585 B, with 86 pushed outgoing argument
bytes during formatting, plus the startup call's three-byte return
address. This independently reconciles 674 B.

The linked library routines are not reported by the two source .su
files. Review their instruction bodies, not an assumed constant
library overhead. All charges below include the return address for
the function they enter, so it must not be added again at each caller.

| Function or path | Bound (B) | Basis in this ELF |
| --- | ---: | --- |
| main | 674 | 585 local, 86 outgoing, 3 return |
| snprintf | 21 | Four register pushes, 14-byte local area, 3 return |
| vfprintf | 29 | 15 register pushes, three 3-byte allocation RCALLs to the next instruction, two additional pushes, 3 return |
| Longest reviewed formatting helper | 7 | fputc string path: four pushes + return, or __ultoa_invert: one push + return + one internal leaf-call return |
| oma_receive including deepest callee chain | 41 | 24 + 14 retain_header_suffix + 3 memmove; its alternate tail jump to memcpy does not add another return |
| Largest enabled non-nesting ISR | 14 | Compiler report for USART1 RX; disassembly has ten pushes + 3 PC bytes, the report is one byte more conservative |

The only linked indirect call is fputc's device callback at 0x180a.
It is outside the reviewed snprintf call path: snprintf creates a local
string FILE with flags 0x06 at 0x12fa, vfprintf passes that same FILE
to fputc, and the set string flag selects its buffer-write branch
rather than the function-pointer branch at 0x1804. This distinction is
essential: a different FILE or formatting implementation requires a
new analysis. The linked string-length, move/copy and arithmetic
helpers are leaves or tail jumps without added stack frames beyond
their call return. The integer formatting helper's internal leaf calls
are sequential, not simultaneously active. The other main call paths
use the source-reported bounds and these leaf costs; even retaining
main's maximum 674 B for the receive path gives 715 B, below the
formatting path's 731 B.

Both configured interrupt handlers are ordinary default ISR definitions
and their bodies contain no interrupt re-enable or nested call.
[avr-libc's interrupt documentation](https://avrdudes.github.io/avr-libc/avr-libc-user-manual-2.0.0/group__avr__interrupts.html)
explains the default non-nesting behavior. Conservatively add the
larger enabled ISR to the longest foreground path, not both siblings:

| Accounting quantity | Bytes |
| --- | ---: |
| Foreground formatting path | 674 + 21 + 29 + 7 = 731 |
| Maximum reviewed ISR charge | 14 |
| Conditional stack bound | 745 |
| Static SRAM | 508 |
| Static plus conditional stack | 1,253 |
| Unallocated SRAM under this accounting | 8,192 - 1,253 = 6,939 |

The statement is conditional on normal execution of this exact linked
firmware with its two enabled default handlers and the reviewed string
formatting path, not a general stack analyzer or proof under memory
corruption, unexpected interrupts, reset/bootloader behavior outside
the reviewed startup, or changed libraries/compiler options. It does
not establish actual peak use, interrupt latency, optical reliability
or sustained UART throughput. A future device run still needs a
controlled watermark/overflow observation and the independent
electrical/optical validation gates.
