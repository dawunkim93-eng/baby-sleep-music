# 업로드 문안 — YouTube 설명 템플릿

브랜드: **포근피아노 PogunPiano** · 핸들 `@pogunpiano`
톤: 차분·미니멀 / 대상: 아이와 보호자 / 업로드: 매주 화·금

> `upload.txt`에는 **제목·타임스탬프를 넣지 않습니다.**
> 설명 본문 + 태그 한 줄 + 해시태그 한 줄만 담습니다.
> 해시태그는 테마에 맞게 자동으로 바뀝니다(`src/themes.py`).

---

## A. 메들리(수면/놀이/힐링) 설명

```
🌙 포근한 피아노, 잠드는 밤. 포근피아노입니다.

아이와 부모의 밤을 위한 잔잔한 피아노를 담았습니다.

📌 원곡은 퍼블릭 도메인 자장가이며, 편곡·연주·녹음은 포근피아노의 창작물입니다.
🎹 Piano: Salamander Grand Piano (Yamaha C5) by Alexander Holm, CC BY 3.0 -- rendered with sfizz.

© 2026 포근피아노 PogunPiano. All rights reserved.
무단 복제·재업로드를 금합니다. / Unauthorized reuse is not permitted.
편안한 밤 되세요. 댓글로 오늘의 밤을 남겨주세요 🌙

아기자장가, 수면음악, 자장가, 피아노자장가, 태교음악, lullaby, baby sleep, sleep music, piano lullaby

#아기수면음악 #자장가 #수면피아노 #태교음악 #babysleep #lullaby #sleepmusic #piano #calmmusic #별빛자장가 #밤하늘 #starrynight #nightroutine
```

---

## B. 창작곡(오리지널) 설명

```
🌙 오늘 밤을 위한 작은 자장가. 포근피아노입니다.

아이의 호흡에 맞춰 천천히 흐르는 피아노를 담았습니다.

📌 직접 작곡·연주·녹음한 창작 자장가입니다.
🎹 Piano: Salamander Grand Piano (Yamaha C5) by Alexander Holm, CC BY 3.0 -- rendered with sfizz.

© 2026 포근피아노 PogunPiano. All rights reserved.
무단 복제·재업로드를 금합니다. / Unauthorized reuse is not permitted.
편안한 밤 되세요. 댓글로 오늘의 밤을 남겨주세요 🌙

아기자장가, 수면음악, 자장가, 피아노자장가, 태교음악, lullaby, baby sleep, sleep music, piano lullaby

#아기자장가 #창작자장가 #수면음악 #피아노자장가 #originallullaby #babysleep #lullaby #piano #sleepmusic #calm
```

---

## C. 채널 소개(About)

```
🌙 포근피아노 PogunPiano — 아기와 부모의 밤을 위한 피아노
잠드는 시간을 조금 더 포근하게 만드는 채널입니다.

· 직접 편곡한 자장가와 창작곡
· 1시간 수면용 롱플레이
· 따뜻하고 잔잔한 어쿠스틱 피아노

새 영상: 매주 화·금
문의: [이메일]

"아이의 밤과 부모의 마음을 함께 돌보는 음악을 만듭니다.
잠시 멈추고, 깊은 숨을 쉬어가세요."

Cozy piano for babies and parents. New videos every Tue & Fri.
```

---

## D. 숏폼/릴스용 짧은 문안

```
🌙 오늘 밤의 작은 자장가
A little lullaby for tonight.
© 2026 포근피아노 PogunPiano
#자장가 #수면음악 #lullaby #babysleep
```

---

## 참고 메모

- `upload.txt`는 **설명 본문 + 태그 + 해시태그**만 담습니다(제목·타임스탬프 없음).
- 해시태그는 테마별 자동 생성됩니다.
- Salamander Grand Piano는 CC BY 3.0이므로 출처 표기를 유지합니다.
- 원곡(작은별·브람스·슈베르트·플리스)은 퍼블릭 도메인입니다.
- 댓글 유도 문구는 아동용 아님(보호자 대상) 전제입니다.

## 릴리스 첨부 규칙

GitHub 릴리스에는 **영상과 `upload.txt`를 항상 함께** 첨부합니다.

```bash
gh release create <tag> output/<video>.mp4 \
  content/<episode>/upload.txt \
  --title "<title>" --notes "<notes>"
# 또는 기존 릴리스에 추가
gh release upload <tag> content/<episode>/upload.txt --clobber
```

`upload.txt`에는 설명 본문·태그·해시태그만 들어갑니다(제목·타임스탬프 없음).
