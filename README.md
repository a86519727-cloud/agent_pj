# 점검 이력과 사용자 감정을 고려한 인터넷 장애 상담 멀티 에이전트

한신대학교 인지감성 AI 에이전트 기말 프로젝트이다.

인터넷 장애로 다시 문의하는 이용자를 대상으로 이전 점검 기록과 지역 장애 상태를 확인하고, 필요한 추가 질문과 다음 절차를 안내한다. 사용자가 표현한 감정은 응대 방식에 반영한다.

수업에서 제공된 ch9_starter를 기반으로 LangGraph, RAG, MCP 및 중단·재개 구조를 수정하였다.

## 주요 기능

- RAG를 이용한 인터넷 재상담 매뉴얼 검색
- MCP를 이용한 이전 점검 기록과 지역 장애 상태 조회
- 기록 시각과 현재 증상을 고려한 추가 질문
- 사용자 답변 저장 및 조사 재개
- 감정과 불확실 여부에 따른 응대 방식 변경
- 안내문 승인 및 거절
- 상담원 연결 요청에 대한 이관 필요 상태 기록

## 시스템 구성

LangGraph가 다음 처리 흐름을 연결한다.

분석 → 조사 → 추가 질문 또는 작성 → 안내문 승인·거절

추가 질문에 답변하면 조사 단계로 돌아간다. 상담원 연결을 명시적으로 요청하면 이관 필요 상태를 기록하고 종료한다.

조사 단계는 다음 순서로 실행한다.

1. 시스템 담당이 MCP로 이전 점검 기록과 지역 장애 상태를 조회한다.
2. 규칙에 따라 재확인 여부와 다음 처리 방향을 결정한다.
3. 문서 담당이 RAG로 관련 매뉴얼 조항을 검색한다.
4. 작성 담당이 조회 사실, 문서 근거 및 응대 지침을 바탕으로 안내문을 생성한다.

## 실행 환경

실제 API 시연에 사용한 환경은 다음과 같다.

| Component | Version |
|---|---|
| Python | 3.12.10 |
| LangChain | 1.5.0 |
| langchain-core | 1.8.1 |
| LangGraph | 1.2.22 |
| FastMCP | 4.2.4 |
| langchain-google-genai | 4.5.0 |

운영체제는 Windows이며 버전 출력은 10.0.26300.10251이었다.

시연 화면에 표시된 모델 설정은 다음과 같다.

- 생성 모델: gemini-3.8-flash
- 임베딩 모델: gemini-embedding-001

다른 환경에서 실행할 때는 해당 계정에서 사용할 수 있는 모델과 권한을 확인해야 한다.

## 설치

이 저장소를 내려받은 뒤 project.py와 requirements.txt가 있는 폴더에서 실행한다.

Windows CMD 기준:

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## 실제 API 인증과 환경 설정

이 프로젝트의 실제 시연은 Vertex AI의 ADC 인증을 사용하였다.

Google Cloud SDK가 설치된 터미널에서 다음 명령으로 인증한다.

```bat
gcloud auth application-default login
gcloud auth application-default set-quota-project 본인_프로젝트_ID
```

프로젝트 폴더의 .env.example을 .env로 복사하고 본인의 실행 환경에 맞게 설정한다.

```dotenv
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=본인_프로젝트_ID
GOOGLE_CLOUD_LOCATION=global
GEMINI_MODEL=사용_가능한_생성_모델_ID
GEMINI_EMBED_MODEL=사용_가능한_임베딩_모델_ID
```

위의 프로젝트 ID와 모델 ID는 실제 값으로 바꿔야 한다.
설정만으로 권한이 부여되지는 않으므로 프로젝트의 API 사용 설정과 모델 접근 권한도 필요하다.

.env와 ADC 인증 파일은 GitHub에 업로드하지 않는다.

## 실행 방법

### 환경 점검

```bat
python check_setup.py
```

환경 점검은 패키지와 설정을 확인하며 실제 Gemini 요청을 보내지는 않는다.

### 실제 API 시연

```bat
python record_demo_ko.py
```

