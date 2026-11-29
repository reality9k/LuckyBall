"""lotto.json에 없는 최신 회차를 동행복권에서 받아 이어 붙인다. (표준 라이브러리만 사용)

형식: [[회차, "YYYY-MM-DD", n1..n6, 보너스], ...] 회차 오름차순
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do?"
FILE = Path(__file__).with_name("lotto.json")


def fetch_after(cursor):
    # latest는 커서 '다음' 10회를 준다. 커서 0은 빈 목록이라 처음엔 center로 1~10회를 받는다.
    q = f"srchDir=latest&srchCursorLtEpsd={cursor}" if cursor else "srchDir=center&srchLtEpsd=1"
    req = urllib.request.Request(BASE + q, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        body = json.load(r)
    # 차단/점검 시 다른 응답이 오면 '새 회차 없음'으로 넘어가지 않고 실패시킨다
    items = (body.get("data") or {}).get("list")
    if not isinstance(items, list):
        raise RuntimeError(f"예상과 다른 응답: {str(body)[:200]}")
    rows = []
    for x in items:
        d = x["ltRflYmd"]
        rows.append([x["ltEpsd"], f"{d[:4]}-{d[4:6]}-{d[6:]}",
                     *sorted(x[f"tm{i}WnNo"] for i in range(1, 7)), x["bnsWnNo"]])
    return rows


def validate(draws):
    assert draws, "받은 데이터가 없음"
    for i, d in enumerate(draws, 1):
        assert d[0] == i, f"회차 누락/중복: {i}번째 자리에 {d[0]}회"
        nums = d[2:9]
        assert len(set(nums)) == 7 and all(1 <= n <= 45 for n in nums), f"{d[0]}회 번호 이상: {nums}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    draws = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else []
    known = {d[0] for d in draws}
    cursor = draws[-1][0] if draws else 0
    while True:
        new = [r for r in fetch_after(cursor) if r[0] not in known]
        if not new:
            break
        draws += new
        known.update(r[0] for r in new)
        cursor = max(known)
        time.sleep(0.3)  # 사이트에 부담 주지 않게
    draws.sort(key=lambda d: d[0])
    validate(draws)
    # 한 줄에 한 회차: 매주 git diff가 한 줄만 바뀌게
    FILE.write_text("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False) for d in draws) + "\n]\n",
                    encoding="utf-8")
    print(f"총 {len(draws)}회, 최신 {draws[-1][0]}회 ({draws[-1][1]})")


if __name__ == "__main__":
    main()
