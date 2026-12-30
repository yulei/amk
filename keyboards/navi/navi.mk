
MCU = STM32F412

# The original PCB uses three LEDs and the opposite LCD orientation.
NAVI_REV ?= 2
ifeq ($(NAVI_REV),1)
APP_DEFS += -DNAVI_V1
else ifneq ($(NAVI_REV),2)
$(error NAVI_REV must be 1 or 2)
endif
TINYUSB_ENABLE = yes
TINYUSB_USE_HAL = yes
EECONFIG_FLASH = yes
MSC_ENABLE = yes
DYNAMIC_CONFIGURATION = yes
RGB_LINEAR_ENABLE = yes
#RGB_INDICATOR_ENABLE = yes
VIAL_ENABLE = yes
NKRO_ENABLE = yes
QSPI_ENABLE = yes
VENDOR_USB_ENABLE = yes

UF2_ENABLE = yes
UF2_FAMILY = STM32F4

LINKER_PATH = $(KEYBOARD_DIR)

SRCS += $(KEYBOARD_DIR)/navi.c

SRCS += $(KEYBOARD_DIR)/display.c
SRCS += $(MAIN_DIR)/drivers/st7735.c
SRCS += $(MAIN_DIR)/drivers/spi.c

NOFRENDO_ENABLE = yes

#NO_DEBUG := 0

#RTOS_ENABLE = yes
#ASMFLAGS += -DSYSTEM_CLOCK=96000000

ifeq ($(KEY_PREVIEW),yes)
APP_DEFS += -DKEY_PREVIEW_ENABLE
INCS += build
endif
