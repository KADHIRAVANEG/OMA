# Copyright © 2026 Kadhiravan EG. All Rights Reserved.
CC ?= cc
AVR_PREFIX ?= avr-
.PHONY: test avr clean
build:
	mkdir -p build
test: build
	$(CC) -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined -Iinclude src/oma_protocol.c tests/test_protocol.c -o build/test_protocol
	./build/test_protocol
avr: build
	$(AVR_PREFIX)gcc -std=gnu11 -Os -Wall -Wextra -Werror -mmcu=atmega2560 -DF_CPU=16000000UL -Iinclude src/oma_protocol.c src/mega2560.c -o build/oma_mega2560.elf
	@set -- $$($(AVR_PREFIX)nm -S --defined-only build/oma_mega2560.elf | awk '$$4 == "crc_bytes" {print $$1, $$2}'); \
	  test "$$#" -eq 2 && test "$$((0x$$2))" -eq 512 && test "$$((0x$$1 + 0x$$2))" -le 65536 || \
	  { echo "CRC table is not a 512-byte near-flash object" >&2; exit 1; }; \
	  echo "CRC near-flash table: address=0x$$1 size=0x$$2"
	$(AVR_PREFIX)objcopy -O ihex -R .eeprom build/oma_mega2560.elf build/oma_mega2560.hex
	$(AVR_PREFIX)size -A build/oma_mega2560.elf
clean:
	$(RM) build/test_protocol build/oma_mega2560.elf build/oma_mega2560.hex
