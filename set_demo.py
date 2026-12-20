"""발표용 가상 시스템 상태 변경. 실제 통신사 상태는 바꾸지 않는다."""
import argparse
import json
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument("--outage",choices=["on","off"],required=True)
args=parser.parse_args()
p=Path(__file__).resolve().parent/"data/system_state.json"
data=json.loads(p.read_text(encoding="utf-8"))
data["areas"]["A"]["outage"]=(args.outage=="on")
p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("가상 A지역 장애:",data["areas"]["A"]["outage"])
