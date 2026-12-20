"""가상 규칙에 따른 필수 확인. 감정에 따른 사실 판단 변경을 막는다."""
import re
import config

ACTION_ARTICLES = {"area_outage":"2.1", "wireless_check":"2.2", "line_support":"2.3",
                   "unavailable":"1.3", "unknown":"3.4", "unconfirmed":"2.4"}

def case_id(message):
 match = re.search(r"\bC\d{4}\b", message, re.I)
 return match.group().upper() if match else None

def wants_handoff(message):
 return any(w in message for w in ["상담원 연결", "사람과 상담", "담당자 연결"])

def offline_analysis(message):
 # 구조 시험용 고정 규칙. 실제 LLM 감정 추정 정확도를 평가하는 분류기가 아니다.
 emotion, evidence = "중립", ""
 for name, words in [("분노",["답답", "화가", "지쳐"]),("불안",["불안", "걱정"]),
                     ("슬픔",["속상", "슬퍼"]),("만족",["고마워", "감사"])]:
  for word in words:
   if word in message:
    emotion,evidence=name,word
    break
  if evidence: break
 return {"emotion":emotion,"uncertain":False,"evidence":evidence,"handoff":wants_handoff(message)}

def wired_answer(text):
 text=text.strip()
 if any(w in text for w in ["몰라", "모르", "확인 못", "안 할", "싫"]): return None
 if any(w in text for w in ["정상", "안 끊", "안끊", "무선만"]): return True
 if any(w in text for w in ["끊", "불안정", "안 돼", "안돼"]): return False
 return None

def decide(message, history, service, answers):
 if "error" in history or "error" in service:
  return {"action":"unavailable","needed":False,"question":"","wired_ok":None}
 if "보상" in message:
  return {"action":"unknown","needed":False,"question":"","wired_ok":None}
 if service["outage"]:
  return {"action":"area_outage","needed":False,"question":"","wired_ok":None}
 conflict = any(w in message for w in ["유선도 끊", "유선에서도 끊", "기록과 달리"])
 recheck = history["age_hours"] > 24 or conflict or history.get("wired_ok") is None
 current = history.get("wired_ok")
 if recheck:
  current = next((v for v in reversed([wired_answer(a) for a in answers]) if v is not None), None)
  if current is None and len(answers) < config.MAX_QUESTIONS:
   return {"action":"clarify", "needed":True, "question":"이전 기록과 현재 상태를 구분하려고 합니다. 지금 유선 연결에서도 끊김이 있나요? '유선 정상' 또는 '유선도 끊겨요'로 알려 주세요.","wired_ok":None}
 action = "unconfirmed" if current is None else "wireless_check" if current else "line_support"
 return {"action":action,"needed":False,"question":"","wired_ok":current}

def required_articles(plan):
 return [ACTION_ARTICLES.get(plan["action"],"2.4"),"3.1","3.3"]

def response_plan(message, history, service, plan):
 action=plan["action"]
 statements=[]
 if history and "error" not in history:
  statements.append("기존 기록에서 " + ", ".join(history["completed_steps"]) + " 완료를 확인했습니다.")
 options={
 "area_outage":"현재 지역 장애가 조회되어 추가 재부팅보다 장애 공지와 담당자 문의 절차 확인이 우선입니다. 복구 예정 시각은 확인되지 않았습니다.",
 "wireless_check":"지역 장애는 조회되지 않았고 유선 연결은 정상으로 확인됩니다. 공유기 가까운 위치에서 다른 기기의 무선 연결도 끊기는지 확인해 주세요.",
 "line_support":"지역 장애는 조회되지 않았으며 현재 유선에서도 끊김이 확인됩니다. 기존 점검으로 해결되지 않아 담당자 회선 점검 문의를 권합니다.",
 "unavailable":"조회 가능한 상담 기록이나 상태를 확인할 수 없습니다. 상담번호를 다시 확인하거나 담당자에게 문의해 주세요.",
 "unknown":"보상 금액과 자격은 실습 매뉴얼에서 확인할 수 없습니다. 별도 약관과 담당자 확인이 필요합니다.",
 "unconfirmed":"현재 유선 상태를 확인하지 못했습니다. 원인을 단정하지 않고 담당자 확인을 권합니다."
 }
 statements.append(options[action])
 return " ".join(statements)

def offline_reply(state):
 prefix={"불안":"걱정되실 수 있겠습니다. ","분노":"반복 문의로 불편하셨겠습니다. ",
         "슬픔":"말씀하신 어려움을 확인했습니다. ","만족":"말씀 감사합니다. ","중립":""}[state["emotion"]]
 if state["uncertain"]: prefix=""
 refs=" ".join("[인터넷 매뉴얼 " + a + "]" for a in required_articles(state["plan"]))
 return prefix+state["verified_guidance"]+" "+refs
