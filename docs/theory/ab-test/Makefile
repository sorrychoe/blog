.PHONY: all init install data clear

NAME = AB Test Theory

SHELL := bash
python := python3

# pass pip_user_option=--user to install into the user site-packages instead
# of the (virtual) environment's default, e.g. `make install pip_user_option=--user`
pip_user_option :=

ifeq ($(OS),Windows_NT)
	python := python
endif

all:
	@echo 'the Make of AB Test Theory'

init:
	$(python) -m pip install $(pip_user_option) --upgrade pip
	$(python) -m pip install jupyter

install:
	$(python) -m pip install $(pip_user_option) -r requirements.txt

# Regenerate the datasets in notebook/data/ (deterministic, seeds fixed).
data:
	cd notebook && $(python) src/generate_data.py && $(python) src/generate_causal_data.py

clear:
	shopt -s globstar ; \
	rm -fr **/__pycache__ **/.ipynb_checkpoints ;
