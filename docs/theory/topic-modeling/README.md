# 토픽 모델링

여러 토픽 모델링 기법을 Python과 Jupyter Notebook으로 깊이 있게 정리한 자료이다. 다루는 모델은 다음과 같다.

- **Latent Dirichlet Allocation (LDA)**
- **Dynamic Topic Model (DTM)**
- **Topics over Time (ToT)**
- **Correlated Topic Model (CTM)**
- **Structural Topic Model (STM)**
- **Biterm Topic Model (BTM)**
- **BERTopic**

## 코드 실행

노트북 원본과 실행 환경은 [원본 저장소](https://github.com/sorrychoe/topic-modeling-theory)에 있다. Python 3로 돌아가며, STM과 ToT 노트북은 R이, BERTopic 노트북은 한국어 형태소 분석기 Mecab이 추가로 필요하다.

## 목차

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
