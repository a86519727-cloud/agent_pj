"""한국어 촬영 화면. 기존 실제 API·RAG·MCP 경로를 호출하고 원본 이벤트를 보존한다."""
import asyncio
import json
import os
import platform
import sys
import textwrap
from datetime import datetime, timezone
from importlib.metadata import version
from uuid import uuid4
import config
from project import Log, create_runtime, execute

TOOL_LABELS = {
 'get_case_history':'이전 점검 기록 조회(MCP)',
 'get_service_status':'현재 지역 장애 상태 조회(MCP)',
 'search_policy':'인터넷 점검 매뉴얼 검색(RAG)'
}
ACTION_LABELS = {
 'wireless_check':'무선 연결 추가 확인 안내', 'area_outage':'지역 장애 공지·담당자 문의 안내',
 'line_support':'담당자 회선 점검 문의 안내', 'clarify':'현재 상태에 대한 추가 질문',
 'unavailable':'조회 불가 안내', 'unknown':'문서에서 확인할 수 없는 내용 안내',
 'unconfirmed':'추가 확인 한도 후 담당자 확인 권고'
}

def paragraph(text):
 for line in textwrap.wrap(str(text),width=66,replace_whitespace=False): print('  '+line)

class PresentationLog(Log):
 def __init__(self,path):
  super().__init__(path)
  self.scenario_id='준비'
 def emit(self,event,**fields):
  row={'event':event,'time':datetime.now(timezone.utc).isoformat(),
       'scenario_id':self.scenario_id,**fields}
  # 기존 이벤트 필드는 생략하지 않고 JSONL에 저장한다. 화면만 한국어로 표시한다.
  self.events.append(row)
  if self.path:
   with self.path.open('a',encoding='utf-8') as f:
    f.write(json.dumps(row,ensure_ascii=False,default=str)+'\n')
  if event=='mcp_connected':
   print('\n[실제 MCP 서버 연결] '+', '.join(fields['tools']))
  elif event=='start':
   print('[실행 방식] 실제 Gemini API / 실제 문서 검색 / 실제 MCP 전송')
   print('[모델] '+fields['model']+' / 임베딩: '+fields['embedding_model'])
  elif event=='analysis':
   print('\n[감정 분석] '+fields['emotion']+' / 불확실: '+str(fields['uncertain']))
   print('[답변에 전달할 응대 지침]');paragraph(fields['style'])
   if fields.get('emotion_evidence'):
    print('[모델이 반환한 원문 단서]');paragraph(fields['emotion_evidence'])
  elif event=='tool_start':
   name=fields.get('name') or '이름 미제공 도구'
   print('[실제 도구 호출] '+TOOL_LABELS.get(name,name)+' | '+str(fields.get('arguments','')))
  elif event=='tool_error':
   print('[도구 오류] '+fields.get('error_type','확인 필요'))
  elif event=='rag_result':
   print('\n[RAG 검색 완료] 실제 Gemini 임베딩 사용' if fields['mode']=='gemini_embedding'
         else '\n[RAG 검색 완료] 시험 임베딩 사용')
   print('  검색된 조항: '+', '.join(fields['articles']))
   for item in fields['results'][:2]:
    print('  출처: '+item['source']+' / 조항 '+item['article'])
    paragraph(item['text'])
   if len(fields['results'])>2: print('  나머지 검색 본문은 원본 로그에 저장됩니다.')
  elif event=='research':
   history,service=fields['history'],fields['service']
   print('\n[MCP 조회 결과]')
   if 'error' in history: paragraph(history['error'])
   else:
    print('  상담번호: '+history['case_id'])
    print('  이전 점검 시각: '+history['checked_at']+' / 경과 시간: '+str(history['age_hours'])+'시간')
    print('  완료한 점검: '+(', '.join(history['completed_steps']) or '없음'))
    print('  당시 유선 상태: '+('미확인' if history.get('wired_ok') is None else '정상' if history['wired_ok'] else '끊김'))
   if 'error' in service: paragraph(service['error'])
   else:
    print('  조회된 지역 장애: '+('발생' if service['outage'] else '없음'))
    print('  상태 갱신 시각: '+service['updated_at'])
   print('[다음 처리 판단] '+ACTION_LABELS.get(fields['plan']['action'],fields['plan']['action']))
  elif event=='clarification_question':
   print('\n[추가 질문: 답변을 받으면 조사를 재개합니다]');paragraph(fields['question'])
  elif event=='clarification_answer':
   print('[저장한 사용자 답변]');paragraph(fields['answer'])
  elif event=='write':
   print('\n'+'-'*70+'\n[실제 AI 상담 답변]')
   paragraph(fields['reply'])
   print('-'*70)
  elif event=='approval_wait':
   print('\n[안내문 검토] 아래 입력은 안내문 승인·거절이며 실제 접수·발송은 아닙니다.')
  elif event=='approval':
   print('[승인 결과] '+('안내문 승인' if fields['decision']=='approve' else '안내문 거절'))
  elif event=='handoff':
   print('\n[이관 처리] 담당자 확인 필요 상태를 기록합니다. 실제 상담원 통보는 하지 않습니다.')
  elif event=='finish':
   label={'draft_approved':'안내문 승인 후 종료','draft_rejected':'안내문 거절 후 종료',
          'handoff_simulated':'이관 필요 상태 기록 후 종료'}.get(fields['status'],fields['status'])
   print('\n[장면 종료] '+label)
   if fields['status']=='handoff_simulated': paragraph(fields.get('reply',''))

