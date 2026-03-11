# voice-summary

Claude Code 응답을 자연스러운 AI 음성으로 요약해주는 Stop hook 플러그인.

[Supertonic](https://github.com/supertone-inc/supertonic) TTS 엔진을 사용하여 로컬에서 실행되며, 클라우드 API가 필요하지 않습니다.

## 기능

- Claude 응답을 Haiku로 3~10단어 요약 후 음성 출력
- 한국어/영어 자동 감지
- 10가지 자연스러운 AI 음성 (기본: Jessica)
- Supertonic 실패 시 macOS `say` 자동 fallback
- config.json으로 음성/속도 변경 가능

## 설치

```bash
# Claude Code 플러그인으로 설치
claude plugin add <github-url>
```

또는 수동 설치:

```bash
git clone <repo-url> ~/.claude/plugins/voice-summary
cd ~/.claude/plugins/voice-summary
bash scripts/setup.sh
```

## 음성 변경

`scripts/config.json`을 수정하세요:

```json
{
  "voice": "F3",
  "speed": 1.05
}
```

| Voice ID | 이름 | 성별 |
|----------|------|------|
| M1 | Alex | 남 |
| M2 | James | 남 |
| M3 | Robert | 남 |
| M4 | Sam | 남 |
| M5 | Daniel | 남 |
| F1 | Sarah | 여 |
| F2 | Lily | 여 |
| **F3** | **Jessica** (기본) | 여 |
| F4 | Olivia | 여 |
| F5 | Emily | 여 |

[Supertonic 데모](https://huggingface.co/spaces/Supertone/supertonic-2)에서 음성을 미리 들어볼 수 있습니다.

## 요구사항

- macOS (afplay 사용)
- Python 3.10+
- Claude Code + Claude Agent SDK

## 로그

문제 발생 시 로그 확인:

```bash
tail -f /tmp/voice-summary.log
```

## 라이선스

MIT

Supertonic 모델은 [OpenRAIL 라이선스](https://huggingface.co/Supertone/supertonic-2)를 따릅니다.
