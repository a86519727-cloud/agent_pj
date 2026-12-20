"""실제 MCP 전송으로 가상 JSON 데이터를 읽는다. 통신사 시스템에는 연결하지 않는다."""
import json
from datetime import datetime
from pathlib import Path
from fastmcp import FastMCP
mcp = FastMCP("internet-reconsult")
DATA = Path(__file__).resolve().parent / "data/system_state.json"

def lookup(case_id):
 data = json.loads(DATA.read_text(encoding="utf-8"))
 key = case_id.strip().upper()
 record = data["records"].get(key)
 if not record or record["customer_id"] != data["session_customer"]:
  return {"error":"조회 가능한 상담 기록 없음", "case_id":key}
 age = (datetime.fromisoformat(data["as_of"]) - datetime.fromisoformat(record["checked_at"])).total_seconds()/3600
 if age < 0:
  return {"error":"기록 시각이 기준 시각보다 미래임", "case_id":key}
 return {"case_id":key, **record,"as_of":data["as_of"],"age_hours":round(age,2)}

@mcp.tool
def get_case_history(case_id: str) -> dict:
 """상담번호로 이전 점검 내용·수행 시각·유선 상태를 조회한다. 없는 번호와 타인 기록은 반환하지 않는다."""
 return lookup(case_id)

@mcp.tool
def get_service_status(case_id: str) -> dict:
 """상담번호에 연결된 지역의 가상 장애 상태와 갱신 시각을 조회한다. 실제 회선 측정은 하지 않는다."""
 record = lookup(case_id)
 if "error" in record:
  return record
 data = json.loads(DATA.read_text(encoding="utf-8"))
 status = data["areas"].get(record["area"])
 return {"case_id":record["case_id"],"area":record["area"], **status} if status else {"error":"지역 상태 조회 실패"}

if __name__ == "__main__":
 mcp.run(show_banner=False)
