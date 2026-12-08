"""가상 장학금 공고에서 학년과 검색어에 맞는 근거 문장을 찾는다."""

import argparse
import sqlite3
from contextlib import closing


# 공고명, 학년 범위, 항목, 본문은 모두 이 예시를 위해 지은 값이다.
NOTICES = [
    (1, "새봄 배움 장학금", 1, 4),
    (2, "새싹 첫학기 장학금", 1, 1),
    (3, "마중 연구 장학금", 3, 4),
]

PASSAGES = [
    (1, "지원 자격", "휴학생은 다음 학기에 복학할 예정인 경우에만 신청할 수 있습니다."),
    (1, "제출 서류", "복학 예정자는 복학 예정 확인서를 함께 제출합니다."),
    (2, "지원 자격", "첫 학기에 재학 중인 학생이 대상이며 휴학생은 신청할 수 없습니다."),
    (3, "제출 서류", "이번 학기 연구 계획서를 제출합니다."),
]


def find_passages(db, grade, keyword):
    # FTS5의 검색 연산자도 검색어의 일부로 처리하고 접두어를 허용한다.
    # 예를 들어 '휴학'은 원문에 있는 '휴학생은'과 일치한다.
    expression = '"' + keyword.replace('"', '""') + '"*'
    return db.execute(
        """
        SELECT notice.title, passage.section, passage.body
        FROM passage JOIN notice ON passage.notice_id = notice.id
        WHERE ? BETWEEN notice.min_grade AND notice.max_grade
          AND passage MATCH ?
        ORDER BY bm25(passage), notice.id, passage.rowid
        """,
        (grade, expression),
    ).fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grade", type=int, choices=range(1, 5), default=4, help="학생의 학년")
    parser.add_argument("--keyword", default="휴학", help="근거 문장에서 찾을 단어")
    args = parser.parse_args()
    keyword = args.keyword.strip()
    if not any(char.isalnum() for char in keyword):
        parser.error("검색어에 글자나 숫자를 하나 이상 입력해 주세요.")

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE notice (id INTEGER PRIMARY KEY, title TEXT, min_grade INTEGER, max_grade INTEGER)")
        db.execute("CREATE VIRTUAL TABLE passage USING fts5(notice_id UNINDEXED, section UNINDEXED, body)")
        db.executemany("INSERT INTO notice VALUES (?, ?, ?, ?)", NOTICES)
        db.executemany("INSERT INTO passage VALUES (?, ?, ?)", PASSAGES)
        matches = find_passages(db, args.grade, keyword)

    print(f"{args.grade}학년 · {keyword} · 검색 결과 {len(matches)}건")
    for title, section, body in matches:
        print(f"[{title} / {section}] {body}")


if __name__ == "__main__":
    main()
