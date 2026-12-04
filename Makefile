PYTHON ?= python
CC ?= gcc
ifeq ($(OS),Windows_NT)
LIB=decoders/osd_cpu.dll decoders/bp_cpu.dll
else
LIB=decoders/osd_cpu.so decoders/bp_cpu.so
endif
.PHONY: native test run bench
native: $(LIB)
decoders/%.so: decoders/%.c
	$(CC) -O3 -ffp-contract=off -shared -fPIC $< -o $@ -lm
decoders/%.dll: decoders/%.c
	$(CC) -O3 -ffp-contract=off -shared $< -o $@ -lm
test: native
	$(PYTHON) -m pytest -q
run: native
	$(PYTHON) main.py
bench: native
	$(PYTHON) -m benchmarks.compare
