PLUGIN_NAME = my_plugin
SOURCES = my_plugin.cpp

UNAME_S := $(shell uname -s)
TARGET ?= hardware
ARM_CXX ?= arm-none-eabi-g++
ARM_NM ?= arm-none-eabi-nm
ARM_READELF ?= arm-none-eabi-readelf
ARM_SIZE ?= arm-none-eabi-size

ifeq ($(TARGET),hardware)
    CXX = $(ARM_CXX)
    CFLAGS = -std=c++11 \
             -mcpu=cortex-m7 \
             -mfpu=fpv5-d16 \
             -mfloat-abi=hard \
             -mthumb \
             -Os \
             -fPIC \
             -ffunction-sections \
             -fdata-sections \
             -fno-rtti \
             -fno-exceptions \
             -fno-unwind-tables \
             -fno-asynchronous-unwind-tables \
             -Wall \
             -Wextra \
             -Werror
    INCLUDES = -I. -I./distingNT_API/include
    LDFLAGS = -Wl,--relocatable -nostdlib
    OUTPUT_DIR = plugins
    BUILD_DIR = build
    OUTPUT = $(OUTPUT_DIR)/$(PLUGIN_NAME).o
    OBJECTS = $(patsubst %.cpp, $(BUILD_DIR)/%.o, $(SOURCES))
    CHECK_CMD = $(ARM_NM) $(OUTPUT) | grep ' U ' || true
    SIZE_CMD = $(ARM_SIZE) -A $(OUTPUT)

else ifeq ($(TARGET),test)
    ifeq ($(UNAME_S),Darwin)
        CXX = clang++
        CFLAGS = -std=c++11 -fPIC -Os -Wall -Wextra -Werror -fno-rtti -fno-exceptions
        LDFLAGS = -dynamiclib -undefined dynamic_lookup
        EXT = dylib
    endif

    ifeq ($(UNAME_S),Linux)
        CXX = g++
        CFLAGS = -std=c++11 -fPIC -Os -Wall -Wextra -Werror -fno-rtti -fno-exceptions
        LDFLAGS = -shared
        EXT = so
    endif

    ifeq ($(OS),Windows_NT)
        CXX = g++
        CFLAGS = -std=c++11 -fPIC -Os -Wall -Wextra -Werror -fno-rtti -fno-exceptions
        LDFLAGS = -shared
        EXT = dll
    endif

    INCLUDES = -I. -I./distingNT_API/include
    OUTPUT_DIR = plugins
    OUTPUT = $(OUTPUT_DIR)/$(PLUGIN_NAME).$(EXT)
    CHECK_CMD = nm $(OUTPUT) | grep ' U ' || true
    SIZE_CMD = ls -lh $(OUTPUT)
endif

all: $(OUTPUT)

ifeq ($(TARGET),hardware)
$(OUTPUT): $(OBJECTS)
	@mkdir -p $(OUTPUT_DIR)
	$(CXX) $(CFLAGS) $(LDFLAGS) -o $@ $^
	@echo "Built: $@"
	@$(SIZE_CMD)

$(BUILD_DIR)/%.o: %.cpp | $(BUILD_DIR)
	$(CXX) $(CFLAGS) $(INCLUDES) -c -o $@ $<

$(BUILD_DIR):
	@mkdir -p $(BUILD_DIR)

else ifeq ($(TARGET),test)
$(OUTPUT): $(SOURCES)
	@mkdir -p $(OUTPUT_DIR)
	$(CXX) $(CFLAGS) $(INCLUDES) $(LDFLAGS) -o $@ $(SOURCES)
	@echo "Built: $@"
endif

hardware:
	@$(MAKE) TARGET=hardware

test:
	@$(MAKE) TARGET=test

both: hardware test

verify:
	@$(MAKE) TARGET=hardware
	@$(MAKE) TARGET=test
	@$(MAKE) check TARGET=hardware
	@$(MAKE) inspect TARGET=hardware

check: $(OUTPUT)
	@$(CHECK_CMD)

size: $(OUTPUT)
	@$(SIZE_CMD)

ifeq ($(TARGET),hardware)
inspect: $(OUTPUT)
	@$(ARM_READELF) -h $(OUTPUT) | grep -Eq 'Class:[[:space:]]+ELF32' \
		|| (echo "Plugin is not ELF32" >&2; exit 1)
	@$(ARM_READELF) -h $(OUTPUT) | grep -Eq 'Data:[[:space:]]+2.s complement, little endian' \
		|| (echo "Plugin is not little-endian" >&2; exit 1)
	@$(ARM_READELF) -h $(OUTPUT) | grep -Eq 'Type:[[:space:]]+REL' \
		|| (echo "Plugin is not a relocatable object" >&2; exit 1)
	@$(ARM_READELF) -h $(OUTPUT) | grep -Eq 'Machine:[[:space:]]+ARM' \
		|| (echo "Plugin is not built for ARM" >&2; exit 1)
	@$(ARM_NM) --defined-only $(OUTPUT) | grep -Eq '[[:space:]]pluginEntry$$' \
		|| (echo "pluginEntry export is missing" >&2; exit 1)
	@echo "PASS: $(OUTPUT) is a little-endian relocatable ARM plugin with pluginEntry"
	@echo "Review undefined symbols against the pinned API/runtime:"
	@$(ARM_NM) -u $(OUTPUT) || true
else
inspect:
	@echo "inspect is available only for TARGET=hardware" >&2
	@exit 1
endif

clean:
	rm -rf $(BUILD_DIR) $(OUTPUT_DIR)

.PHONY: all hardware test both verify check size inspect clean
