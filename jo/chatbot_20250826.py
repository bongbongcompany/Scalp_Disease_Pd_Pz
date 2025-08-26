import os
from pathlib import Path

import streamlit as st
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.messages.base import BaseMessage
from langchain_core.runnables import RunnablePassthrough
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.schema.output_parser import StrOutputParser

os.environ['OPENAI_API_KEY'] = "키"

# 🔐 OpenAI API 키 설정
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    st.error("OPENAI_API_KEY 환경변수가 설정되어 있지 않습니다.")
    st.stop()

# 📄 PDF 경로 (서버에 존재하는 파일)
PDF_PATH = Path("./data/두피질환250819.pdf")
if not PDF_PATH.exists():
    st.error(f"PDF 파일을 찾을 수 없습니다: {PDF_PATH}")
    st.stop()

# 🌐 모델 설정
@st.cache_resource
def init_models():
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
    embedding = OpenAIEmbeddings(model="text-embedding-3-small")
    return llm, embedding

llm, embedding = init_models()

# 📚 벡터스토어 생성
@st.cache_resource
def build_vectorstore_from_pdf(pdf_path: Path):
    loader = PyPDFLoader(str(pdf_path))
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=200)
    chunks = splitter.split_documents(docs)
    vectorstore = FAISS.from_documents(chunks, embedding)
    return vectorstore

vectorstore = build_vectorstore_from_pdf(PDF_PATH)

# 🧠 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = [
        SystemMessage(content="두피 질환 관련 챗봇입니다. 아래에 질문을 입력하세요.")
    ]

# 📌 프롬프트 정의
PROMPT = ChatPromptTemplate.from_messages([
    MessagesPlaceholder("history"),
    ("system", "너는 업로드된 PDF 내용을 바탕으로 한국어로 정중하게 답변하는 AI야. 문서에 근거가 없으면 솔직하게 말해. 다음은 문서에서 검색된 내용이야. 이를 근거로 답변해. 근거가 부족하면 그렇게 말해줘.【근거】{context}"),
    ("human", "{question}")
])

chain = PROMPT | llm | StrOutputParser()

# 📖 유사 문서 
def clean_pdf_text(t: str) -> str:
    return (
        t.replace("\uf0b7", "- ")   # 글머리표 → 하이픈
         .replace("\r", "")
         .replace("\n\n\n", "\n\n")
         .strip()
    )

def retrieve_context(query: str, k: int = 5):
    docs = vectorstore.similarity_search(query, k=k)
    seen = set()
    context_parts = []
    pages = set()
    for d in docs:
        if d.page_content not in seen:
            seen.add(d.page_content)
            context_parts.append(d.page_content)
            page = d.metadata.get("page", 0) + 1
            pages.add(page)
    return "\n\n".join(context_parts), sorted(pages)

# 🖼️ 전체 레이아웃
st.set_page_config(page_title="두피 질환 챗봇", layout="centered")

# 상단 불필요한 그라데이션 선 숨기기
st.markdown(
    """
    <style>
    [data-testid="stDecoration"] {
        display: none;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# 제목 표시
st.markdown("<h1 class='title'>PDF 자료를 참고한 챗봇</h1>", unsafe_allow_html=True)

# ▣ 상단 좌측: PDF 다운로드 버튼
with st.container():
    st.columns(2)[0].download_button(
        label="📄 참고자료 PDF 받기",
        data=PDF_PATH.read_bytes(),
        file_name=PDF_PATH.name,
        mime="application/pdf",
        use_container_width=True
    )

# ▣ 가운데 대화 영역
for msg in st.session_state.messages:
    with st.chat_message("user" if isinstance(msg, HumanMessage) else "assistant"):
        st.markdown(msg.content)

def run_chain(history, context, prompt, pages):
    try:
        response = chain.invoke({
            "history": history,     # List[BaseMessage]
            "context": context,     # str
            "question": prompt      # str
        })
    except Exception:
        # 스트림릿의 큰 에러박스 대신, 짧게 텍스트만 출력용 메시지 반환
        return "문서를 해석하는 중 문제가 발생했어요. 질문을 다시 입력해 주세요."

    # 페이지 꼬리표
    if pages and "(p." not in response:
        response += "\n\n참고: " + ", ".join(f"p.{p}" for p in pages)

    # 로그
    print("질문:", prompt)
    print("답변:", response)

    return response

# ▣ 하단 입력창
prompt = st.chat_input("질문을 입력하세요")
if prompt:
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append(HumanMessage(content=prompt))

    context, pages = retrieve_context(prompt)
    history = [
        m for m in st.session_state.messages
        if isinstance(m, BaseMessage) and not isinstance(m, SystemMessage)
    ]

    with st.chat_message("assistant"):
        with st.spinner("🧪답변을 작성 중입니다."):
            response = run_chain(history, context, prompt, pages)
            st.markdown(response)  # 화면에 실제 표시

    st.session_state.messages.append(AIMessage(content=response))
