"""촬영 전 환경 확인. API 키·인증 토큰 값은 출력하지 않는다."""
import os
import platform
import sys
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
from dotenv import load_dotenv
root=Path(__file__).resolve().parent
load_dotenv(root/'.env')
print('실행 폴더:',root)
print('운영체제:',platform.platform())
print('Python:',sys.version.split()[0])
missing=[]
for name in ['langchain','langchain-core','langgraph','fastmcp','langchain-google-genai']:
 try:print(name,version(name))
 except PackageNotFoundError:missing.append(name)
print('.env 파일:', '있음' if (root/'.env').exists() else '없음')
print('Vertex 모드:',os.getenv('GOOGLE_GENAI_USE_VERTEXAI','미설정'))
project=os.getenv('GOOGLE_CLOUD_PROJECT','')
print('프로젝트 설정:', '입력 필요' if not project or project=='YOUR_PROJECT_ID' else '있음')
print('지역:',os.getenv('GOOGLE_CLOUD_LOCATION','미설정'))
print('생성 모델:',os.getenv('GEMINI_MODEL','gemini-3.8-flash'))
print('임베딩 모델:',os.getenv('GEMINI_EMBED_MODEL','gemini-embedding-001'))
try:
 from langchain.mcp import MCPAdapter
 from fastmcp import FastMCP
 print('MCP 관련 import: 성공')
except ImportError as exc:print('MCP 관련 import 실패:',type(exc).__name__)
if os.getenv('GOOGLE_GENAI_USE_VERTEXAI','').lower()=='true':
 try:
  import google.auth
  credentials,adc_project=google.auth.default()
  print('ADC 인증 정보: 발견 (API 호출 성공은 별도 확인 필요)')
 except Exception as exc:print('ADC 인증 정보 확인:',type(exc).__name__)
print('누락 패키지:',', '.join(missing) or '없음')
print('이 점검은 실제 Gemini 요청을 보내지 않습니다.')
