"""학생 수정 ②: 문서·검색 도구 설명. 8장 policy_rag.py와 같은 RAG 구조."""
from functools import lru_cache
from pathlib import Path
import os
import re

from dotenv import load_dotenv
from langchain.tools import tool
from langchain_community.document_loaders import PyMuPDFLoader, TextLoader
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

import config


def split_articles(docs):
    """조항 번호(1.1 등)부터 다음 조항 전까지 보존. 페이지 경계도 이어 붙임."""
    text = ""
    spans = []
    for d in docs:
        start = len(text)
        text += d.page_content + "\n"
        spans.append((start, len(text), d.metadata))
    starts = list(re.finditer(r"(?m)^\s*(\d+\.\d+)\s+", text))
    if not starts:
        raise ValueError("조항 번호를 찾지 못함. '1.1 조항 이름: 내용' 형식으로 문서를 작성하세요.")
    result = []
    for i, m in enumerate(starts):
        end = starts[i+1].start() if i+1 < len(starts) else len(text)
        content = text[m.start():end].strip()
        # 다음 장 제목은 조항 내용이 아니므로 제거
        content = re.split(r"(?m)^제\d+장\s", content)[0].strip()
        meta = next(dict(md) for a, b, md in spans if a <= m.start() < b)
        meta["article"] = m.group(1)
        result.append(Document(page_content=content, metadata=meta))
    return result


@lru_cache(maxsize=2)
def build_store(offline=False):
    # 실제 모델 호출이 일어나는 부분. 최초 검색 시 인덱싱, 프로세스 종료하면 사라짐.
    load_dotenv(config.ROOT / ".env")
    path = str(config.DOC_FILE)
    docs = (PyMuPDFLoader(path).load() if Path(path).suffix.lower() == ".pdf"
            else TextLoader(path, encoding="utf-8").load())
    if not docs or not any(d.page_content.strip() for d in docs):
        raise ValueError("문서 내용이 비어 있음. PDF 페이지 수·텍스트를 확인하세요.")
    chunks = split_articles(docs)  # 9장에서는 완전한 조항을 유지. 5장 크기 실험과 구분
    return InMemoryVectorStore.from_documents(
        chunks, embedding=LocalTestEmbeddings() if offline else GoogleGenerativeAIEmbeddings(model=os.getenv("GEMINI_EMBED_MODEL", config.EMBED_MODEL))
    )


@tool
def search_policy(query: str) -> str:
    """인터넷 장애 재상담 매뉴얼의 점검·재확인·이관·승인 절차를 검색한다."""  # [수정] 문서 주제
    found = build_store().similarity_search(query, k=config.TOP_K)
    parts = []
    for d in found:
        name = Path(d.metadata.get("source", str(config.DOC_FILE))).stem
        page = f" {d.metadata['page'] + 1}쪽" if "page" in d.metadata else ""
        parts.append(f"[{name}{page}] {d.page_content}")
    return "\n\n".join(parts) or "검색 결과 없음"


class LocalTestEmbeddings:
    """키 없는 통합 시험용 문자 해시 벡터. Gemini 임베딩 품질을 재현하지 않는다."""
    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]

    def embed_query(self, text):
        import hashlib
        v = [0.0] * 512
        for i in range(max(0, len(text)-1)):
            k = int.from_bytes(hashlib.sha256(text[i:i+2].encode()).digest()[:4], "little") % 512
            v[k] += 1.0
        return v


def retrieve(query, offline=False):
    """출처와 조항 번호를 보존한 구조화 검색 결과."""
    docs = build_store(offline).similarity_search(query, k=config.TOP_K)
    return [{"article": d.metadata["article"], "source": config.DOC_FILE.name,
             "text": d.page_content} for d in docs]