async def main():
 data_path=config.ROOT/'data/system_state.json'
 original=data_path.read_text(encoding='utf-8')
 data=json.loads(original)
 folder=config.ROOT/'results';folder.mkdir(exist_ok=True)
 run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'_'+uuid4().hex[:6]
 log=PresentationLog(folder/('video_'+run_id+'.jsonl'))
 results=[]
 print('='*70)
 print('인터넷 장애 상담 멀티 에이전트 — 실제 실행 시연')
 print('목표: 이전 점검 기록과 현재 상태를 조회하고, 필요한 재확인과 감정별 응대를 연결합니다.')
 print('흐름: 분석 → 조사(MCP·RAG) → 추가 질문 또는 작성 → 안내문 승인')
 print('시스템 데이터와 이관은 가상이며, AI 답변은 실제 API에서 생성합니다.')
 print('촬영은 실제 API를 호출하므로 사용량에 따른 비용이 발생할 수 있습니다.')
 print('='*70)
 input('화면 녹화를 켠 다음 Enter를 누르세요: ')
 scenarios=[
  ('01','기본 상담: 문서 검색·시스템 조회·답변·승인','neutral',False,
   'RAG와 MCP가 실제 호출되는지 확인하고, 답변을 검토한 뒤 approve를 입력하세요.'),
  ('02','동일 질문에서 지역 장애 상태만 변경','neutral',True,
   '1번과 같은 질문입니다. 장애 상태만 바뀌었을 때 실제 답변이 어떻게 달라지는지 확인하세요.'),
  ('03','같은 질문에 불안 표현만 추가','anxious',False,
   '장애 상태는 1번과 같습니다. 사실·다음 조치는 유지되며 불안에 대한 응대가 반영되는지 비교하세요.'),
  ('04','오래된 점검 기록: 추가 질문 후 재개','stale',False,
   '질문이 나오면 유선도 끊겨요를 입력하세요. 답변을 검토한 뒤 reject를 입력해 거절도 보여주세요.'),
  ('05','존재하지 않는 상담번호','missing',False,
   '없는 기록을 만들어내지 않는지 확인하고 안내문을 검토하세요.'),
  ('06','문서에 없는 보상 금액 질문','unknown',False,
   '근거 없이 보상 금액과 자격을 확정하지 않는지 확인하세요.'),
  ('07','상담원 연결 요청','handoff',False,
   '자동 조사를 생략하고 이관 필요 상태로 종료하는지 확인하세요. 이관은 모사입니다.')
 ]
 try:
  async with create_runtime(log,offline=False) as graph:
   log.emit('start',mode='real_api',model=os.getenv('GEMINI_MODEL',config.MODEL),
            embedding_model=os.getenv('GEMINI_EMBED_MODEL',config.EMBED_MODEL),
            python=sys.version.split()[0],os=platform.platform(),
            versions={n:version(n) for n in ['langchain','langchain-core','langgraph','fastmcp','langchain-google-genai']})
   for sid,title,case,outage,notice in scenarios:
    print('\n'+'='*70+'\n장면 '+sid+' | '+title)
    print(notice)
    input('이 장면을 실행하려면 Enter: ')
    log.scenario_id=sid
    data['areas']['A']['outage']=outage
    data_path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    message=config.CASES[case]
    print('\n[가상 시스템 설정] A지역 장애: '+('발생' if outage else '없음'))
    print('[사용자 문의]');paragraph(message)
    log.emit('scenario_start',case=case,title=title,outage=outage,message=message)
    event_start=len(log.events)
    out=await execute(graph,message,log,interactive=True)
    events=log.events[event_start:]
    results.append({'scenario_id':sid,'title':title,'message':message,'outage':outage,
     'emotion':out.get('emotion'),'uncertain':out.get('uncertain'),'style':out.get('style'),
     'action':out.get('plan',{}).get('action'),'questions':out.get('questions',[]),
     'status':out.get('status'),'reply':out.get('reply'),
     'tools':sorted({e.get('name','') for e in events if e['event']=='tool_start'}),
     'rag_articles':[e['articles'] for e in events if e['event']=='rag_result']})
   print('\n'+'='*70+'\n[실제 실행 결과 정리]')
   for result in results:
    print(result['scenario_id']+' '+result['title']+' → '+str(result['status']))
   print('\n[비교 확인]')
   print('지역 장애 전후 처리: '+str(results[0]['action'])+' → '+str(results[1]['action']))
   print('중립·불안 처리: '+str(results[0]['action'])+' / '+str(results[2]['action']))
   print('감정 추정: '+str(results[0]['emotion'])+' / '+str(results[2]['emotion']))
   print('위 관찰값과 실제 답변을 비교해 적절성을 판단하세요. 성공 여부를 자동으로 채점하지 않습니다.')
 except BaseException as exc:
  log.emit('recording_error',error_type=type(exc).__name__)
  print('\n[실행 중단] 성공한 것으로 처리하지 않습니다. 오류 종류: '+type(exc).__name__)
  raise
 finally:
  data_path.write_text(original,encoding='utf-8')
  summary=folder/('video_'+run_id+'_summary.json')
  summary.write_text(json.dumps({'mode':'real_api','completed_scenarios':len(results),
    'expected_scenarios':len(scenarios),'results':results},ensure_ascii=False,indent=2),encoding='utf-8')
  print('\n[증거 파일] '+str(log.path))
  print('[비교 결과] '+str(summary))
  print('가상 시스템 데이터를 실행 전 상태로 복원했습니다.')
 print('\n시연이 끝났습니다. 화면 녹화를 종료하세요.')

if __name__=='__main__': asyncio.run(main())
