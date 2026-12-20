"""수업 ch9_starter 기반 인터넷 장애 재상담. --offline은 구조 시험 전용."""
import argparse
import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4
from typing import Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain.tools import tool
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, END, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel
import config
import workflow as wf
from rag_tools import retrieve, build_store

class State(TypedDict, total=False):
 message: str
 emotion: str
 uncertain: bool
 emotion_evidence: str
 style: str
 handoff: bool
 history: dict
 service: dict
 answers: list[str]
 questions: list[str]
 plan: dict
 facts: list[dict]
 verified_guidance: str
 reply: str
 status: str

class Log(AsyncCallbackHandler):
    """모델의 설명이 아닌 실행 이벤트 기록. 모의/실제 호출은 첫 이벤트로 구분."""
    def __init__(self, path=None):
        self.path = path
        self.events = []
        self.started = {}

    def emit(self, event, **fields):
        row = {"event": event, **fields}
        self.events.append(row)
        shown = dict(row)
        if event == "rag_result": shown = {k:row[k] for k in ("event","mode","articles")}
        if event == "research": shown = {"event":event,"plan":fields["plan"]}
        if event == "tool_end": shown["result"] = str(fields.get("result",""))[:160]
        print(json.dumps(shown, ensure_ascii=False, default=str))
        if self.path:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    async def on_tool_start(self, serialized, input_str, *, run_id, **kwargs):
        self.started[str(run_id)] = perf_counter()
        self.emit("tool_start", call_id=str(run_id), name=(serialized or {}).get("name"), arguments=input_str)

    async def on_tool_end(self, output, *, run_id, **kwargs):
        started = self.started.pop(str(run_id), perf_counter())
        content = getattr(output, "content", output)
        self.emit("tool_end", call_id=str(run_id), seconds=round(perf_counter()-started, 3), result=str(content))

    async def on_tool_error(self, error, *, run_id, **kwargs):
        self.started.pop(str(run_id), None)
        # 오류 전체에 비밀정보가 포함될 수 있으므로 타입만 기록.
        self.emit("tool_error", call_id=str(run_id), error_type=type(error).__name__)


def decode_tool(value):
 """MCP 구조화 값 또는 LangChain 콘텐츠를 사전으로 복원한다."""
 if isinstance(value, dict):
  if "case_id" in value or "error" in value: return value
  if "structuredContent" in value: return decode_tool(value["structuredContent"])
  if "content" in value: return decode_tool(value["content"])
 if hasattr(value, "content"): return decode_tool(value.content)
 if isinstance(value,list):
  for item in value:
   text = item.get("text") if isinstance(item,dict) else getattr(item,"text",None)
   if text:
    try: return json.loads(text)
    except (ValueError,TypeError): pass
 if isinstance(value,str): return json.loads(value)
 raise ValueError("MCP 조회 결과 형식을 확인할 수 없음")

def build_graph(analyzer, investigate, writer, log):
 async def analyze(s):
  data=await analyzer(s["message"])
  emotion=data["emotion"]
  if emotion not in config.STYLE_RULES: raise ValueError("지원하지 않는 감정")
  style=config.UNCERTAIN_STYLE if data["uncertain"] else config.STYLE_RULES[emotion]
  values={"emotion":emotion,"uncertain":data["uncertain"],"emotion_evidence":data["evidence"],
          "handoff":bool(data["handoff"]) or wf.wants_handoff(s["message"]),"style":style}
  log.emit("analysis",**values)
  return values
 async def research(s):
  result=await investigate(s)
  log.emit("research",history=result["history"],service=result["service"],plan=result["plan"],facts=result["facts"])
  return result
 async def clarify(s):
  question=s["plan"]["question"]
  answer=interrupt({"kind":"clarification","question":question})
  if not isinstance(answer,str): raise ValueError("확인 답변은 문자열이어야 함")
  log.emit("clarification_answer",question=question,answer=answer)
  return {"answers":s.get("answers",[])+[answer],"questions":s.get("questions",[])+[question]}
 async def write(s):
  reply=await writer(s)
  log.emit("write",style=s["style"],reply=reply)
  return {"reply":reply}
 async def approve(s):
  value=interrupt({"kind":"approval","draft":s["reply"],"notice":"안내문 승인. 실제 접수·발송 없음"})
  if value not in ["approve","reject"]: raise ValueError("승인값 오류")
  log.emit("approval",decision=value)
  return {"status":"draft_approved" if value=="approve" else "draft_rejected"}
 async def handoff(s):
  log.emit("handoff",simulation=True)
  return {"reply":"담당자 상담이 필요한 상태입니다. 이 프로그램은 실제 상담원 연결·통보를 하지 않습니다.","status":"handoff_simulated"}
 b=StateGraph(State)
 for name,fn in [("analyze",analyze),("research",research),("clarify",clarify),("write",write),("approve",approve),("handoff",handoff)]:
  b.add_node(name,fn)
 b.add_edge(START,"analyze")
 b.add_conditional_edges("analyze",lambda s:"handoff" if s["handoff"] else "research")
 b.add_conditional_edges("research",lambda s:"clarify" if s["plan"]["needed"] else "write")
 b.add_edge("clarify","research")
 b.add_edge("write","approve")
 b.add_edge("approve",END)
 b.add_edge("handoff",END)
 return b.compile(checkpointer=InMemorySaver())

