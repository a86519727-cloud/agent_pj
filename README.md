# 촬영 실행용 업데이트
사용자가 보고한 Python 3.12.10과 핵심 패키지 5종 버전에 맞춘 실행용 구성이다. 동일한 패키지 5종 조합은 Linux에서 구조 시험하며, 사용자 Windows에서의 실제 Gemini 성공은 별도 확인이 필요하다.
`.env`의 임베딩 모델명 적용 문제를 수정했다.
첫 실행: `python check_setup.py` → `python project.py --case neutral --interactive`
촬영 실행: `python run_recording.py` (실제 API 모드 전용, 단계마다 Enter 및 직접 승인 입력)
실제 결과는 results/에 저장되며 미리 성공 결과를 생성하지 않는다.

# 이전 점검 기록을 활용한 인터넷 장애 재상담 AI 에이전트

한신대학교 인지감성 AI 에이전트 기말 프로젝트. 제공 `ch9_starter`의 LangGraph·RAG·MCP 및 로그·중단/재개 구조를 수정했다. 원본의 주요 4개 파일명을 유지했다.

## 기능
- 상황·감정 분석, 시스템 조회 담당, 문서 검색 담당, 안내문 작성 담당을 연결한다.
- 상담 기록의 나이와 현재 문의의 명시적 충돌을 검사한다. 오래된 기록은 유선 상태를 확인하는 질문 후 조사를 재개한다.
- 지역 장애면 재부팅보다 장애 공지·담당자 문의를 안내한다. 모르는 복구 시각·보상금·접수 완료를 약속하지 않는다.
- 안내문 승인·거절 interrupt가 있다. `--interactive`에서 입력받고 같은 프로세스 안에서 재개한다.
- 상담원 연결 요청은 이관 필요 상태를 기록하는 **모사**다. 실제 통보·A/S 접수·발송은 없다.

## 검증 범위
`evidence/test_summary.json`은 실제 실행한 **17/17 구조 시험** 결과다. MCP는 별도 프로세스와 실제 stdio 연결로 통신하고, 문서는 실제 벡터 저장소에서 검색했다. 다만 `--offline`에서는 문자 해시 시험 임베딩, 규칙 기반 분석·작성으로 대체했다. 실제 Gemini 감정 분류, 모델의 워커 도구 선택, 임베딩 검색 품질, 공감 효과를 검증한 결과가 아니다.

실제 API 모드에서는 제공 코드와 같이 LangChain `create_agent`로 시스템·문서·작성 담당을 생성한다. 외부 감독 역할은 LangGraph research 노드의 명시적 순서로 구현한다. 시스템 담당이 두 조회 도구를 호출하지 않거나 문서 담당이 필수 조항을 검색하지 않으면 성공으로 처리하지 않는다.

## Windows CMD 설치
압축을 풀고 이 README와 `project.py`가 들어 있는 폴더에서 실행한다.

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python test_project.py
python project.py --offline --case neutral --interactive
```
`test_project.py`는 테스트 중 JSON을 일시 변경하고 finally에서 복원한다. 다른 실행과 동시에 돌리지 않는다.

## 실제 Gemini 실행 준비
1. `.env.example`을 `.env`로 복사한다. `.env`를 공유하지 않는다.
2. 예전에 성공한 Vertex ADC 환경이라면 본인 프로젝트 ID와 사용 가능한 모델을 설정한다.
3. 필요 시 Google Cloud SDK 터미널에서 `gcloud auth application-default login`을 실행한다. 로그인은 이 프로그램에서 대신하지 않는다.
4. `GEMINI_MODEL` 기본값은 제공 코드 값이며 이 패키지에서 실제 API 호출을 검증하지 않았다. 모델 미제공 오류면 본인 계정에서 허용된 ID로 바꾼다. 임베딩 모델도 별도 권한이 필요하다.
5. `GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION=global`을 설정한다. API 키 인증을 쓰던 환경과 ADC 변수를 임의로 섞지 않는다.

```bat
python project.py --case neutral --interactive
python project.py --case anxious --interactive
python project.py --case stale --interactive
```
`--offline`을 빼야 실제 API 모드다. 실행 로그 첫 줄에 `real_api`가 있어야 한다. 키를 여기 보내거나 코드에 직접 쓰지 않는다.

## 데모: 상태 변경과 감정 비교
```bat
python set_demo.py --outage off
python project.py --case neutral --interactive
python set_demo.py --outage on
python project.py --case neutral --interactive
python set_demo.py --outage off
python project.py --case anxious --interactive
python project.py --case angry --interactive
python project.py --case stale --interactive
```
마지막 사례의 질문에 `유선도 끊겨요`라고 입력하고, 안내문에 `approve` 또는 `reject`를 입력한다. 오프라인 연습에는 각 project 명령 뒤에 `--offline`을 붙인다. 실제 모델 데모에는 붙이지 않는다.

## 소스 구조
- config.py: 역할·감정 지침·시험 입력
- mcp_server.py: 가상 기록·상태 조회 서버; 본인 세션의 기록만 반환
- rag_tools.py: 조항 분할·벡터 검색·출처, 시험용 임베딩
- workflow.py: 24시간 기준·기록 충돌·질문 한도·확인된 안내 계획
- project.py: 담당 생성·LangGraph·interrupt·실행 로그·CLI
- data/internet_manual.txt: 11개 조항의 실습용 가상 문서
- data/system_state.json: 상담 기록 3건, 지역 상태 2건; 가상 고정 시각
- test_project.py, evidence/: 구조 시험과 실제 실행 증거

RAG는 유사도 상위 4개와 현재 판단에 필요한 조항을 결합한다. 필수 조항은 전체 검색 후보에서 조항 번호로 보충한다. 순수 top-k 검색 성능 비교 실험이 아니다. 주제 또는 매뉴얼 번호를 바꾸면 workflow의 조항 매핑과 가상 규칙도 함께 수정한다.

## 한계
- 24시간·질문 2회는 실제 통신사 규정이 아닌 실습용 규칙이다.
- 기록 충돌과 후속 답변은 제한된 한국어 표현을 처리한다. 자유로운 자연어 이해를 보장하지 않는다.
- 실제 API 모드 작성 담당의 사실 준수는 프롬프트 지시이며 전 문장의 자동 검증기는 없다. 실제 응답을 별도로 읽고 평가해야 한다.
- InMemorySaver와 벡터 저장소는 프로세스 종료 시 사라진다. 별도 장기기억 DB는 없다.
- JSON 파일은 가상 기록 저장소이며 실제 통신사 API·회선 측정·사용자 인증 시스템이 아니다.

## 제출
보고서의 GitHub·유튜브 링크를 실제 주소로 채우고, 실제 API 로그와 캡처를 확보한 뒤 제출한다. 현재 보고서는 구조 시험 결과만 기재한 검증본이며 이 두 링크와 실제 모델 데모가 남아 있다.
GitHub에는 `.env`, ADC 인증 JSON, 실제 고객 기록을 넣지 않는다. 제공 evidence는 가상 데이터만 담았으며 모의 검증임을 표시한다.
