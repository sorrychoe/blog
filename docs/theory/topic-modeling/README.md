# 토픽 모델링

여러 토픽 모델링 기법을 Python과 Jupyter Notebook으로 깊이 있게 정리한 자료이다. 다루는 모델은 다음과 같다.

- **Latent Dirichlet Allocation (LDA)**
- **Dynamic Topic Model (DTM)**
- **Topics over Time (ToT)**
- **Correlated Topic Model (CTM)**
- **Structural Topic Model (STM)**
- **Biterm Topic Model (BTM)**
- **BERTopic**

## 시작하기

### 준비물

- **Make**: 환경을 구성하기 전에 `Make`가 설치되어 있어야 한다.
  **Windows 사용자**는 [이 안내](https://gnuwin32.sourceforge.net/packages/make.htm)를 참고해 `Make`를 설치하자.

- `PATH`에 잡혀 있는 **Python 3**와 `pip`.

- **R과 `Rscript`** — `notebook/Structural_Topic_Model.ipynb`나 `notebook/Topic_over_Time.ipynb`(`stm`, `topicsovertime` 패키지를 쓰는 R 노트북)를 실행할 때만 필요하다. 필요 없다면 아래의 `make install-r`은 건너뛰자.

- **Mecab (한국어 형태소 분석기)** — `notebook/BERTopic.ipynb`를 실행할 때만 필요하다. `requirements.txt`로 설치되는 `mecab-python3`는 Python 바인딩일 뿐이라, Mecab 실행 파일과 한국어 사전은 운영체제에 따로 설치해야 한다(`konlpy`의 [Mecab 설치 안내](https://konlpy.org/en/latest/install/) 참고). Windows에서는 Linux/macOS보다 설치가 꽤 까다롭다.

### 설치

1. 저장소를 내려받는다.
   ```bash
   git clone https://github.com/sorrychoe/topic-modeling-theory.git
   cd topic-modeling-theory
   ```

2. 초기 설정을 한다.
   ```bash
   make init
   ```

3. 의존성을 설치한다.
   ```bash
   make install          # 전부 설치 (Structural_Topic_Model.ipynb, Topic_over_Time.ipynb 용 R 설정 포함)
   # R 없이 Python 노트북만 쓰려면:
   make install-python
   ```

이제 토픽 모델링 노트북을 살펴볼 준비가 끝났다.

> `requirements.txt`는 정확한 버전 대신 하한(`>=`)만 지정한다. 그래야 사용 중인 Python 버전에 실제로 존재하는 wheel을 `make install`이 찾을 수 있기 때문이다. 그 결과, 노트북을 처음 실행했을 때의 버전(numpy 1.26.4, pandas 2.0.0, tomotopy 0.12.7, bertopic 0.16.4 등)보다 새 버전이 설치되면, 시드를 고정해도 다시 실행했을 때의 토픽 단어나 개수가 노트북에 저장된 출력과 조금 다를 수 있다.

## 노트북 목록

모델마다 별도의 노트북에서 설명과 코드를 함께 다룬다. 아무 노트북이나 실행해 모델이 어떻게 동작하는지 보고, 필요에 맞게 코드를 고쳐 쓰면 된다.

1. **[Latent Dirichlet Allocation (LDA)](notebook/Latent_Dirichlet_Allocation.md)**
    - LDA의 이론과 Python 예제.
2. **[Dynamic Topic Model (DTM)](notebook/Dynamic_Topic_Model.md)**
    - DTM의 이론과 Python 예제.
3. **[Topics over Time (ToT)](notebook/Topic_over_Time.md)**
    - ToT의 이론과 R 예제.
4. **[Correlated Topic Model (CTM)](notebook/Correlated_Topic_Model.md)**
    - CTM의 이론과 Python 예제.
5. **[Structural Topic Model (STM)](notebook/Structural_Topic_Model.md)**
    - STM의 이론과 R 예제.
6. **[Biterm Topic Model (BTM)](notebook/Biterm_Topic_Model.md)**
    - BTM의 이론과 Python 예제.
7. **[BERTopic](notebook/BERTopic.md)**
    - BERTopic의 이론과 Python 예제.

각 노트북의 코드 셀은 `notebook/src/` 아래에 일반 스크립트로도 들어 있다(예: `notebook/src/BERTopic.py`, R 노트북은 `notebook/src/Topic_over_Time.R`). Jupyter 밖에서 실행하거나 비교해 보고 싶을 때 쓰면 된다. 데이터와 출력 경로가 `notebook/src/` 기준이므로 그 안에서 실행하자(예: `cd notebook/src && python3 BERTopic.py` 또는 `Rscript Topic_over_Time.R`).

## 참고 논문

| 노트북 | 논문 | DOI |
|---|---|---|
| LDA | Blei, D. M., Ng, A. Y., & Jordan, M. I. (2003). *Latent Dirichlet Allocation.* JMLR, 3, 993–1022. (학술지판에는 DOI가 없어 NIPS 2001판 DOI를 표기) | [10.7551/mitpress/1120.003.0082](https://doi.org/10.7551/mitpress/1120.003.0082) |
| DTM | Blei, D. M., & Lafferty, J. D. (2006). *Dynamic Topic Models.* ICML 2006. | [10.1145/1143844.1143859](https://doi.org/10.1145/1143844.1143859) |
| ToT | Wang, X., & McCallum, A. (2006). *Topics over time: a non-Markov continuous-time model of topical trends.* KDD 2006. | [10.1145/1150402.1150450](https://doi.org/10.1145/1150402.1150450) |
| CTM | Blei, D. M., & Lafferty, J. D. (2007). *A correlated topic model of Science.* Annals of Applied Statistics, 1(1). (NIPS 2005 *Correlated Topic Models*의 학술지판) | [10.1214/07-AOAS114](https://doi.org/10.1214/07-AOAS114) |
| STM | Roberts, M. E., Stewart, B. M., & Airoldi, E. M. (2016). *A Model of Text for Experimentation in the Social Sciences.* JASA, 111(515). | [10.1080/01621459.2016.1141684](https://doi.org/10.1080/01621459.2016.1141684) |
| BTM | Yan, X., Guo, J., Lan, Y., & Cheng, X. (2013). *A Biterm Topic Model for Short Texts.* WWW 2013. | [10.1145/2488388.2488514](https://doi.org/10.1145/2488388.2488514) |
| BERTopic | Grootendorst, M. (2022). *BERTopic: Neural topic modeling with a class-based TF-IDF procedure.* | [10.48550/arXiv.2203.05794](https://doi.org/10.48550/arXiv.2203.05794) |

## 작성자

- [@sorrychoe](https://www.github.com/sorrychoe)

## 문의

사용 중 문제가 있으면 GitHub 이슈로 남겨 주자.
