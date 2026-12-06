"""카톡 알림 문구를 보기 좋게 만드는 공통 도구 (구분선·줄 나눔·D-day·단어 단위 자르기).
카카오 텍스트 메시지는 글자 크기·색을 못 바꾸고 200자 제한이 있어서, 줄 배치와 기호로 모양을 낸다.
이모지가 싫으면 EMOJI = False 로 바꾸면 기호(▪ ━)만 쓴다."""
from __future__ import annotations
import datetime

LIMIT = 190          # 카카오 200자 제한보다 조금 여유 있게
EMOJI = True
RULE = '━' * 10
ICON = {'job': '🆕', 'sched': '⏰', 'news': '📰', 'ai': '✨', 'ok': '✅', 'warn': '⚠️', 'page': '🔔'}


def icon(kind):
    return (ICON.get(kind, '') + ' ') if EMOJI and ICON.get(kind) else ''


def head(kind, title):
    """구분선 사이에 제목을 끼운 3줄 머리말."""
    return '\n'.join([RULE, icon(kind) + title, RULE])


def notice(kind, title, body=''):
    return head(kind, title) + ('\n' + body if body else '')


def clip(s, n):
    """공백 정리 후 n자 안으로, 가능하면 단어 경계에서 자르고 …을 붙인다."""
    s = ' '.join(str(s if s is not None else '').split())
    if len(s) <= n:
        return s
    cut = s[:n - 1]
    sp = cut.rfind(' ')
    if sp >= n * 0.55:
        cut = cut[:sp]
    return cut.rstrip(' ,.·-~/([') + '…'


def _date(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def deadline_text(j, today=None):
    """'마감 12/20 · D-14' / '오늘 마감' / '상시 채용' / ''."""
    today = today or datetime.date.today()
    raw = j.get('deadline')
    d = _date(raw) if raw else None
    if d:
        left = (d - today).days
        if left < 0:
            return '마감 %02d/%02d' % (d.month, d.day)
        if left == 0:
            return '오늘 마감'
        return '마감 %02d/%02d · D-%d' % (d.month, d.day, left)
    if j.get('rolling') or str(raw or '').strip() in ('상시', '상시채용'):
        return '상시 채용'
    return clip(raw, 12) if raw else ''


def job_block(j, today=None):
    lines = ['▪ ' + clip(j.get('company') or '회사 미표시', 16)]
    lv = str(j.get('level') or '').strip()
    title = clip(j.get('title'), 22)
    lines.append('  ' + title + (' (%s)' % lv if lv and len(lv) <= 6 and lv not in title else ''))
    dl = deadline_text(j, today)
    if dl:
        lines.append('  ' + dl)
    return lines


def fit(header, blocks, more='외 {n}건 · 앱에서 확인', limit=LIMIT, gap=True, reserve=0):
    """머리말 + 블록들을 limit 자 안에 넣는다. 못 넣은 건수는 more 로 알린다. 반환 (문구, 넣은 개수)."""
    out, shown, total = [header], 0, len(blocks)
    for b in blocks:
        add = (([''] if gap and shown else []) + list(b))
        left_after = total - shown - 1
        tail = len(more.format(n=left_after)) + 1 if (more and left_after > 0) else 0
        if len('\n'.join(out + add)) + tail + reserve > limit:
            break
        out.extend(add)
        shown += 1
    if more and shown < total:
        out.append(more.format(n=total - shown))
    return '\n'.join(out), shown
