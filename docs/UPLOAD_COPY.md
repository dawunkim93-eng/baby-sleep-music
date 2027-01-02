# 업로드 문안 — YouTube 설명 템플릿

브랜드: **포근피아노 PogunPiano** · 핸들 `@pogunpiano`
(핸들은 2027-01-16경 변경 예정, 그 전까지는 `@lullabymoon`)  
톤: 차분·미니멀 / 대상: 아이와 보호자 / 업로드: 매주 화·금

> 원칙: 참고 채널의 문장을 그대로 쓰지 않고, 구조만 참고해 우리 어조로 새로 씁니다.
> (테마: 놀이 → 수면, 어조: 귀여움 → 차분)

---

## A. 메들리(편곡 모음) 설명

```
🌙 잠드는 밤을 위한 포근한 피아노입니다.
아이와 부모님이 함께 쉬어가는 조용한 음악이에요.
Gentle piano lullabies for a calm, restful night.

[한국어]
잠들기 어려운 밤, 작은 소리로 재생해 두세요.
직접 편곡한 자장가와 창작곡을 차분하게 이어 담았습니다.
새 영상은 매주 화·금 업로드됩니다.

⏱ 타임스탬프
00:00 작은 별
01:31 창작 자장가 1
03:10 브람스 자장가
04:43 창작 자장가 2
06:19 슈베르트 자장가
07:38 창작 자장가 3
09:11 플리스 자장가
11:01 창작 자장가 4
(약 12:34부터 같은 순서로 반복)

[English]
A quiet piano long-play for bedtime. Play it softly and let the night settle.
Hand-arranged public-domain lullabies and original pieces.
New videos every Tue & Fri.

📌 원곡은 퍼블릭 도메인 자장가이며, 편곡·연주·녹음은 포근피아노의 창작물입니다.
Source melodies are public domain; arrangements and recordings are our own.

🎹 Piano: Salamander Grand Piano (Yamaha C5) by Alexander Holm, CC BY 3.0
rendered with sfizz.

© 2026 포근피아노 PogunPiano. All rights reserved.
모든 편곡·연주·녹음의 저작권은 포근피아노에 있습니다.
무단 복제·재업로드를 금합니다. / Unauthorized reuse is not permitted.

#아기수면음악 #자장가 #수면피아노 #태교음악 #통잠
#babysleep #lullaby #sleepmusic #piano #calmmusic #deepsleep
#nightroutine #soothing #relax #ambient #parenting
```

---

## B. 창작곡(오리지널) 설명

```
🌙 오늘 밤을 위한 작은 자장가.
템플릿 선율에서 출발해 새로 지은 포근한 피아노입니다.
A little original lullaby for tonight.

[한국어]
직접 작곡한 창작 자장가입니다. 아이의 호흡에 맞춰 천천히 흘러갑니다.
새 영상은 매주 화·금 업로드됩니다.

[English]
An original lullaby, composed and recorded by PogunPiano.
New videos every Tue & Fri.

🎹 Piano: Salamander Grand Piano (Yamaha C5) by Alexander Holm, CC BY 3.0
rendered with sfizz.

© 2026 포근피아노 PogunPiano. All rights reserved.
모든 작곡·연주·녹음의 저작권은 포근피아노에 있습니다.
무단 복제·재업로드를 금합니다. / Unauthorized reuse is not permitted.

#아기자장가 #창작자장가 #수면음악 #피아노자장가
#originallullaby #babysleep #lullaby #piano #sleepmusic #calm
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

- 아동용 설정 시 댓글이 비활성화되므로, 일정·안내는 설명란에 넣습니다.
- 타임스탬프는 실제 메들리 렌더 기준으로 확인 후 확정합니다.
- Salamander Grand Piano는 CC BY 3.0이므로 출처 표기를 유지합니다.
- 원곡(작은별·브람스·슈베르트·플리스)은 퍼블릭 도메인입니다.

## 릴리스 첨부 규칙

GitHub 릴리스에는 **영상과 `upload.txt`를 항상 함께** 첨부합니다.

```bash
gh release create <tag> output/<video>.mp4 \
  content/<episode>/upload.txt \
  --title "<title>" --notes "<notes>"
# 또는 기존 릴리스에 추가
gh release upload <tag> content/<episode>/upload.txt --clobber
```

`upload.txt`에는 `[제목] / [설명] / [태그] / [해시태그]` 섹션이 들어갑니다.
타임스탬프는 해당 영상의 실제 트랙 길이로 계산해 갱신합니다.

