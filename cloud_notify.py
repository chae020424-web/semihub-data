"""GitHub Actions 에서 실행하는 카카오톡 알림 (노트북이 꺼져 있어도 알림이 오게 함).
필요한 값은 저장소 Settings → Secrets and variables → Actions 에 넣는다 (코드·로그에는 절대 나오지 않음).
  KAKAO_REST_API_KEY   (필수) 카카오 REST API 키
  KAKAO_REFRESH_TOKEN  (필수) 카카오 리프레시 토큰 (get_kakao_refresh_token.py 로 확인)
  KAKAO_CLIENT_SECRET  (선택) 카카오 앱에서 Client Secret 을 켰을 때만
  SEMIHUB_PROFILE      (선택) export_cloud_profile.py 가 만든 내 관심 조건 JSON (없으면 개인화 알림 없음)
필수 값이 없으면 아무 것도 하지 않고 정상 종료한다.
사용: python cloud_notify.py [--test]"""
from __future__ import annotations
import datetime, json, os, sys, tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATE = BASE / 'cloud_notify_state.json'   # 중복 방지용 기록(공고·기사 id 뿐, 개인정보 없음)
KST = datetime.timezone(datetime.timedelta(hours=9))
WARN_EVERY_DAYS = 7


def _env(name):
    return os.environ.get(name, '').strip()


def _load(name, default):
    try:
        return json.loads((BASE / name).read_text(encoding='utf-8-sig'))
    except Exception:
        return default


def _state():
    try:
        d = json.loads(STATE.read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def run(test=False, today=None, post_override=None):
    import kakao_notify as kn
    key, rt = _env('KAKAO_REST_API_KEY'), _env('KAKAO_REFRESH_TOKEN')
    if not key or not rt:
        print('[cloud_notify] KAKAO_REST_API_KEY / KAKAO_REFRESH_TOKEN 이 없어 건너뜁니다.')
        return 0
    today = today or datetime.datetime.now(KST).date()
    raw = _env('SEMIHUB_PROFILE')
    user = None
    if raw:
        try:
            user = json.loads(raw)
            if not isinstance(user, dict):
                raise ValueError('JSON 객체가 아님')
        except ValueError as e:
            print('[cloud_notify] SEMIHUB_PROFILE 형식 오류 → 개인화 없이 진행합니다:', e)
            user = None
    tmp = Path(tempfile.mkdtemp(prefix='semihub_'))
    cfg_path, tok_path = tmp / 'kakao_config.json', tmp / 'kakao_token.json'
    cfg = {'rest_api_key': key}
    if _env('KAKAO_CLIENT_SECRET'):
        cfg['client_secret'] = _env('KAKAO_CLIENT_SECRET')
    cfg_path.write_text(json.dumps(cfg), encoding='utf-8')
    tok_path.write_text(json.dumps({'refresh_token': rt}), encoding='utf-8')
    captured = {}
    base_post = post_override or kn._post

    def post(url, data, headers=None, timeout=15):
        r = base_post(url, data, headers=headers, timeout=timeout)
        if url == kn.TOKEN_URL and isinstance(r, dict):
            captured.update(r)
        return r

    def sender(text, link=None):
        kn.send(text, link, post=post, config_path=cfg_path, token_path=tok_path)

    try:
        if test:
            sender(__import__('kakao_fmt').notice('ok', '클라우드 알림 연결 확인', '노트북이 꺼져 있어도 이 알림이 와요.'))
            print('[cloud_notify] 테스트 알림을 보냈습니다.')
            return 0
        live = _load('live.json', {})
        news = (_load('news_archive.json', []) or []) + (_load('tech-news.json', []) or [])
        res = kn.notify_updates(live.get('jobs', []), live.get('careerWatch'), state_path=STATE, sender=sender,
                                user=user, news=news, today=today, require_filter=True)
        print('[cloud_notify] 보낸 새 공고/변경:', res)
        # 리프레시 토큰이 새로 발급됐다 = 기존 토큰 만료가 한 달 이내 → 재인증 안내(주 1회)
        if captured.get('refresh_token') and captured['refresh_token'] != rt:
            st = _state()
            last = st.get('rtWarn')
            try:
                due = not last or (today - datetime.date.fromisoformat(last)).days >= WARN_EVERY_DAYS
            except ValueError:
                due = True
            if due:
                sender(__import__('kakao_fmt').notice('warn', '카톡 인증이 곧 만료돼요', '자동카톡알림_GitHub설정.md 의 「재인증」을 해 주세요.'))
                st['rtWarn'] = today.isoformat()
                STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8')
        return 0
    except RuntimeError as e:
        msg = str(e)
        print('[cloud_notify] 실패:', msg[:300])
        if 'HTTP 400' in msg or 'HTTP 401' in msg:
            print('[cloud_notify] 카카오 인증이 만료됐거나 값이 틀렸습니다. 리프레시 토큰을 다시 받아 Secret 을 갱신하세요.')
        return 1
    finally:
        for p in (cfg_path, tok_path):
            try:
                p.unlink()
            except OSError:
                pass


if __name__ == '__main__':
    sys.exit(run(test='--test' in sys.argv))
