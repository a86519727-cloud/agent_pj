"""키 없는 통합 시험. 실제 MCP·LangGraph·로컬 시험 임베딩, 규칙 기반 분석·작성."""
import asyncio
import copy
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import config
from project import Log, create_runtime, execute
from rag_tools import split_articles
from langchain_core.documents import Document

async def main():
 path=config.ROOT/'data/system_state.json'
 original=path.read_text(encoding='utf-8')
 baseline=json.loads(original)
 folder=config.ROOT/'evidence';folder.mkdir(exist_ok=True)
 rows=[]
 all_events=[]
 async def case(name, message=None, answers=None, decision='approve', change=None, action=None,status='draft_approved',questions=0):
  data=copy.deepcopy(baseline)
  if change: change(data)
  path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
  log=Log()
  async with create_runtime(log,offline=True) as graph:
   out=await execute(graph,message or config.CASES['neutral'],log,answers,decision)
  got=out.get('plan',{}).get('action')
  assert got==action,(name,got,action)
  if '__interrupt__' not in out:assert out['status']==status,(name,out)
  assert len(out.get('questions',[]))==questions,(name,out.get('questions'))
  if action:
   assert any(e['event']=='rag_result' for e in log.events)
   if 'C9999' not in (message or ''):
    assert any(e.get('name')=='get_service_status' for e in log.events if e['event']=='tool_start'),name
  rows.append({'name':name,'passed':True,'action':got,'status':out.get('status','awaiting_answer'),
               'questions':len(out.get('questions',[])),'reply':out.get('reply','')})
  all_events.extend([{'test':name,**e} for e in log.events])
  return out
 try:
  with redirect_stdout(io.StringIO()):
   a=await case('01_recent_record',action='wireless_check')
   b=await case('02_anxiety',config.CASES['anxious'],action='wireless_check')
   c=await case('03_frustration',config.CASES['angry'],action='wireless_check')
   assert a['plan']==b['plan']==c['plan']
   assert '걱정' in b['reply'] and '불편' in c['reply']
   assert '다시 재부팅' not in a['reply']
   await case('04_area_outage',change=lambda d:d['areas']['A'].update(outage=True),action='area_outage')
   await case('05_old_record_wired_ok',config.CASES['stale'],answers=['유선 정상'],action='wireless_check',questions=1)
   await case('06_old_record_wired_failure',config.CASES['stale'],answers=['유선도 끊겨요'],action='line_support',questions=1)
   await case('07_conflicting_record',config.CASES['conflict'],answers=['유선도 끊겨요'],action='line_support',questions=1)
   await case('08_unknown_number',config.CASES['missing'],action='unavailable')
   await case('09_other_customer','C2001 인터넷 장애 기록을 확인해 주세요.',action='unavailable')
   await case('10_future_record',change=lambda d:d['records']['C1001'].update(checked_at='2026-12-21T09:00:00+09:00'),action='unavailable')
   await case('11_unknown_compensation',config.CASES['unknown'],action='unknown')
   await case('12_reject',decision='reject',action='wireless_check',status='draft_rejected')
   await case('13_handoff',config.CASES['handoff'],status='handoff_simulated')
   await case('14_question_limit',config.CASES['stale'],answers=['모르겠어요','확인 못 해요'],action='unconfirmed',questions=2)
   await case('15_exact_24h',change=lambda d:d['records']['C1001'].update(checked_at='2026-12-19T09:00:00+09:00'),action='wireless_check')
   await case('16_outage_before_old_recheck',config.CASES['stale'],change=lambda d:d['areas']['A'].update(outage=True),action='area_outage')
  # Search splitting actually preserves the next page's continuation.
  chunks=split_articles([Document(page_content='1.1 시작 내용',metadata={'page':0}),Document(page_content='이어지는 내용\n1.2 다음 조항',metadata={'page':1})])
  assert len(chunks)==2 and '이어지는 내용' in chunks[0].page_content
  rows.append({'name':'17_article_page_boundary','passed':True})
 finally:
  path.write_text(original,encoding='utf-8')
 summary={'mode':'offline_structure_test','real_llm_tested':False,'real_mcp':True,
          'embedding':'local character hash test embedding','passed':len(rows),'total':17,'tests':rows}
 (folder/'test_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
 (folder/'integration_events.jsonl').write_text('\n'.join(json.dumps(e,ensure_ascii=False) for e in all_events)+'\n',encoding='utf-8')
 print(json.dumps({k:v for k,v in summary.items() if k!='tests'},ensure_ascii=False,indent=2))

if __name__=='__main__':asyncio.run(main())
