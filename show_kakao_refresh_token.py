"""노트북에 저장된 카카오 리프레시 토큰을 화면에만 보여 준다 (GitHub Secret 에 붙여넣기용).
주의: 이 값은 비밀번호와 같습니다. 채팅·메일·화면 공유에 올리지 말고, GitHub Secret 칸에만 붙여넣으세요."""
import json, sys
from pathlib import Path
B = Path(__file__).resolve().parent
try:
    t = json.loads((B / 'kakao_token.json').read_text(encoding='utf-8-sig'))
    c = json.loads((B / 'kakao_config.json').read_text(encoding='utf-8-sig'))
except Exception as e:
    print('kakao_token.json / kakao_config.json 을 읽지 못했습니다. 먼저 카톡 연결(setup_kakao_windows.bat)을 하세요.', e); sys.exit(1)
print('KAKAO_REST_API_KEY   =', c.get('rest_api_key', ''))
print('KAKAO_REFRESH_TOKEN  =', t.get('refresh_token', ''))
if c.get('client_secret'):
    print('KAKAO_CLIENT_SECRET  =', c['client_secret'])
