"""기말 데모 촬영용. 실제 API만 사용한다. 가상 시스템 상태는 종료 시 복원한다."""
import asyncio
import json
import os
from datetime import datetime,timezone
from uuid import uuid4
import config
from project import Log,create_runtime,execute

async def main():
 data_path=config.ROOT/'data/system_state.json'
 original=data_path.read_text(encoding='utf-8')
 data=json.loads(original)
 folder=config.ROOT/'results';folder.mkdir(exist_ok=True)
 run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'_'+uuid4().hex[:6]
 log=Log(folder/('recording_'+run_id+'.jsonl'))
 print('기말 데모: 실제 Gemini + 실제 RAG + 실제 MCP, 시스템 데이터는 가상')
 print('API 요금이 발생할 수 있습니다. 안내문 승인은 실제 발송·접수가 아닙니다.')
 input('먼저 녹화를 시작한 뒤 Enter를 누르세요. ')
 try:
  async with create_runtime(log,offline=False) as graph:
   log.emit('start',mode='real_api',model=os.getenv('GEMINI_MODEL',config.MODEL),
            embedding_model=os.getenv('GEMINI_EMBED_MODEL',config.EMBED_MODEL))
   scenarios=[('1. 기본 상담: RAG·MCP·답변·승인','neutral',False),
              ('2. 같은 질문, 지역 장애 상태만 변경','neutral',True),
              ('3. 지역 장애 해제 후 같은 질문에 불안 표현만 추가','anxious',False),
              ('4. 오래된 기록: 질문에 유선도 끊겨요 입력','stale',False),
              ('5. 없는 상담번호 예외 처리','missing',False),
              ('6. 상담원 연결 요청: 이관 모사','handoff',False)]
   for title,case,outage in scenarios:
    print('\n'+'='*55+'\n'+title)
    input('이 장면을 실행하려면 Enter: ')
    data['areas']['A']['outage']=outage
    data_path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    message=config.CASES[case]
    log.emit('scenario_start',title=title,case=case,outage=outage,message=message)
    await execute(graph,message,log,interactive=True)
   print('\n데모 종료. 실행 로그:',log.path)
 finally:
  data_path.write_text(original,encoding='utf-8')
  print('가상 시스템 데이터를 실행 전 상태로 복원했습니다.')

if __name__=='__main__':asyncio.run(main())
