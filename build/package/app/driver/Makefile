include Kbuild

KDIR ?= /lib/modules/`uname -r`/build

.PHONY: all install modules modules_install clean
all: modules

modules modules_install clean:
	@$(MAKE) -C $(KDIR) M=$$PWD $@

SOURCES := $(patsubst %.o,%.c,$(obj-m))

checkpatch:
	$(KDIR)/scripts/checkpatch.pl $(SOURCES)
