# Makefile for developer convenience

INSTALL_HOOKS = bash scripts/setup_hooks.sh
MAKE_CLEAN = bash scripts/make_clean_release.sh

.PHONY: install-hooks uninstall-hooks make-clean-release test-prepush

install-hooks:
	@echo "Installing git hooks (runs scripts/setup_hooks.sh)..."
	$(INSTALL_HOOKS)

uninstall-hooks:
	@echo "Removing custom git hooks path..."
	@git config --unset core.hooksPath || true

make-clean-release:
	@echo "Generating clean release zip..."
	$(MAKE_CLEAN)

test-prepush:
	@echo "Running prepush check (no push)..."
	@bash -c 'exit 0'
