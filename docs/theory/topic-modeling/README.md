# 토픽 모델링

!!! note "원문"
    이 시리즈는 [sorrychoe/topic-modeling-theory](https://github.com/sorrychoe/topic-modeling-theory)의 영어 원문을 한국어로 번역해 정리한 것이다. 노트북 원본과 코드, 데이터는 원본 저장소에서 볼 수 있다.

내가 가장 깊게 파고들었던 분야라고 소개하라고 한다면, 단연 토픽 모델링을 뽑을 수 있다. 지금까지 내가 작성한 논문에 사용된 방법론들은 모두 토픽 모델링 기법이었다고 말해도 과언이 아니다. 본 포스트들은 토픽 모델링 중에서도 대표적인 모델 7개를 소개한다. 논문에서 소개된 원리를 분석하고, 이를 코드로 구현하였다.

다루는 모델은 아래와 같다.

- **Latent Dirichlet Allocation (LDA)**
- **Dynamic Topic Model (DTM)**
- **Topics over Time (ToT)**
- **Correlated Topic Model (CTM)**
- **Structural Topic Model (STM)**
- **Biterm Topic Model (BTM)**
- **BERTopic**

## 코드 실행

노트북 원본과 실행 환경은 [원본 저장소](https://github.com/sorrychoe/topic-modeling-theory)에 있다. 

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

## 참고 논문

| 노트북   | 논문                                                                                                                                                                   | DOI                                                                             |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| LDA      | Blei, D. M., Ng, A. Y., & Jordan, M. I. (2003). *Latent Dirichlet Allocation.* JMLR, 3, 993–1022. (학술지판에는 DOI가 없어 NIPS 2001판 DOI를 표기)                  | [10.7551/mitpress/1120.003.0082](https://doi.org/10.7551/mitpress/1120.003.0082) |
| DTM      | Blei, D. M., & Lafferty, J. D. (2006). *Dynamic Topic Models.* ICML 2006.                                                                                            | [10.1145/1143844.1143859](https://doi.org/10.1145/1143844.1143859)               |
| ToT      | Wang, X., & McCallum, A. (2006). *Topics over time: a non-Markov continuous-time model of topical trends.* KDD 2006.                                                 | [10.1145/1150402.1150450](https://doi.org/10.1145/1150402.1150450)               |
| CTM      | Blei, D. M., & Lafferty, J. D. (2007). *A correlated topic model of Science.* Annals of Applied Statistics, 1(1). (NIPS 2005 *Correlated Topic Models*의 학술지판) | [10.1214/07-AOAS114](https://doi.org/10.1214/07-AOAS114)                         |
| STM      | Roberts, M. E., Stewart, B. M., & Airoldi, E. M. (2016). *A Model of Text for Experimentation in the Social Sciences.* JASA, 111(515).                               | [10.1080/01621459.2016.1141684](https://doi.org/10.1080/01621459.2016.1141684)   |
| BTM      | Yan, X., Guo, J., Lan, Y., & Cheng, X. (2013). *A Biterm Topic Model for Short Texts.* WWW 2013.                                                                     | [10.1145/2488388.2488514](https://doi.org/10.1145/2488388.2488514)               |
| BERTopic | Grootendorst, M. (2022). *BERTopic: Neural topic modeling with a class-based TF-IDF procedure.*                                                                      | [10.48550/arXiv.2203.05794](https://doi.org/10.48550/arXiv.2203.05794)           |
