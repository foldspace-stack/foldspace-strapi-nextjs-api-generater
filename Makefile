PROJECT_DIR 							:=  $(shell pwd)
BASE_IMAGE_VERSION					=0.0.2
BASE_IMAGE_NAME						=registry.dafengstudio.cn/foldspace/foldspace-saas-syncoya:${BASE_IMAGE_VERSION}
CONTAINER_NAME							=foldspace-saas-syncoya
CURRENT_DATE							:= $(shell date)

help:
	@echo "USAGE:\t"
	@echo "make [target]"
	@echo ""
	@echo "TARGETS:"
	@awk -F ':|##' '/^[^\t].+?:.*?##/ {printf "\033[36m%-30s\033[0m %s\n", $$1, $$NF}' Makefile

.DEFAULT_GOAL=help
.PHONY=help install install-dev build upload test clean docker-build docker-push docker-run run-dev

install: ## install the package to the active Python's site-packages
	pip install -e .

install-dev: ## install package in development mode
	pip install -e .[dev]

build: ## build the package
	python setup.py sdist bdist_wheel

upload: ## upload the package to PyPI
	twine upload dist/*

upload-test: ## upload the package to TestPyPI
	twine upload --repository-url https://test.pypi.org/legacy/ dist/*

test: ## run tests
	pytest tests/

clean: ## clean build artifacts
	rm -rf build/ dist/ *.egg-info/