각 장면에서 Enter를 눌러 실행한다.
추가 질문과 안내문 승인·거절은 터미널에서 직접 입력한다.

실제 API 호출에는 사용량에 따른 비용이 발생할 수 있다.

### 개별 사례 실행

```bat
python project.py --case neutral --interactive
python project.py --case anxious --interactive
python project.py --case stale --interactive
```

오래된 기록에 대한 추가 질문이 나오면 다음과 같이 입력할 수 있다.

```text
유선도 끊겨요
```

안내문 검토 단계에서는 다음 중 하나를 입력한다.

```text
approve
reject
```

### 오프라인 구조 시험

```bat
python test_project.py
```

오프라인 개별 실행:

```bat
python project.py --offline --case neutral --interactive
```

--offline에서는 감정 분석과 답변 작성을 규칙으로 대체하고 로컬 시험 임베딩을 사용한다.
실제 Gemini 실행 결과와 구분해야 한다.

구조 시험과 시연은 가상 시스템 데이터를 변경할 수 있으므로 동시에 실행하지 않는다.

## 실제 API 시연 결과

Windows 환경에서 다음 7개 장면을 실행하였다.

| ID | Scenario | Final status |
|---|---|---|
| 1 | Baseline reconsultation | draft_approved |
| 2 | Same question with an outage | draft_approved |
| 3 | Anxiety expression added | draft_approved |
| 4 | Outdated inspection record | draft_rejected |
| 5 | Unknown case ID | draft_approved |
| 6 | Compensation inquiry | draft_approved |
| 7 | Human-agent request | handoff_simulated |

관찰 결과:

- 같은 질문에서 지역 장애 값을 변경하자 안내가 무선 확인에서 지역 장애 안내로 바뀌었다.
- 같은 상태에서 불안 표현만 추가하자 처리 판단은 유지되고 공감 문장이 추가되었다.
- 오래된 기록에는 추가 질문을 제시하고 사용자 답변 후 조사를 재개하였다.
- 존재하지 않는 번호에는 조회 불가를 안내하였다.
- 매뉴얼에 없는 보상 금액과 지급 자격을 확정하지 않았다.
- 안내문 승인과 거절, 이관 모사 경로가 각각 실행되었다.

최종 시연 로그:

- results/video_20261220T105535_d8bd31.jsonl
- results/video_20261220T105535_d8bd31_summary.json

7개 장면의 종료는 실행 경로가 완료되었다는 의미이며 답변 품질이나 일반화 성능의 정확도 100%를 의미하지 않는다.

## 오프라인 구조 시험과 증거 파일

evidence/test_summary.json에는 17개 오프라인 구조 시험 결과가 저장되어 있다.

이 시험은 실제 LangGraph와 별도 MCP 서버의 stdio 통신을 사용하되, 감정 분석·답변 작성과 임베딩은 오프라인 대체 기능을 사용하였다.

따라서 오프라인 시험 결과를 실제 Gemini의 감정 인식이나 생성 품질 평가로 해석하지 않는다.

evidence의 환경·호환성 기록은 해당 시험을 수행한 시점의 정보이다.
현재 Windows 실제 API 시연 기록은 results의 최종 시연 로그와 구분하여 확인한다.

## 주요 파일

| File | Main function |
|---|---|
| config.py | Model settings, response styles, and scenarios |
| mcp_server.py | Simulated history and service status tools |
| rag_tools.py | Document splitting, embedding, and retrieval |
| workflow.py | History validation and action planning |
| project.py | Agent orchestration and graph execution |
| check_setup.py | Environment checks |
| record_demo_ko.py | Seven-scene live demonstration |
| set_demo.py | Simulated outage state changes |
| test_project.py | Offline structural checks |
| data/internet_manual.txt | Simulated support manual |
| data/system_state.json | Simulated system records |
| evidence/ | Structural test evidence |
| results/ | Execution logs and summaries |

## 실제 기능과 모사 범위

실제로 동작하는 기능:

