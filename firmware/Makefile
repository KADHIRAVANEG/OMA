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
	$(AVR_PREFIX)objcopy -O ihex -R .eeprom build/oma_mega2560.elf build/oma_mega2560.hex
	$(AVR_PREFIX)size -C --mcu=atmega2560 build/oma_mega2560.elf
clean:
	$(RM) build/test_protocol build/oma_mega2560.elf build/oma_mega2560.hex