class Analysis(BaseModel):
 emotion: Literal["분노","불안","슬픔","만족","중립"]
 uncertain: bool
 evidence: str
 handoff: bool

@asynccontextmanager
async def create_runtime(log, offline=False):
 load_dotenv(config.ROOT/".env")
 # .env의 모델 설정을 읽은 후 생성한다.
 model=None if offline else ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL",config.MODEL),temperature=0)
 async def analyzer(message):
  if offline: return wf.offline_analysis(message)
  out=await model.with_structured_output(Analysis).ainvoke(
   "원문에 표현된 감정만 추정하세요. 단서 부족·충돌은 uncertain=true. "
   "handoff는 사용자가 상담원·담당자 연결을 요청할 때만 true. evidence는 원문 인용.\n"+message)
  return out.model_dump()
 # MCP 서버에 현재 Python 실행파일을 명시하여 Windows 가상환경과 맞춘다.
 async with MCPAdapter({"mcpServers":{"internet":{"command":sys.executable,
                        "args":[str(config.ROOT/"mcp_server.py")]}}}) as adapter:
  available={t.name:t for t in await adapter.list_tools()}
  expected={"get_case_history","get_service_status"}
  if not expected.issubset(available): raise ValueError("MCP 도구 누락")
  log.emit("mcp_connected",tools=sorted(expected))
  async def investigate(s):
   cid=wf.case_id(s["message"])
   observed={}
   @tool
   async def get_case_history(case_id: str) -> dict:
    """상담번호로 이전 점검 기록을 실제 MCP 서버에서 조회한다."""
    result=decode_tool(await available["get_case_history"].ainvoke({"case_id":case_id},config={"callbacks":[log]}))
    observed["history"]=result
    return result
   @tool
   async def get_service_status(case_id: str) -> dict:
    """상담번호에 연결된 현재 지역 장애 상태를 실제 MCP 서버에서 조회한다."""
    result=decode_tool(await available["get_service_status"].ainvoke({"case_id":case_id},config={"callbacks":[log]}))
    observed["service"]=result
    return result
   async def ask(agent,text):
    result=await agent.ainvoke({"messages":[{"role":"user","content":text}]},
                              config={"callbacks":[log],"recursion_limit":config.AGENT_LIMIT})
    return result["messages"][-1].text
   if not cid:
    observed={"history":{"error":"상담번호 필요"},"service":{"error":"상담번호 필요"}}
   elif offline:
    await get_case_history.ainvoke({"case_id":cid})
    await get_service_status.ainvoke({"case_id":cid})
   else:
    system_agent=create_agent(model,tools=[get_case_history,get_service_status],
      system_prompt="시스템 조회 담당입니다. 전달된 상담번호로 두 조회 도구를 모두 호출하고 조회값만 보고하세요. 접수하지 마세요.")
    await ask(system_agent,"상담번호 "+cid+"의 기록과 현재 상태를 각각 조회하세요.")
    if set(observed)!={"history","service"}: raise RuntimeError("필수 MCP 조회 미실행. 성공으로 처리하지 않음")
   # 번호가 바뀐 도구 호출로 다른 사례의 결과가 섞이지 않도록 확인한다.
   if cid and any(v.get("case_id")!=cid for v in observed.values()):
    raise RuntimeError("MCP 조회 번호가 원문과 다름")
   plan=wf.decide(s["message"],observed["history"],observed["service"],s.get("answers",[]))
   facts=[]
   required=wf.required_articles(plan)
   query="인터넷 장애 재상담 이전 점검 유선 무선 확인 담당자 승인 " + " ".join(required)
   @tool
   def search_policy(query: str) -> str:
    """인터넷 재상담 절차를 벡터 검색하고 현재 판단에 필수인 조항을 함께 조회한다."""
    # 일반 유사도 상위 문서와 필수 조항을 합쳐 검색 누락을 줄인다.
    found=retrieve(query,offline)
    all_docs=build_store(offline).similarity_search(query,k=100)
    for doc in all_docs:
     if doc.metadata["article"] in required and not any(x["article"]==doc.metadata["article"] for x in found):
      found.append({"article":doc.metadata["article"],"source":config.DOC_FILE.name,"text":doc.page_content})
    facts[:]=found
    log.emit("rag_result",mode="local_test_embedding" if offline else "gemini_embedding",articles=[x["article"] for x in found],results=found)
    return json.dumps(found,ensure_ascii=False)
   if offline:
    await search_policy.ainvoke({"query":query},config={"callbacks":[log]})
   else:
    policy_agent=create_agent(model,tools=[search_policy],system_prompt="문서 검색 담당입니다. 반드시 search_policy를 호출하고 검색된 조항과 출처만 보고하세요.")
    await ask(policy_agent,query)
   if not facts or not set(required).issubset({f["article"] for f in facts}):
    raise RuntimeError("필수 문서 조항 검색 실패. 근거 없는 안내를 중단함")
   result={**observed,"plan":plan,"facts":facts}
   if not plan["needed"]:
    result["verified_guidance"]=wf.response_plan(s["message"],observed["history"],observed["service"],plan)
   return result
  async def writer(s):
   if offline: return wf.offline_reply(s)
   agent=create_agent(model,tools=[],system_prompt=(
    "안내문 작성 담당입니다. 검증된 안내의 사실과 다음 조치를 유지하고 응대 지침에 따라 6문장 이내로 작성하세요. "
    "감정 때문에 규정이나 장애 상태를 바꾸지 마세요. 원인·복구 시각·보상·접수를 지어내지 마세요. "
    "문서 출처는 [인터넷 매뉴얼 조항번호]로 표시하세요."))
   prompt=json.dumps({"user":s["message"],"verified_guidance":s["verified_guidance"],"facts":s["facts"],
                      "style":s["style"],"emotion":s["emotion"],"uncertain":s["uncertain"]},ensure_ascii=False)
   out=await agent.ainvoke({"messages":[{"role":"user","content":prompt}]},config={"callbacks":[log],"recursion_limit":config.AGENT_LIMIT})
   return out["messages"][-1].text
  yield build_graph(analyzer,investigate,writer,log)