- Gemini API 호출
- Gemini 임베딩을 이용한 문서 검색
- 별도 MCP 서버와의 통신
- LangGraph의 추가 질문 및 중단·재개
- 터미널 입력에 따른 안내문 승인·거절

실습용으로 모사한 부분:

- 상담 기록과 지역 장애 데이터
- 고객 세션 구분
- 상담원 이관 필요 상태

실제 회선 측정, 장애 복구, 기사 배정, A/S 접수, 안내문 발송 및 상담원 통보는 수행하지 않는다.

## 한계

- 24시간과 질문 2회 기준은 실제 통신사 규정이 아닌 실습용 규칙이다.
- 기록 경과 시간은 가상 기준 시각을 기준으로 계산한다.
- 후속 답변과 기록 충돌은 제한된 한국어 표현을 처리한다.
- RAG는 유사도 상위 4개 조항과 필수 조항 보충을 결합하므로 순수 top-k 검색 평가와 구분한다.
- 실제 시연에서 점검 사실과 인용 조항이 일치하지 않는 사례가 관찰되었다.
- 명시적인 감정 표현이 없는 입력에서 불확실한 감정 후보가 반환된 사례가 있었다.
- 이전 기록의 유선 상태와 실제 현재 상태를 더 명확히 구분하는 표현 개선이 필요하다.
- 모든 생성 문장을 자동으로 검수하는 기능은 없다.
- 메모리 체크포인터와 벡터 저장소는 프로세스 종료 후 유지되지 않는다.
- 실제 이용자의 상담 효율이나 만족도 향상은 평가하지 않았다.

## AI 활용

ChatGPT를 주제 구체화, 코드 수정, 오류 해결, 시연 구성 및 보고서 초안 정리에 활용하였다.
실행 결과는 Windows 터미널에서 확인하였으며, 기대 효과와 실제 관찰 결과를 구분하였다.

## 데모 영상

유튜브 업로드 후 실제 영상 주소를 입력한다.

## 보안

API 키, .env, ADC 인증 JSON 및 실제 고객 개인정보는 업로드하지 않는다.
공개 로그에도 인증 정보나 개인정보가 포함되지 않았는지 확인한다.# 점검 이력과 사용자 감정을 고려한 인터넷 장애 상담 멀티 에이전트

한신대학교 인지감성 AI 에이전트 기말 프로젝트이다.

인터넷 장애로 다시 문의하는 이용자를 대상으로 이전 점검 기록과 지역 장애 상태를 확인하고, 필요한 추가 질문과 다음 절차를 안내한다. 사용자가 표현한 감정은 응대 방식에 반영한다.

수업에서 제공된 ch9_starter를 기반으로 LangGraph, RAG, MCP 및 중단·재개 구조를 수정하였다.

## 주요 기능

- RAG를 이용한 인터넷 재상담 매뉴얼 검색
- MCP를 이용한 이전 점검 기록과 지역 장애 상태 조회
- 기록 시각과 현재 증상을 고려한 추가 질문
- 사용자 답변 저장 및 조사 재개
- 감정과 불확실 여부에 따른 응대 방식 변경
- 안내문 승인 및 거절
- 상담원 연결 요청에 대한 이관 필요 상태 기록

## 시스템 구성

LangGraph가 다음 처리 흐름을 연결한다.

분석 → 조사 → 추가 질문 또는 작성 → 안내문 승인·거절

추가 질문에 답변하면 조사 단계로 돌아간다. 상담원 연결을 명시적으로 요청하면 이관 필요 상태를 기록하고 종료한다.

조사 단계는 다음 순서로 실행한다.

1. 시스템 담당이 MCP로 이전 점검 기록과 지역 장애 상태를 조회한다.
2. 규칙에 따라 재확인 여부와 다음 처리 방향을 결정한다.
3. 문서 담당이 RAG로 관련 매뉴얼 조항을 검색한다.
4. 작성 담당이 조회 사실, 문서 근거 및 응대 지침을 바탕으로 안내문을 생성한다.

## 실행 환경

실제 API 시연에 사용한 환경은 다음과 같다.

