# 🇪🇸 카카오톡으로 매일 스페인어 단어 받기

매일 아침 7시(한국시간)에 초급 스페인어 단어 10개가 카카오톡 **나와의 채팅**으로 옵니다.
다음 날에는 어제 단어 복습 퀴즈도 함께 와요.
메시지의 **🔊 발음 듣기** 버튼을 누르면 스페인 원어민 음성(AI)으로 단어 발음을 들을 수 있어요. (전체 듣기, 천천히 듣기 지원) 단어는 `words.csv`에 205개가 있고, 다 돌면 처음부터 반복합니다.

비용: 무료 (카카오 개발자 + GitHub Actions 무료 한도 안)

---

## 1단계. 카카오 앱 만들기 (10분)

> 2025년에 카카오 개발자 사이트가 개편되어 예전 "내 애플리케이션" 메뉴가 **[앱]**으로 바뀌었어요.

1. https://developers.kakao.com 에 카카오 계정으로 로그인
   - 처음이면 **[회원가입]**(개발자 등록)부터 해야 위쪽 메뉴에 **[앱]**이 보여요.
2. 위쪽 메뉴 **[앱]** → 앱 목록에서 **[앱 생성]**
   - 앱 이름: `스페인어봇` / 회사명: 내 이름 / 카테고리: 교육 등 아무거나 / 앱 대표 도메인: 비워두거나 `https://내GitHub아이디.github.io`
   - 운영정책 확인 체크 → **[저장]**
3. **[앱] → [플랫폼 키] → [REST API 키]** 로 들어가서
   - 키 값을 복사해 둡니다.
   - 같은 화면의 **리다이렉트 URI**에 `http://localhost:3000` 등록
   - **클라이언트 시크릿**이 켜져 있으면 코드값도 복사해 둡니다. (꺼져 있으면 건너뛰기)
4. **[카카오 로그인] → [사용 설정]** → 상태를 **ON**
5. **[카카오 로그인] → [동의항목] → [접근권한]** 탭에서 **카카오톡 메시지 전송(talk_message)** 행의 **[설정]** → "선택 동의" → 목적에 `스페인어 단어 알림` 입력 → 저장
6. **[앱] → [제품 링크 관리] → 웹 도메인**에 `https://내GitHub아이디.github.io` 등록 (발음 듣기 링크용, 아이디는 소문자로)

> 메뉴 위치가 조금 다르면 화면 캡처를 보내주세요.

## 2단계. GitHub 저장소 만들기

1. https://github.com 가입 → **New repository** → 이름 예: `spanish-bot`, **Public** 선택 → 만들기
   (발음 페이지를 무료로 올리려면 공개 저장소여야 해요. 카카오 키 같은 비밀값은 Secret에 따로 저장되어 공개되지 않아요. 단어 목록과 진도만 보여요.)
2. 이 폴더의 파일을 전부 올립니다 (**Add file → Upload files**로 드래그).
   `.github` 폴더가 숨김 폴더라 안 보이면, 저장소에서 **Add file → Create new file**로
   `.github/workflows/daily.yml`, `.github/workflows/setup.yml` 경로를 직접 입력하고 내용을 붙여넣으세요.

## 2-1단계. 발음 페이지 켜기

저장소 → **Settings → Pages** → Source: **Deploy from a branch** → Branch: `main`, 폴더: `/docs` → Save
(처음엔 `/docs` 폴더가 없어서 선택이 안 될 수 있어요. 그럴 땐 6단계 테스트를 한 번 돌린 뒤 다시 설정하세요. 첫날 버튼만 안 열리고 다음 날부터 정상이에요.)

## 3단계. GitHub 토큰 만들기 (토큰 자동 갱신용)

1. GitHub 오른쪽 위 프로필 → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**
2. Repository access: **Only select repositories** → `spanish-bot`
3. Permissions → Repository permissions → **Secrets: Read and write**
4. 만료 기간은 길게(최대 1년) → 생성 후 토큰 복사

## 4단계. Secret 등록

저장소 → **Settings → Secrets and variables → Actions → New repository secret**

| 이름 | 값 |
|---|---|
| `KAKAO_REST_API_KEY` | 1단계의 REST API 키 |
| `KAKAO_CLIENT_SECRET` | 1단계 3번의 클라이언트 시크릿 (꺼져 있으면 등록 안 함) |
| `GH_PAT` | 3단계의 GitHub 토큰 |

## 5단계. 카카오 로그인 한 번 하기

1. 아래 주소에서 `여기에_REST_API_키`를 바꿔서 브라우저에 붙여넣기:
   ```
   https://kauth.kakao.com/oauth/authorize?client_id=여기에_REST_API_키&redirect_uri=http://localhost:3000&response_type=code&scope=talk_message
   ```
2. 카카오 로그인 → 메시지 전송 동의
3. "사이트에 연결할 수 없음" 화면이 뜨는 게 정상이에요. 주소창이
   `http://localhost:3000/?code=XXXXXXXX` 처럼 되어 있으면 **code= 뒤의 값**을 복사
4. 저장소 → **Actions → "처음 한 번 - 카카오 토큰 발급" → Run workflow** → 복사한 값 붙여넣고 실행
   (코드는 몇 분 안에 만료되니 바로 하세요)

## 6단계. 테스트

**Actions → "매일 스페인어 단어 보내기" → Run workflow** → 카톡 나와의 채팅에 단어가 오면 끝!
이후로는 매일 아침 7시에 자동으로 옵니다.

---

## 바꾸고 싶을 때

- **단어 수**: `daily.yml`의 `WORDS_PER_DAY: "10"`
- **시간**: `daily.yml`의 cron (UTC 기준, 한국시간 −9시간). 예) 아침 8시 → `"0 23 * * *"`
- **단어 추가/수정**: `words.csv` 편집 (`스페인어,발음,뜻` 형식)
- **처음부터 다시**: `progress.json` 삭제
- **목소리 바꾸기**: `daily.yml`의 '발음 MP3와 듣기 페이지 만들기' 단계에 `env: TTS_VOICE: es-ES-AlvaroNeural` 추가 (남성 음성). 멕시코 발음은 `es-MX-DaliaNeural`

## 참고

- 음성은 Microsoft Edge 읽어주기 음성(edge-tts)을 사용해요. 무료이지만 공식 서비스가 아니라서 언젠가 막힐 수 있어요. 그러면 단어 메시지는 그대로 오고 발음 단계만 실패하니, 알려주시면 다른 음성으로 바꿔 드릴게요.
- 듣기 페이지는 최근 30일치만 보관돼요.

- GitHub 예약 실행은 몇 분~수십 분 늦게 올 수 있어요.
- 카카오 메시지는 한 통에 200자 제한이 있어서 10개 단어가 2~3통으로 나눠 옵니다.
- 카카오 리프레시 토큰은 약 2개월 유효하고, 만료 1개월 전부터 자동으로 새 토큰이 저장돼요.
  혹시 오랫동안 실패하면 5단계를 다시 하면 됩니다.
