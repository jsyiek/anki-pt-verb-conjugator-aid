ADDON_NAME := pt_verb_conjugator
SRC_DIR := src
VENDOR_DIR := $(SRC_DIR)/vendor
BUILD_DIR := build
ANKIADDON := $(BUILD_DIR)/$(ADDON_NAME).ankiaddon

# Anki addons directory (override with: make install ANKI_ADDONS_DIR=...)
ANKI_ADDONS_DIR ?= $(HOME)/.local/share/Anki2/addons21

.PHONY: all windows linux vendor clean package install devlink

all: windows

# ── Platform targets ──────────────────────────────────────────────────────────
# Target-specific VENDOR_FLAGS propagate to the vendor prerequisite.

windows: VENDOR_FLAGS = \
	--platform win_amd64 \
	--python-version 3.9 \
	--implementation cp \
	--abi cp39 \
	--only-binary :all:
windows: package

linux: VENDOR_FLAGS =
linux: package

# ── Core targets ──────────────────────────────────────────────────────────────

vendor:
	chmod -R +w $(VENDOR_DIR) 2>/dev/null || true
	rm -rf $(VENDOR_DIR)
	pip install --target $(VENDOR_DIR) $(VENDOR_FLAGS) -r requirements.txt
	find $(VENDOR_DIR) -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find $(VENDOR_DIR) -type d -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true

package: vendor
	mkdir -p $(BUILD_DIR)
	cd $(SRC_DIR) && zip -r ../$(ANKIADDON) * -x "__pycache__/*"

install: package
	mkdir -p $(ANKI_ADDONS_DIR)/$(ADDON_NAME)
	cd $(SRC_DIR) && cp -r . $(ANKI_ADDONS_DIR)/$(ADDON_NAME)/

devlink:
	mkdir -p $(ANKI_ADDONS_DIR)
	ln -sfn $(abspath $(SRC_DIR)) $(ANKI_ADDONS_DIR)/$(ADDON_NAME)

clean:
	chmod -R +w $(VENDOR_DIR) 2>/dev/null || true
	rm -rf $(BUILD_DIR) $(VENDOR_DIR)
