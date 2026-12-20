"""인터넷 장애 재상담: 가상 데이터만 사용한다."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SERVICE = "인터넷 장애 재상담 도우미"
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
DOC_FILE = ROOT / "data/internet_manual.txt"
TOP_K = 4
GRAPH_LIMIT = 35
AGENT_LIMIT = 16
MAX_QUESTIONS = 2
EMOTIONS = ["분노", "불안", "슬픔", "만족", "중립"]
STYLE_RULES = {
 "분노": "반복 문의의 불편을 짧게 인정하고, 이전 점검을 요약한 뒤 다음 단계부터 안내한다.",
 "불안": "걱정 표현을 인정하고, 확인된 사실과 다음 행동을 순서대로 명확히 안내한다.",
 "슬픔": "표현된 어려움을 인정하고 실행 가능한 절차를 차분하게 안내한다.",
 "만족": "감사 표현에 간결하게 응답하고 필요한 다음 절차만 안내한다.",
 "중립": "감정을 지어내지 말고 확인된 사실과 다음 절차부터 간결하게 안내한다."
}
UNCERTAIN_STYLE = "감정을 단정하지 말고 확인된 사실과 다음 행동을 안내한다."
CASES = {
 "neutral": "C1001 인터넷이 계속 끊겨요. 이전 점검을 확인하고 다음 절차를 알려 주세요.",
 "anxious": "C1001 인터넷이 계속 끊겨요. 이전 점검을 확인하고 다음 절차를 알려 주세요. 불안해요.",
 "angry": "C1001 인터넷이 계속 끊겨요. 이전 점검을 확인하고 다음 절차를 알려 주세요. 같은 설명을 반복하기 지쳐요. 너무 답답해요.",
 "stale": "C1002 인터넷이 계속 끊겨요. 이전 점검을 확인해 주세요.",
 "conflict": "C1001 기록과 달리 지금은 유선도 끊겨요. 다음 절차를 알려 주세요.",
 "missing": "C9999 인터넷 장애 기록을 확인해 주세요.",
 "handoff": "C1001 상담원 연결을 원해요.",
 "unknown": "C1001 인터넷 장애 보상금은 얼마인가요?"
}
