PYTHON ?= python3
DOCKER ?= docker
DOCKER_IMAGE ?= ecommerce-spark-tests

.PHONY: test test-unit test-spark docker-build test-docker

test: test-unit test-spark

test-unit:
	PYTHONPATH=bundle/src $(PYTHON) -m pytest -q tests/test_common.py

test-spark:
	PYTHONPATH=bundle/src SPARK_LOCAL_IP=127.0.0.1 $(PYTHON) -m pytest -q tests/spark

docker-build:
	$(DOCKER) build -f docker/Dockerfile -t $(DOCKER_IMAGE) .

test-docker: docker-build
	$(DOCKER) run --rm -v "$(CURDIR):/workspace" $(DOCKER_IMAGE)
