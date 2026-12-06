"""내 관심 조건을 GitHub Secret(SEMIHUB_PROFILE)에 붙여넣을 JSON 으로 뽑는다. (노트북에서 실행)
사용: python export_cloud_profile.py            → 관심 직무·기업·키워드만 (공고·뉴스 알림용)
      python export_cloud_profile.py --schedule → 지원 마감·전형·대학원 일정(D-3, D-1 알림)도 포함
AI 요약을 쓰는 경우 'AI 전송 동의'를 켠 때에만 기술·경험 제목을 포함한다. 자소서·노트·점수 등은 절대 포함하지 않는다."""
from __future__ import annotations
import json, sys
import user_store

PROFILE_KEYS = ('level', 'roles', 'companies', 'keywords', 'aiDigest', 'aiConsent')


def build(user, schedule=False):
    user = user or {}
    pf = user.get('profile') or {}
    out = {'profile': {k: pf[k] for k in PROFILE_KEYS if k in pf}}
    if pf.get('aiConsent'):
        out['profile']['skills'] = str(pf.get('skills') or '')[:300]
        out['exp'] = [{'title': str(e.get('title') or '')[:80]} for e in (user.get('exp') or [])[:4]]
    if schedule:
        out['apps'] = [{k: a.get(k) for k in ('id', 'company', 'title', 'status', 'deadline')} | {
            'stages': [{k: s.get(k) for k in ('name', 'date', 'result')} for s in (a.get('stages') or [])]}
            for a in (user.get('apps') or [])]
        out['grad'] = [{k: g.get(k) for k in ('id', 'school', 'program', 'deadline', 'interview')} for g in (user.get('grad') or [])]
        out['certs'] = [{k: c.get(k) for k in ('id', 'name', 'date', 'valid')} for c in (user.get('certs') or [])]
    return out


if __name__ == '__main__':
    data = build(user_store.load(), '--schedule' in sys.argv)
    if not data['profile'].get('roles') and not data['profile'].get('companies') and not data['profile'].get('keywords'):
        print('관심 직무·기업·키워드가 비어 있습니다. 앱의 「내 정보 → 프로필」에서 먼저 정하세요.', file=sys.stderr)
        sys.exit(1)
    print(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