| Component | Version |
|---|---|
| Python | 3.12.10 |
| LangChain | 1.5.0 |
| langchain-core | 1.8.1 |
| LangGraph | 1.2.22 |
| FastMCP | 4.2.4 |
| langchain-google-genai | 4.5.0 |

운영체제는 Windows이며 버전 출력은 10.0.26300.10251이었다.

시연 화면에 표시된 모델 설정은 다음과 같다.

- 생성 모델: gemini-3.8-flash
- 임베딩 모델: gemini-embedding-001

다른 환경에서 실행할 때는 해당 계정에서 사용할 수 있는 모델과 권한을 확인해야 한다.

## 설치

이 저장소를 내려받은 뒤 project.py와 requirements.txt가 있는 폴더에서 실행한다.

Windows CMD 기준:

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## 실제 API 인증과 환경 설정

이 프로젝트의 실제 시연은 Vertex AI의 ADC 인증을 사용하였다.

Google Cloud SDK가 설치된 터미널에서 다음 명령으로 인증한다.

```bat
gcloud auth application-default login
gcloud auth application-default set-quota-project 본인_프로젝트_ID
```

프로젝트 폴더의 .env.example을 .env로 복사하고 본인의 실행 환경에 맞게 설정한다.

```dotenv
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=본인_프로젝트_ID
GOOGLE_CLOUD_LOCATION=global
GEMINI_MODEL=사용_가능한_생성_모델_ID
GEMINI_EMBED_MODEL=사용_가능한_임베딩_모델_ID
```

위의 프로젝트 ID와 모델 ID는 실제 값으로 바꿔야 한다.
설정만으로 권한이 부여되지는 않으므로 프로젝트의 API 사용 설정과 모델 접근 권한도 필요하다.

.env와 ADC 인증 파일은 GitHub에 업로드하지 않는다.

## 실행 방법

### 환경 점검

```bat
python check_setup.py
```

환경 점검은 패키지와 설정을 확인하며 실제 Gemini 요청을 보내지는 않는다.

### 실제 API 시연

```bat
python record_demo_ko.py
```

각 장면에서 Enter를 눌러 실행한다.
추가 질문과 안내문 승인·거절은 터미널에서 직접 입력한다.

실제 API 호출에는 사용량에 따른 비용이 발생할 수 있다.

### 개별 사례 실행

```bat
python project.py --case neutral --interactive
python project.py --case anxious --interactive
python project.py --case stale --interactive
```

오래된 기록에 대한 추가 질문이 나오면 다음과 같이 입력할 수 있다.

```text
유선도 끊겨요
```

안내문 검토 단계에서는 다음 중 하나를 입력한다.

```text
approve
reject
```

### 오프라인 구조 시험

```bat
python test_project.py
```

오프라인 개별 실행:

```bat
python project.py --offline --case neutral --interactive
```

--offline에서는 감정 분석과 답변 작성을 규칙으로 대체하고 로컬 시험 임베딩을 사용한다.
실제 Gemini 실행 결과와 구분해야 한다.

구조 시험과 시연은 가상 시스템 데이터를 변경할 수 있으므로 동시에 실행하지 않는다.

## 실제 API 시연 결과

Windows 환경에서 다음 7개 장면을 실행하였다.

| ID | Scenario | Final status |
|---|---|---|
| 1 | Baseline reconsultation | draft_approved |
| 2 | Same question with an outage | draft_approved |
| 3 | Anxiety expression added | draft_approved |
| 4 | Outdated inspection record | draft_rejected |
| 5 | Unknown case ID | draft_approved |
| 6 | Compensation inquiry | draft_approved |
| 7 | Human-agent request | handoff_simulated |

관찰 결과:

- 같은 질문에서 지역 장애 값을 변경하자 안내가 무선 확인에서 지역 장애 안내로 바뀌었다.
- 같은 상태에서 불안 표현만 추가하자 처리 판단은 유지되고 공감 문장이 추가되었다.
- 오래된 기록에는 추가 질문을 제시하고 사용자 답변 후 조사를 재개하였다.
- 존재하지 않는 번호에는 조회 불가를 안내하였다.
- 매뉴얼에 없는 보상 금액과 지급 자격을 확정하지 않았다.
- 안내문 승인과 거절, 이관 모사 경로가 각각 실행되었다.

