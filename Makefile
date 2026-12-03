VENV := .venv
BIN  := $(VENV)/bin
NB   := $(wildcard docs/theory/*/notebook/*.ipynb)

.PHONY: serve build setup notebooks clean

serve: setup notebooks   ## 로컬 미리보기: http://127.0.0.1:8000/blog/ (저장하면 자동 새로고침)
	$(BIN)/zensical serve

build: setup notebooks   ## 배포와 동일한 빌드 → site/
	$(BIN)/zensical build

# Zensical 은 .ipynb 를 직접 렌더링하지 못하므로 Markdown(+그림 폴더)으로 변환한다
notebooks: $(NB:.ipynb=.md)

%.md: %.ipynb | setup
	$(BIN)/jupyter nbconvert --to markdown --TagRemovePreprocessor.enabled=True --TagRemovePreprocessor.remove_all_outputs_tags=remove_output --log-level WARN $<

setup: $(BIN)/zensical

$(BIN)/zensical: requirements.txt
	python3 -m venv $(VENV)
	$(BIN)/pip install -q -r requirements.txt
	touch $@

clean:
	rm -rf site .cache $(VENV) $(NB:.ipynb=.md) $(NB:.ipynb=_files)
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