async def execute(graph,message,log,answers=None,decision="approve",interactive=False):
 cfg={"configurable":{"thread_id":uuid4().hex},"recursion_limit":config.GRAPH_LIMIT}
 out=await graph.ainvoke({"message":message,"answers":[],"questions":[]},cfg)
 inputs=iter(answers or [])
 while "__interrupt__" in out:
  payload=out["__interrupt__"][0].value
  if payload["kind"]=="clarification":
   log.emit("clarification_question",question=payload["question"])
   if interactive: value=input(payload["question"]+"\n> ")
   else:
    value=next(inputs,None)
    if value is None:
     log.emit("finish",status="awaiting_answer_memory_only")
     return out
  else:
   log.emit("approval_wait",draft=payload["draft"])
   if interactive:
    value=input("안내문 승인 approve / 거절 reject > ").strip()
    while value not in ["approve","reject"]: value=input("approve 또는 reject > ").strip()
    log.emit("approval_input",source="terminal_input",decision=value)
   else:
    if decision=="pause": return out
    value=decision
    log.emit("approval_input",source="command_line_simulation",decision=value)
  out=await graph.ainvoke(Command(resume=value),cfg)
 log.emit("finish",status=out["status"],reply=out["reply"],action=out.get("plan",{}).get("action"))
 return out

async def run(args):
 run_id=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")+"_"+uuid4().hex[:6]
 folder=config.ROOT/"results";folder.mkdir(exist_ok=True)
 log=Log(folder/(run_id+".jsonl"))
 message=args.message or config.CASES[args.case]
 log.emit("start",mode="offline_structure_test" if args.offline else "real_api",message=message)
 async with create_runtime(log,args.offline) as graph:
  await execute(graph,message,log,args.answer,args.decision,args.interactive)

if __name__=="__main__":
 parser=argparse.ArgumentParser()
 parser.add_argument("--case",choices=list(config.CASES),default="neutral")
 parser.add_argument("--message")
 parser.add_argument("--offline",action="store_true",help="구조 시험용. 실제 AI 감정·응답 품질 평가가 아님")
 parser.add_argument("--interactive",action="store_true")
 parser.add_argument("--answer",action="append",default=[])
 parser.add_argument("--decision",choices=["approve","reject","pause"],default="approve")
 asyncio.run(run(parser.parse_args()))
