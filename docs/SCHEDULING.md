# 스케줄링 (주 2회 자동 생성)

## 동작
- `systemd --user` 타이머가 **화·금 03:00**에 `scripts/generate_episode.py --category auto` 실행
- `--category auto`: 화=수면(180분), 금=놀이(120분)
- `Persistent=true`: 꺼져 있던 동안 놓친 작업은 부팅 후 1회 실행
- 테마는 `state/state.json`의 인덱스로 8주 순환

## 파이프라인
1. 테마/카테고리 결정 (state)
2. 편곡 2곡(키 분산) + 창작 8곡(서로 다른 템플릿) 생성
3. sfizz 렌더 (선택: 패드) + 유사도 QA
4. 메들리(수면 3시간 / 놀이 2시간)
5. 썸네일(디자인 자산) + 영상(0~5분 테마 → 이후 검정+로고)
6. `content/<날짜>_<테마>/`에 upload.txt·meta·thumbnail
7. GitHub 릴리스(영상 + upload.txt), state 갱신, 로그

## 설치
```bash
./scripts/install_scheduler.sh
```
확인:
```bash
systemctl --user list-timers babysleep-gen.timer
journalctl --user -u babysleep-gen.service -n 50
```

## 수동 테스트
```bash
# 짧게(8분) 릴리스 없이
venv/bin/python scripts/generate_episode.py --category sleep --minutes 8 --no-release
# 실제 1회(릴리스 포함)
venv/bin/python scripts/generate_episode.py --category sleep
```

## 파일
```
systemd/babysleep-gen.service
systemd/babysleep-gen.timer
scripts/generate_episode.py
scripts/install_scheduler.sh
state/state.json   # gitignore
logs/episodes.log  # gitignore
```

## 참고
- 렌더는 CPU를 사용하므로 03:00에 `Nice=10`, `IOSchedulingClass=idle`로 실행
- 수면 3시간 영상은 파일이 커 GitHub 릴리스(2GB 제한) 내이지만, 장기 보관은 정리 정책 필요
- 아동용 아님(보호자 대상), 댓글·커뮤니티 활성 전제