최종 시연 로그:

- results/video_20261220T105535_d8bd31.jsonl
- results/video_20261220T105535_d8bd31_summary.json

7개 장면의 종료는 실행 경로가 완료되었다는 의미이며 답변 품질이나 일반화 성능의 정확도 100%를 의미하지 않는다.

## 오프라인 구조 시험과 증거 파일

evidence/test_summary.json에는 17개 오프라인 구조 시험 결과가 저장되어 있다.

이 시험은 실제 LangGraph와 별도 MCP 서버의 stdio 통신을 사용하되, 감정 분석·답변 작성과 임베딩은 오프라인 대체 기능을 사용하였다.

따라서 오프라인 시험 결과를 실제 Gemini의 감정 인식이나 생성 품질 평가로 해석하지 않는다.

evidence의 환경·호환성 기록은 해당 시험을 수행한 시점의 정보이다.
현재 Windows 실제 API 시연 기록은 results의 최종 시연 로그와 구분하여 확인한다.

## 주요 파일

| File | Main function |
|---|---|
| config.py | Model settings, response styles, and scenarios |
| mcp_server.py | Simulated history and service status tools |
| rag_tools.py | Document splitting, embedding, and retrieval |
| workflow.py | History validation and action planning |
| project.py | Agent orchestration and graph execution |
| check_setup.py | Environment checks |
| record_demo_ko.py | Seven-scene live demonstration |
| set_demo.py | Simulated outage state changes |
| test_project.py | Offline structural checks |
| data/internet_manual.txt | Simulated support manual |
| data/system_state.json | Simulated system records |
| evidence/ | Structural test evidence |
| results/ | Execution logs and summaries |

## 실제 기능과 모사 범위

실제로 동작하는 기능:

- Gemini API 호출
- Gemini 임베딩을 이용한 문서 검색
- 별도 MCP 서버와의 통신
- LangGraph의 추가 질문 및 중단·재개
- 터미널 입력에 따른 안내문 승인·거절

실습용으로 모사한 부분:

- 상담 기록과 지역 장애 데이터
- 고객 세션 구분
- 상담원 이관 필요 상태

실제 회선 측정, 장애 복구, 기사 배정, A/S 접수, 안내문 발송 및 상담원 통보는 수행하지 않는다.

## 한계

- 24시간과 질문 2회 기준은 실제 통신사 규정이 아닌 실습용 규칙이다.
- 기록 경과 시간은 가상 기준 시각을 기준으로 계산한다.
- 후속 답변과 기록 충돌은 제한된 한국어 표현을 처리한다.
- RAG는 유사도 상위 4개 조항과 필수 조항 보충을 결합하므로 순수 top-k 검색 평가와 구분한다.
- 실제 시연에서 점검 사실과 인용 조항이 일치하지 않는 사례가 관찰되었다.
- 명시적인 감정 표현이 없는 입력에서 불확실한 감정 후보가 반환된 사례가 있었다.
- 이전 기록의 유선 상태와 실제 현재 상태를 더 명확히 구분하는 표현 개선이 필요하다.
- 모든 생성 문장을 자동으로 검수하는 기능은 없다.
- 메모리 체크포인터와 벡터 저장소는 프로세스 종료 후 유지되지 않는다.
- 실제 이용자의 상담 효율이나 만족도 향상은 평가하지 않았다.

## AI 활용

ChatGPT를 주제 구체화, 코드 수정, 오류 해결, 시연 구성 및 보고서 초안 정리에 활용하였다.
실행 결과는 Windows 터미널에서 확인하였으며, 기대 효과와 실제 관찰 결과를 구분하였다.

## 데모 영상

유튜브 업로드 후 실제 영상 주소를 입력한다.

## 보안

API 키, .env, ADC 인증 JSON 및 실제 고객 개인정보는 업로드하지 않는다.
공개 로그에도 인증 정보나 개인정보가 포함되지 않았는지 확인한다.
