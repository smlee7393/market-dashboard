# 읽어 주는 성경

책 이름을 누르거나 말로 찾으면 성경을 천천히 읽어 주는 휴대폰 앱입니다. 한국어·영어·스페인어를 한데 묶었습니다.

**여는 곳: https://smlee7393.github.io/market-dashboard/bible/** (크롬이나 사파리에서 열기)

- 소리는 휴대폰에 들어 있는 목소리(TTS), 말로 찾기는 브라우저의 음성 인식을 씁니다. 서버도 회원 가입도 없습니다.
- 한 번 열면 본문이 휴대폰에 저장되어 인터넷이 없어도 읽을 수 있습니다. (말로 찾기는 인터넷이 필요합니다)

## 본문

| 언어 | 번역본 | 쓸 수 있는 까닭 |
| --- | --- | --- |
| 한국어 | 성경전서 개역한글판 (대한성서공회, 1961) | 저작재산권 보호기간이 2011-12-31에 끝남. 본문은 바꾸지 않고, 출처를 밝힘 |
| 영어 | Berean Standard Bible | 2023-04-30 퍼블릭 도메인으로 공개 |
| 스페인어 | Reina-Valera 1909 | 퍼블릭 도메인 |

`tools/build_bible.py`가 공개 자료 여러 곳에서 받아 절마다 맞춰 보고 `data/`에 저장합니다. 결과는 `data/report.md`. 한국어는 두 자료 가운데 말이 빠지지 않고 대한성서공회 누리집의 개역한글(창세기 1장)과 맞춤법이 같은 쪽(bolls:KRV)을 씁니다. 다른 쪽(getbible)은 150절쯤에서 말이 빠져 있어 비교용으로만 받습니다. (받기 워크플로는 `bible-site` 가지에 있음)

## 파일

| 파일 | 하는 일 |
| --- | --- |
| `books.js` | 66권 이름(세 언어)·줄임말·장 수 |
| `ref.js` | "마태복음 1장 1절부터 4장 2절" 같은 말 알아듣기 |
| `say.js` | 읽어 주기, 숨 쉬는 곳, **발음 고치기 목록(`FIX`)** |
| `app.js` · `index.html` · `style.css` | 화면 |
| `sw.js` · `manifest.webmanifest` | 앱 설치, 인터넷 없이 읽기 |

고친 뒤에는 `sw.js`의 `VERSION`을, 본문을 바꿨으면 `app.js`의 `DATA_VER`도 올립니다.

## 점검

```bash
node bible/test/ref.test.js                    # 찾는 말 알아듣기
node bible/test/say.test.js                    # 전체 본문을 '읽는 소리'로 바꿔 보기 (-v: 발음을 다듬은 곳 보기)
python3 bible/test/build.test.py               # 본문 자료 읽기
python3 bible/test/app.test.py bible               # 휴대폰 크기 화면에서 눌러 보기 (playwright 필요)
python3 bible/test/offline.test.py bible           # 인터넷 끊고 열기
```
