# 서울선거라이브 | 데이터로 읽는 서울시장 선거

![Python](https://img.shields.io/badge/Python-technology-23659b?style=flat-square) ![FastAPI](https://img.shields.io/badge/FastAPI-technology-23659b?style=flat-square) ![SQLite](https://img.shields.io/badge/SQLite-technology-23659b?style=flat-square) ![WebSocket](https://img.shields.io/badge/WebSocket-technology-23659b?style=flat-square) ![OpenAI](https://img.shields.io/badge/OpenAI-technology-23659b?style=flat-square) ![Google Cloud Run](https://img.shields.io/badge/Google%20Cloud%20Run-technology-23659b?style=flat-square)

> 개표 흐름과 후보자 공약을 근거로 연결하는 선거 보도 뉴스룸

| 지역 시각화 | 근거 자료 | 편집 흐름 |
|:---:|:---:|:---:|
| **서울 25개 자치구** | **후보자·공약·개표** | **팩트체크 → 사람 검토 → 승인** |

![대표 화면](docs/images/election-dashboard.png)

---

2026년 제9회 전국동시지방선거 데이터를 활용해 **개표 상황 시각화 → 근거 검색(RAG) → 기사 초안 작성 → 팩트체크 → 사람 검토 → 편집장 승인**을 한 웹앱에서 시연하는 팀 프로젝트입니다.

**보도 기획 의도:** 밤사이 뒤바뀌는 선두와 자치구별 표심을 독자가 시간·지역별로 이해하고, 후보자의 공약을 원문으로 확인할 수 있도록 구성했습니다. 개표 숫자를 나열하는 데서 나아가 ‘언제 격차가 줄었는가’, ‘어디가 접전이었는가’를 지도·타임라인·선거 특집 영상으로 전달합니다. 현장 취재 실적이나 실제 언론사 송고 실적을 뜻하지 않습니다.

**결과물:** [실제 서비스 — 서울선거라이브](https://election-newsroom-985281980153.us-central1.run.app/) · [선거 특집 영상](https://www.youtube.com/watch?v=wxmV5xS3aWU). 웹앱의 ON AIR에서 개표 결과·새벽 역전·접전 지역·투표소 사건 등 주요 구간을 선택해 볼 수 있습니다.

> **구현 범위 안내:** 서울시장 선거 개표 재생 및 서울 25개 자치구 최종 결과 시각화와 전국 후보자 공약 검색을 결합했습니다. 개표 재생의 일부 중간 프레임은 **시연용 재구성**이며, 공약은 **후보자가 제출한 계획**으로 실제 이행 여부를 뜻하지 않습니다. 기사 최종 송고를 자동화하는 서비스가 아닙니다.

## 목차

1. [1. 프로젝트 소개](#1-프로젝트-소개)
2. [2. 기능정의서](#2-기능정의서)
3. [3. 화면구성도](#3-화면구성도)
4. [4. DB 설계](#4-db-설계)
5. [5. 데이터 수집 방법](#5-데이터-수집-방법)
6. [🛠 시스템 아키텍처와 배포 구조](#-시스템-아키텍처와-배포-구조)
7. [📐 UI 가이드](#-ui-가이드)
8. [🔑 데이터 식별자 규칙](#-데이터-식별자-규칙)
9. [📂 프로그램 및 폴더 구조](#-프로그램-및-폴더-구조)
10. [6. 개발 환경](#6-개발-환경)
11. [7. 실행 방법](#7-실행-방법)
12. [8. 테스트 항목](#8-테스트-항목)

---

## 1. 프로젝트 소개

### 주제

선거 데이터 및 공식 공약 자료를 기사 작성의 **검증 가능한 근거**로 연결하는 AI 뉴스룸입니다. 사용자가 개표 수치를 확인하고 후보자의 공약을 검색한 뒤, 근거 ID가 포함된 기사 초안을 만들고 사람의 승인을 거치도록 설계했습니다.

### 주요 독자·사용자

| 대상 | 사용 목적 |
|---|---|
| 일반 독자 | 서울시장 개표 결과와 지역별 차이, 후보자 공약 확인 |
| 취재기자·기사 작성자 | 출처 검색, 근거 ID 확인, 기사 초안 작성·수정 |
| 검토자·편집장 | 팩트체크 결과 확인, 사람 검토, 최종 승인 및 이력 조회 |
| 프로젝트 평가자 | 데이터 출처, RAG 근거, 승인 차단 규칙 및 시연 확인 |

### 화면 이미지

아래 화면은 2026-12-03 공개 서비스에서 Playwright로 캡처한 것입니다(이번 문구 정비 배포 전). 운영 데이터에는 쓰지 않았으며, 배포 서버에서의 승인 시연을 입증하는 화면은 아닙니다.

![개표 상황판과 타임라인](docs/images/election-dashboard.png)

![서울 25개 자치구 최종 결과·접전 비교](docs/images/district-results.png)

### 팀 결과물과 csy04x2의 담당 범위

팀 전체 결과물은 개표 상황판, 자치구 지도·투표 방식 비교, ON AIR 영상·구간 이동, 공약 검색, 기사 작성·검토 화면입니다. 아래 개인 역할은 Git 작성자가 `csy04x2`인 커밋에서 확인되는 범위입니다.

| 담당한 작업 | 확인 가능한 커밋 |
|---|---|
| 후보자·공약 수집 및 전국 공약을 근거 검색·답변에 연결 | `8e5bb2f`, `ea1c9a8`, `d0739d3` |
| 선거 뉴스룸 초기 화면 구성, 근거 기반 AI 답변·초안 작성·기사 수정과 재검증 | `ba11683`, `6d280f1`, `fc7a3dc`, `e1e79b4` |
| 개표 단계별 기사 초점 조정, 독자용 문장·문단 개선, 후보 득표·득표율 주장 검증과 테스트 | `d4cbf32`, `643865d`, `4eaa30a`, `34d5522`, `f4da621`, `78d93e6` |
| 공개 배포 준비, 기사 변경·유료 AI 호출의 팀 인증 및 편집실 인증 | `2739d54`, `2ee98ec` |

### schwatara-eng의 담당 범위

아래 개인 역할은 Git 작성자가 `schwatara-eng`인 커밋에서 확인되는 범위입니다.

| 담당한 작업 | 확인 가능한 커밋 |
|---|---|
| 서울 25개 자치구 최종 개표 지도·접전 순위·투표 방식 비교 시각화 추가 | `dc6db8c`, `03e345b` |
| 개표 타임라인 자료와 재생 화면 연동, 보도 집계·시연 추정값 구분 정리 | `1ea61b1`, `f24c8e8`, `1c05b6f` |
| 개표 상황판·편집실 화면 구성과 ON AIR 영상 구간 탐색 개선 | `f4253ae`, `b2459cc`, `c1a406e` |
| DB 스크립트, 테스트 결과서·사용자 매뉴얼·최종보고서 및 AI 산출물 문서화 | `a873b4a`, `8c19af1`, `a0e991f`, `3017ac4`, `c68f894` |

**선거 방송 콘텐츠:** CSY 채널에 게시한 영상(2026-11-27)은 개표 흐름·25개 구 표심·후보 공약·선거 쟁점·투표소 사건·팩트체크를 구성한 팀 결과물입니다. 지원자 설명에 따르면 csy04x2는 영상에 사용한 데이터·분석 전반과 CapCut에서 영상 요소의 싱크·편집을 담당했습니다. ElevenLabs 내레이션 제작은 팀원이 맡았고, 영상·BGM·효과음은 팀원 측 Claude를 활용해 준비했습니다. 이 역할 구분은 지원자 확인에 근거하며 Git 이력만으로 입증되는 범위와 구분합니다.

### 근거를 기사로 만드는 과정

개표 단계와 사건을 선택하고 근거를 확인한 뒤 초안을 작성합니다. 개표 기사는 시점에 따라 초반 우세·격차 축소·역전·최종 결과에 초점을 달리합니다. 자동 팩트체크는 수치와 등록 근거의 일치 여부를 검사하고, 사람이 원문·맥락·추가 주장을 검토한 뒤 편집장이 승인합니다. 수정하면 초안 상태로 돌아가 다시 검증합니다. 자동 검증 통과는 독립적인 취재나 사실성 보증을 대신하지 않습니다.

## 2. 기능정의서

| ID | 기능 | 입력 / 처리 | 출력·상태 |
|---|---|---|---|
| F01 | 개표 재생·상황판 | 저장된 서울시장 개표 프레임을 WebSocket으로 전달 | 진행률, 후보별 득표, 그래프 |
| F02 | 서울 25개 구 최종 결과 | 저장된 자치구별 개표 결과 사용 | 지도, 접전 지역 비교, 투표 방식별 결과 |
| F03 | 전국 후보자 공약 RAG 검색 | 검색어와 후보자명·지역을 이용한 로컬 키워드 검색 | 공약 원문, 출처 URL, `NEC-PRMS-...` 근거 ID |
| F04 | 근거 기반 AI 답변 | 검색된 근거 최대 5건을 답변 모델에 제공 | 한국어 답변과 실제 사용 근거 ID; API 키 없을 때 원문 반환 |
| F05 | 개표 기사 초안 | 개표 스냅샷 기반 템플릿 또는 선택적 OpenAI 생성 | 제목·본문·근거, 초안 저장 |
| F06 | 공약 기사 초안 | 후보자·지역 검색 후 동일 후보의 공약 원문 선택 | 공약 소개형 초안, 원문 발췌·근거 ID |
| F07 | 기사 수정·보관 | 제목·본문 수정, SQLite 저장 및 목록 조회 | 새로고침 뒤에도 저장 기사 재조회 가능 |
| F08 | 자동 팩트체크 | 개표 기사: 수치·후보·지역·시각·출처 / 공약 기사: 원본·후보·공약명·근거 ID | `pass` / `fail` / `review_required` |
| F09 | 단계별 검토·승인 | 팩트체크 통과 → 사람 검토 → 편집장 승인 | 상태 전이 강제 및 감사 로그 |
| F10 | 승인 후 외부 송고 연동 | 승인 상태와 CMS 설정 확인 | CMS 설정 시 전송; 재생 시연 기사는 외부 전송 차단 |

**구현상 주의점**

- 공약 검색은 **로컬 키워드·문자 2-gram 기반 RAG 검색**입니다. 벡터 DB나 임베딩 검색이 필수적으로 실행되는 구조는 아닙니다.
- 공약 기사 초안은 현재 **공약 목록·원문 발췌 형식**입니다. 뉴스 가치에 따른 쟁점 발굴과 분석형 기사 구성은 **개선 백로그**로 남아 있습니다.
- 공약 팩트체크는 등록 원문 및 연결된 근거가 일치하는지 확인합니다. 공약의 실현 가능성이나 실제 이행 여부를 판정하지 않습니다.
- 공개 배포에서 OpenAI 키가 설정되지 않았다면 챗봇은 검색 원문을 반환합니다. AI 생성 기능이 항상 활성화되는 것은 아닙니다.

## 3. 화면구성도

```mermaid
flowchart TD
    HOME["서울선거라이브"]
    HOME --> BOARD["개표 상황판"]
    HOME --> WRITE["기사 작성"]
    HOME --> REVIEW["팩트체크·승인"]
    HOME --> RAG["근거 검색·답변"]
    HOME --> LIBRARY["저장된 기사"]

    BOARD --> MAP["서울 25개 구 지도·최종 결과"]
    BOARD --> WS["개표 재생·추이 그래프"]
    WRITE --> DRAFT1["개표 집계로 초안 생성"]
    WRITE --> DRAFT2["후보 공약으로 초안 생성"]
    DRAFT1 --> SAVED["SQLite 기사 저장"]
    DRAFT2 --> SAVED
    RAG --> PLEDGES["전국 후보자 공약 검색"]
    RAG --> ANSWER["답변·근거 ID 표시"]
    SAVED --> REVIEW
    REVIEW --> CHECK["① 팩트체크"]
    CHECK --> HUMAN["② 사람 검토"]
    HUMAN --> APPROVE["③ 편집장 승인"]
    APPROVE --> LIBRARY
```

화면은 `static/index.html`, `static/app.js`, `static/final-results.js` 및 스타일 파일로 구성됩니다. 플로팅 RAG 챗봇에서도 근거 기반 질의응답을 이용할 수 있습니다.

### 주요 API

| 경로 | 역할 |
|---|---|
| `GET /health` | 서비스 상태와 외부 연동 설정 여부 확인 |
| `GET /api/replay`, `WS /ws/replay` | 서울시장 개표 재생 |
| `GET /api/count-timeline`, `WS /ws/count-timeline` | 보도 시각 기반 개표 타임라인 |
| `GET /api/rag/search?q=...` | 공약 및 근거 검색 |
| `GET /api/rag/answer?q=...` | 검색 근거에 기반한 답변 |
| `GET /api/rag/search?replay=true&q=...` | 재생 전용 근거 검색 |
| `POST /api/articles` | 개표 기사 초안 생성 |
| `POST /api/articles/from-pledges` | 공약 소개 기사 초안 생성 |
| `GET /api/articles`, `GET /api/articles/{article_id}` | 기사 목록·단건 조회 |
| `PUT /api/articles/{article_id}` | 기사 수정 |
| `POST /api/articles/{article_id}/fact-check` | 팩트체크 |
| `POST /api/articles/{article_id}/human-review` | 사람 검토 |
| `POST /api/articles/{article_id}/approve` | 편집장 승인 |
| `GET /api/articles/{article_id}/audit` | 감사 로그 |
| `POST /api/articles/{article_id}/publish` | 승인 기사 CMS 전송 시도(설정에 따름) |
| `GET /docs` | FastAPI 자동 API 문서 |

## 4. DB 설계

실행 시 **SQLite**에 `articles`와 `audit_logs` 테이블을 생성합니다. 후보자·공약 원본은 현재 **CSV / JSON / XML 파일**로 관리하며 별도 SQLite 테이블로 저장하지 않습니다.

### ERD (Mermaid)

```mermaid
erDiagram
    ARTICLES ||--o{ AUDIT_LOGS : "article_id"

    ARTICLES {
        TEXT article_id PK "기사 UUID"
        TEXT payload "Article 모델 JSON"
        TEXT status "draft 등 현재 상태"
        TEXT created_at "생성 시각 ISO 8601"
        TEXT updated_at "수정 시각 ISO 8601"
    }

    AUDIT_LOGS {
        INTEGER id PK "자동 증가"
        TEXT article_id FK "관련 기사 ID"
        TEXT action "draft_created 등"
        TEXT actor "기록 주체"
        TEXT detail "검토 결과 또는 변경 세부사항"
        TEXT created_at "기록 시각 ISO 8601"
    }
```

> ERD는 **코드상의 논리적 관계**를 나타냅니다. `audit_logs.article_id`는 기사 ID를 참조하지만, SQLite `CREATE TABLE`에는 외래 키 제약이 선언되어 있지 않습니다.

### 기사 데이터 구조

`articles.payload`에는 다음 필드가 JSON으로 저장됩니다.

| 필드 | 의미 |
|---|---|
| `article_id` | 기사 식별자 |
| `article_type` | `election` 또는 `pledge` |
| `title`, `body` | 기사 제목·본문 |
| `status` | `draft` → `fact_checked` → `human_reviewed` → `approved` |
| `snapshot` | 개표 기사의 집계 정보; 공약 기사는 `null` |
| `evidence` | 근거 ID·제목·내용·출처 URL 등의 배열 |
| `created_at`, `updated_at` | 생성·최종 수정 시각 |

수정한 기사는 재검증을 위해 `draft`로 돌아갑니다. DB 구현: `app/services/storage_service.py`.

## 5. 데이터 수집 방법

### 5-1. 후보자·공약

중앙선거관리위원회 공공데이터포털 OpenAPI에서 2026년 6월 3일 지방선거 후보자 및 공약 정보를 수집했습니다.

| 자료 | 대상 및 방법 | 저장 형태 |
|---|---|---|
| 후보자 등록 정보 | 선관위 후보자 등록 API, 선거 종류 코드 `3`·`4`·`11` | 개인정보 최소화 XML, 전국 후보 CSV |
| 후보자 공약 | 선관위 공약 API, 후보자 식별자 기준 요청 | 원본 XML, 통합 JSON |
| 공약 RAG 문서 | 후보 CSV와 공약 JSON을 연결하여 후보명·지역·공약별 근거 ID 부여 | 서버 시작 시 로컬 검색 색인 |

- 선거 종류: `3` 광역단체장, `4` 기초단체장, `11` 교육감
- 수집 후보: **697명**. 공약 API 응답은 **666명**, 이후 원본 XML을 이용한 본문 복구는 **665명·3,325개 본문** 기준으로 확인했습니다. 공약 데이터 미제공·오류가 있는 후보는 별도로 남아 있습니다.
- 공약 본문 XML 필드는 `prmmCont1` ~ `prmmCont10`입니다. 최초 필드명 불일치로 누락된 내용을 **보존된 원본 XML에서 복구**했습니다.
- 후보가 제출한 공약과 실행 완료 정책은 구분해야 하며, 해당 공약 정보를 선관위가 사실관계까지 검증했다는 뜻이 아닙니다.

주요 파일:
- `data/processed/candidates_20260603_all_3-4-11.csv`
- `data/processed/pledges/pledges_20260603_all_3-4-11.json`
- `data/raw/candidates/api/`, `data/raw/pledges/api/`
- `app/services/pledge_documents.py`, `app/services/rag_service.py`

출처: [중앙선관위 공약 OpenAPI](https://www.data.go.kr/data/15040587/openapi.do), [공공데이터포털](https://www.data.go.kr/).

### 5-2. 개표 결과 및 시연 데이터

서울시장 개표 보도 집계와 서울 25개 구 최종 개표 자료를 별도 파일로 관리합니다.

- `data/replay/reported_results.csv`: 연합뉴스가 보도한 99.54%, 100% 시점의 서울시장 후보별 집계
- `data/replay/count_timeline.csv`: 상황판 재생과 기사 초안에 공통으로 사용하는 15단계 개표 타임라인. 집계가 없는 단계에서는 해당 사건 초안을 작성합니다.
- `data/replay/snapshots.json`: 기존 재생 API 호환용 12단계 스냅샷
- `data/replay/rag_documents.json`: 개표 보도 근거 및 재생 자료 설명

출처: [중앙선관위 개표결과 CSV 안내](https://www.data.go.kr/data/15162288/fileData.do), [연합뉴스 99.54% 집계](https://www.yna.co.kr/amp/view/AKR20260604181600004), [연합뉴스 최종 집계](https://www.yna.co.kr/amp/view/AKR20260605106300004).

**실제 보도값과 재구성값을 혼동하지 않도록** 화면 및 기사에서 구분합니다. 자치구 지도는 저장된 최종 결과 데이터를 시각화하며, WebSocket 재생이 실시간 선관위 개표 스트림을 의미하지는 않습니다.

### 5-3. 출처·저작권 및 AI 활용

2026-12-03에 원 제공 페이지와 가공 자료의 이용 조건을 확인했습니다. 아래 조건은 자료별로 적용되며 프로젝트 코드 전체에 대한 라이선스 선언이 아닙니다. 팀원 합의 없이 새로운 코드 라이선스를 부여하지 않습니다.

| 자료 | 출처·조건 및 이 프로젝트의 가공 |
|---|---|
| 후보자·공약·개표 데이터 | 선관위 [후보자 정보 API](https://www.data.go.kr/data/15000908/openapi.do)·[공약 API](https://www.data.go.kr/data/15040587/openapi.do)·[개표 파일](https://www.data.go.kr/data/15162288/fileData.do) 안내는 ‘이용허락범위 제한 없음’. XML·CSV를 정리해 검색 문서·근거 ID·집계·그래프로 변환했습니다. 공개된 인물 정보도 목적에 필요한 범위로 다뤄야 합니다. |
| 서울 자치구 지도 | 원자료: [통계청 SGIS](https://sgis.kostat.go.kr), 공공누리 제1유형(출처표시). 가공: [vuski/admdongkor](https://github.com/vuski/admdongkor), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [가공 자료 이용 조건](https://github.com/vuski/admdongkor/blob/master/LICENSE-DATA)에 따라 두 출처를 보존합니다. 지도 좌표는 `static/final-results.json`에 있으며, 팀 저장소의 도입 커밋은 `dc6db8c`(2026-11-23)입니다. 서울 자치구 경계를 화면 좌표로 변환해 결과 수치·색상을 결합한 사실까지만 확인됩니다. 사용한 외부 경계 파일의 버전·기준일·정확한 변환 경로는 기록이 없어 특정하지 않습니다. 도입 날짜를 경계 원본의 버전으로 간주하지 않습니다. |
| 개표 보도·사건 자료 | `data/replay/count_timeline.csv`, `reported_results.csv`, `rag_documents.json`의 기사별 URL을 근거로 사용합니다. 보도 수치·사건을 정리한 재생 자료이며 언론사 기사·사진·영상의 자유로운 재배포 권한을 뜻하지 않습니다. |
| 선거 특집 영상 | [CSY 채널 원본](https://www.youtube.com/watch?v=wxmV5xS3aWU)을 YouTube 플레이어로 연결하는 팀 제작물입니다. 지원자 확인 기준: csy04x2는 데이터·분석과 CapCut 싱크·편집, 팀원은 ElevenLabs 내레이션 제작 및 Claude를 활용한 영상·BGM·효과음 준비를 담당했습니다. 업로드·제작 사실이 제3자 소재의 권리 확보를 뜻하지 않습니다. |
| 영상에 사용된 음원·효과음·이미지·음성 | 음원·효과음의 원출처와 사용 허락, 이미지·영상 소재의 원출처·생성 경로·사용 허락은 **미확인**입니다. 팀원의 ElevenLabs 계정 플랜·사용 조건 및 사용 음성의 권리·동의도 **미확인**입니다. Claude·ElevenLabs·CapCut 사용만으로 상업적 이용이나 재배포 권리가 확보됐다고 표기하지 않습니다. |
| 포트폴리오 화면 캡처 | 공개 앱 화면을 직접 캡처했습니다. 지도 등의 제3자 자료에 위 출처·조건이 계속 적용됩니다. |

**AI와 사람의 책임:** 웹앱의 OpenAI 연동은 검색 근거를 제공받은 답변·기사 문안 생성에 사용하며 키가 없으면 원문 검색·템플릿 경로를 이용합니다. 자동 팩트체크는 등록된 근거와의 대조이며 독립 취재가 아닙니다. 사람이 수치·맥락·추가 주장·권리 관계를 확인하고, 사람 검토와 편집장 승인을 거치도록 합니다. 승인 이력은 기사별 감사 로그로 남으며, 재생 시연 기사는 외부 CMS 전송을 차단합니다. 코드 이력에도 AI 작성자 이름의 커밋이 있지만 그 명의만으로 실제 기획·검토자를 확정하지 않습니다.

**공개용 후보자 자료:** `data/raw/candidates/api/`의 XML 11개는 원응답에서 기능에 쓰지 않는 생년월일·주소·나이·성별·한자명·직업·학력·경력을 제거한 공개용 가공본입니다. 후보자 ID·이름·정당·선거 종류·선거구·시도·구시군·기호·등록 상태와 응답 집계 정보만 남겼습니다. 지역 분석에는 선거구 정보를 사용하므로 거주지 주소가 필요하지 않습니다. 수집기도 저장 전에 같은 필드만 남깁니다. 서비스의 공약 검색은 기존 최소화 CSV·공약 JSON을 사용하며 후보자 XML을 직접 서빙하지 않습니다. 기존 후보자 값과 공약·개표 분석 파일 14개의 동일성을 대조했습니다. 현재 파일의 최소화는 과거 Git 커밋이나 기존 공개 사본을 삭제하는 작업은 아닙니다.

**그 밖의 공개 자료 점검:** 이전 텍스트 783개 검사에서 비밀 키·개인 연락처 패턴은 검출되지 않았고 DB·실제 `.env`는 추적되지 않습니다. 기존 PDF 7개(24쪽)의 추출 텍스트에서도 이메일·휴대전화·키 패턴은 검출되지 않았습니다. PDF 내부 이미지와 영상의 개인정보·제3자 권리는 텍스트 검사로 보증할 수 없습니다. 권리가 확인되지 않은 자료를 재사용 허가 완료로 표시하지 않습니다.

## 🛠 시스템 아키텍처와 배포 구조

```mermaid
flowchart LR
  NEC["선관위 OpenAPI"] --> C["수집·XML/CSV/JSON 처리"]
  C --> D["원본·정제 데이터"]
  B["브라우저 / 정적 UI"] <-->|"HTTP / WebSocket"| A["FastAPI"]
  D --> A
  A --> S["개표 재생·공약 검색·기사 서비스"]
  S --> DB["SQLite / 로컬 코드 기준"]
  S --> AI["OpenAI / 설정 시"]
```

```mermaid
flowchart LR
  U["독자·편집자"] --> CR["Google Cloud Run / 공개 시연"]
  CR --> WEB["FastAPI + 정적 화면"]
  WEB --> DATA["개표·공약 데이터"]
  WEB --> AI["OpenAI / 설정 시"]
  WEB --> STORE["기사·감사 로그 저장 계층"]
```

현재 공개 URL은 Cloud Run입니다. 저장소 기본 브랜치의 저장 계층은 SQLite 구현이며, 운영 영속 저장소·빌드 트리거 등은 이 코드만으로 확정하지 않습니다. 이전 Railway 설정은 아래 공개 배포 기록에서 별도로 확인할 수 있습니다.

### 기술적 의사결정

| 구현 | 설계 효과 |
|---|---|
| 시연용 개표 재생과 공식 최종 결과 구분 | 재구성 프레임을 실제 관측으로 오인하지 않도록 함 |
| 근거 ID를 기사 객체에 포함 | 출처 추적과 검수에서 근거를 재사용 |
| 상태 전이·감사 로그 | 기사 수정 후 재검증 및 사람 승인 분리 |
| SQLite와 JSON payload | 현재 저장소 구현에서 기사 구조와 변경 이력을 분리 |

## 📐 UI 가이드

| 구분 | 구현 기준 |
|---|---|
| 화면·반응형 | 1000/850/760/640/620/480px 등 화면별 CSS 분기; 고정 해상도 없음 |
| 레이아웃 | 작업 영역 최대 1400px, 상단 브랜드·탐색, 지도·개표·편집 화면 |
| 색상 | 헤더 `#0e1723`, 민트 `#70edc8`, 주요 버튼 `#176b5c`, 구분선 `#dce5e4` |
| 글꼴 | Pretendard, Noto Sans KR; 제목 Paperlogy |
| 버튼·입력 | 기본 버튼 radius 8px/padding 10px 15px; 입력·버튼 공통 글꼴, focus outline 2px |
| 간격 | 작업 영역 padding 30px 4% 100px; 내비게이션 gap 9px |
| 상태 | draft/fact_checked/human_reviewed/approved/rejected, 팩트체크 pass/review_required/fail; 비활성 버튼 표시 |

기준 코드: [static/style.css](static/style.css), [app/models.py](app/models.py).

## 🔑 데이터 식별자 규칙

| 식별자 | 실제 규칙 |
|---|---|
| `article_id` | `uuid4().hex`, 하이픈 없는 UUID 문자열 |
| `audit_logs.id` | SQLite INTEGER PRIMARY KEY AUTOINCREMENT |
| `audit_logs.article_id` | 기사 ID를 논리적으로 참조 (DB FK 제약 없음) |
| `election_id`, `candidate_id`, `evidence_id` | 문자열; 데이터 모델별 식별자 |
| `step_id` | 0 이상 정수인 개표 재생 단계 |

[기사 생성](app/services/article_service.py) · [공약 기사 생성](app/services/pledge_article_service.py) · [저장소](app/services/storage_service.py) 기준.

## 📂 프로그램 및 폴더 구조

```text
app/
  main.py                 # HTTP·WebSocket·편집 API
  config.py, models.py    # 실행 설정·데이터 모델
  adapters/               # 외부 검색·스트림·CMS 연결
  services/               # 개표 재생·공약 RAG·기사·검수·저장
static/
  index.html, style.css, app.js # 웹 UI
  count-history.js, final-results.js, live-districts.js
data/                     # 개표·후보자·공약 자료
collect_candidates_and_pledges.py
collect_seoul_mayor_results.py
fetch_election_pledges.py # 공공데이터 수집
docs/                     # 화면·API 안내
tests/                    # 자동 테스트
```

## 6. 개발 환경

| 구분 | 기술 |
|---|---|
| 언어·런타임 | Python 3.14(로컬 개발), JavaScript, HTML, CSS |
| 백엔드 | FastAPI, Uvicorn |
| 데이터 모델 | Pydantic, pydantic-settings |
| 저장소 | SQLite |
| HTTP 클라이언트 | httpx |
| RAG | 로컬 키워드·문자 2-gram 검색, 근거 ID 인용 |
| 생성형 AI | OpenAI Chat Completions(키 설정 시) |
| 실시간 전송 | WebSocket |
| 테스트 | pytest, FastAPI TestClient |
| 버전 관리·협업 | Git, GitHub, VS Code |
| 공개 시연 배포 | Google Cloud Run (이전 Railway 배포 기록은 7-2 참고) |

의존성 버전은 `requirements.txt`를 기준으로 관리합니다. 환경변수는 `app/config.py`에서 읽으며 비밀 키는 Git에 커밋하지 않습니다.

## 7. 실행 방법

### 7-1. 로컬 실행 (Windows PowerShell)

프로젝트 루트에서 다음 명령을 실행합니다.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- 웹앱: <http://127.0.0.1:8000>
- API 문서: <http://127.0.0.1:8000/docs>
- 헬스 체크: <http://127.0.0.1:8000/health>

`run.py`는 개발용 `reload=True`로 실행됩니다. 프로젝트 내부의 가상환경 파일 변경 때문에 재시작이 반복될 수 있어 위 명령처럼 **자동 재시작 없이 실행**하는 방법을 권장합니다.

`.env.example`을 참고해 프로젝트 루트에 `.env`를 만들고 로컬 편집실 이용 시 `EDITOR_PASSWORD`를 설정합니다. `OPENAI_API_KEY`는 선택 사항이며 미설정 시 검색 원문·템플릿을 이용합니다. 실제 비밀번호·토큰은 README나 화면 캡처에 포함하지 않습니다.

### 7-2. 공개 배포

현재 공개 시연 주소: [Google Cloud Run](https://election-newsroom-985281980153.us-central1.run.app/).

아래는 이전 Railway 배포 환경의 설정 기록입니다. 현재 Cloud Run 설정과 동일하다는 의미는 아닙니다.

| 설정 | 값·설명 |
|---|---|
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}` |
| `DATABASE_URL` | `sqlite:////data/election_newsroom.db` |
| Volume Mount Path | `/data` |
| `OPENAI_API_KEY` | 필요할 때만 Railway Variables에 등록 |
| `APP_MODE` | 공개 배포는 `production` 사용 |
| `NEWSROOM_WRITE_TOKEN` | 기사 변경 API와 유료 AI 답변에 사용하는 팀 토큰. `production`에서 미설정하면 해당 요청은 503으로 차단됨 |
| `EDITOR_PASSWORD` | 편집실 화면 잠금 해제용 비밀번호. 기사 변경 API의 팀 토큰 인증도 별도로 적용 |

공개 읽기 API와 화면은 조회할 수 있으며 기사·감사 로그에 민감한 원고나 개인정보를 저장하지 않습니다. 토큰은 `X-Newsroom-Token` 헤더로 검사하고, 편집실 비밀번호는 서버에서 확인합니다. 공개 서비스의 보안 설정을 유지하며 캡처를 위해 인증을 해제하지 않습니다. 공개 배포는 교육용 시연입니다.

### 7-3. 사용 흐름

1. **개표 상황판:** 서울시장 개표 재생과 자치구별 결과 확인
2. **근거 검색·답변:** 예시 질문 `2026년 서울시장 정원오 후보의 공약을 모두 알려줘`
3. **기사 작성:** 개표 집계 또는 후보자 공약으로 초안 생성
4. **팩트체크·승인:** 자동 검증 → 검토자 입력 → 편집장 승인
5. **저장된 기사:** 목록에서 기사 다시 선택, 편집 이력 조회

기사는 SQLite에 저장되므로 **브라우저 새로고침 후에도 목록에서 재조회**할 수 있습니다. 다만 새로고침 후 마지막으로 열었던 기사를 자동 선택하는 기능은 아직 없습니다.

## 8. 테스트 항목

### 자동 테스트

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

주요 테스트는 다음과 같습니다.

| 테스트 파일 | 검증 내용 |
|---|---|
| `tests/test_replay.py` | 개표 재생 순서·집계 원본 대조, 변조 데이터 차단, 승인 순서, 재생 기사 외부 전송 차단 |
| `tests/test_workflow.py` | 기사 저장, 팩트체크 → 사람 검토 → 편집장 승인, 감사 로그, 승인 전 송고 차단 |
| `tests/test_pledge_rag.py` | 후보자명·지역 조건 검색, 공약 근거 ID, 재생 RAG 색인 분리 |
| `tests/test_pledge_article.py` | 공약 기사 생성·DB 조회·승인, 미존재 후보 차단, 공약 제목 변조 감지 |

**이번 대조 결과(2026-12-03):** 외부 AI 호출을 끈 동일한 테스트 조건에서 수정 전 `HEAD`와 정비 후 코드는 모두 **69건 통과·6건 실패**입니다. 이전의 68건 통과·7건 실패 중 추가 1건은 `test_article_reject.py::test_editor_can_reject_only_after_human_review`로, 외부 AI 맥락 검토가 `review_required`를 반환해 고정 기대값 `pass`와 달라진 경우였습니다. 이번 화면 정비에 따른 회귀는 확인되지 않았습니다. 운영 환경변수·보안 설정은 바꾸지 않았습니다.

재현 시 테스트 프로세스에서만 `$env:OPENAI_API_KEY=''; $env:GOOGLE_FACT_CHECK_ENABLED='false'`를 설정하고 `python -m pytest tests -q --basetemp=exports/portfolio-pytest --tb=short`를 실행합니다. 남은 실패는 `test_ai_draft.py` 2건, `test_factcheck_links.py` 3건, `test_replay.py` 1건입니다. 기사 문구·AI 응답 형식·팩트체크 판정에 대한 기존 기대와 현재 동작의 차이를 이번 작업 범위에서 확대 수정하지 않았습니다. 전체 통과를 주장하지 않습니다.

### 수동 시연 체크

- [x] Railway 공개 주소에서 개표 상황판 표시
- [ ] 전국 공약 RAG 챗봇 질문 및 근거 확인 (기존 개발 기록은 있으나 이번 공개 서버 재검증 생략)
- [ ] 공개 웹앱에서 공약 기사 생성 확인 (운영 데이터 쓰기 금지로 재검증 생략)
- [ ] 공개 서버 SQLite에 기사 저장·재조회 (운영 데이터 쓰기 금지로 재검증 생략)
- [ ] 공개 서버에서 팩트체크 → 사람 검토 → 편집장 승인 전체 흐름 확인
- [ ] Railway 재배포 이후 동일 기사 유지 확인 (현재 추가 검증 생략)

### 남은 개선 백로그

- 공약 5건 단순 나열이 아닌 **쟁점 중심 기사 발굴·분석형 기사 초안** 개선
- 브라우저 새로고침 이후 마지막으로 열었던 기사 자동 선택
- 영상·음원·이미지·음성의 개별 권리 확인

---

**이 프로젝트의 핵심은 AI가 기사를 무조건 발행하는 것이 아니라, 출처와 근거를 남기고 사람이 최종 승인하는 뉴스룸 흐름을 시연하는 데 있습니다.**
