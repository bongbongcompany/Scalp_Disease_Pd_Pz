from flask import Flask, render_template
from pathlib import Path
import streamlit as st
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.prompts import ChatPromptTemplate
from langchain.chains import LLMChain
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.vectorstores import Chroma
import chromadb
import os

app = Flask(__name__)

@app.route("/chatbot")
def chatbot_page():
    return render_template("pages/chatbot.html")

# api_key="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"
os.environ['OPENAI_API_KEY'] = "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"

# 사이드바 자동 숨김 설정
st.set_page_config(initial_sidebar_state="collapsed")
st.title("🔍 두피 질환 챗봇")

# AWS Bedrock 클라이언트 초기화
@st.cache_resource
def init():
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    return llm, embeddings

llm, embeddings = init()

# PDF 로드 및 청크 분할
@st.cache_resource
def load_and_process_pdf():
    chroma_client = chromadb.PersistentClient(path="./vector_db")
    # 파일로드
    pdf_loader = PyPDFLoader("./data/두피질환250819.pdf")
    # 청크 분할
    splitter = CharacterTextSplitter.from_tiktoken_encoder(
        separator="\n",
        chunk_size=1200,
        chunk_overlap=200,
    )
    data = pdf_loader.load_and_split(text_splitter=splitter)
    # 벡터 스토어 구성
    vectorstore = Chroma.from_documents(
        documents=data,
        embedding=embeddings,
        persist_directory="./vector_db/",
        collection_name="scalp_docs",
    )
    return vectorstore

# 메인 검색 인터페이스
try:
    vectorstore = load_and_process_pdf()
    st.success("문서가 성공적으로 로드되었습니다.")
    st.header("📚 두피 질환 정보 검색")

    search_query = st.text_input(
        "궁금한 내용을 자연어로 입력하세요:",
        placeholder="예: 탈모의 원인은 뭐야?",
        key="search_query",
    )

    if search_query:  # 검색어가 입력된 경우에만 검색 실행
        results = vectorstore.similarity_search(search_query, k=5)

        # 중복 제거
        seen_contents = set()
        unique_results = []
        for doc in results:
            content = doc.page_content.strip()
            if content not in seen_contents:
                seen_contents.add(content)
                unique_results.append(doc)

        st.write(f"🎯 검색 결과: {len(unique_results)}개 관련 문서 발견")
        for i, doc in enumerate(unique_results, 1):
            with st.expander(f"검색 결과 #{i}"):
                st.markdown(f"답변 내용:\n{doc.page_content}")
                pno = (doc.metadata.get('page', 0) + 1)
                src = Path(doc.metadata.get('source', '')).name
                st.caption(f"출처: {doc.metadata.get('page', 'N/A')}페이지")

        # AI 답변 생성
        st.write("---")
        st.subheader("🤖 AI 응답")

        with st.spinner("AI가 답변을 생성하고 있습니다..."):
            # 검색 결과를 하나의 컨텍스트로 결합
            context = "\n".join([doc.page_content for doc in unique_results])

            # 프롬프트 구성
            prompt = f"""당신은 '두피 질환' 전문 어시스턴트 입니다. 

            사용자 질문: {search_query}
            아래는 업로드한 두피질환 PDF에서 검색된 발췌문입니다. 
            이 텍스트에 '만' 근거하여 한국어로 간결하게 답하세요.
            문서에 없는 내용은 추정/일반론을 쓰지 말고 '문서에 근거가 부족합니다'라고 답하세요.
            가능하면 문장 끝에 근거 페이지를 덧붙이세요.

            근거: {context}"""

            # AI 응답 생성 및 표시
            response = llm.invoke(prompt)

            # 응답 내용과 메타데이터 분리하여 표시
            st.markdown("답변 내용:")
            st.markdown(response.content)

            pages = sorted({doc.metadata.get("page", 0) + 1 for doc in unique_results})
            if pages:
                st.caption("📄 참고한 PDF 파일의 페이지: " + ", ".join(f"p.{p}" for p in pages))

            # 메타데이터를 접을 수 있는 expander로 표시
            # class DummyResponse:
            #     additional_kwargs = {}
            #     id = "resp_123456"

            # response = DummyResponse()

            # with st.expander("📊 응답 메타데이터"):
            #     st.json(
            #         {
            #             "토큰 사용량": response.additional_kwargs.get("usage", "정보 없음"),
            #             "모델": response.additional_kwargs.get("model_id", "정보 없음"),
            #             "응답 ID": getattr(response, "id", "정보 없음"),
            #         }
            #     )

            # 참고자료 PDF 다운받기
            pdf_path = Path("./data/두피질환250819.pdf")

            with st.expander("📄 참고 자료 PDF 다운로드"):
                if pdf_path.exists():
                    with open(pdf_path, "rb") as f:
                        st.download_button(
                            label="📥 PDF 다운로드",
                            data=f,
                            file_name=pdf_path.name,
                            mime="application/pdf",
                        )
                else:
                    st.error(f"파일을 찾을 수 없습니다: {pdf_path}")

except Exception as e:
    st.error(f"오류가 발생했습니다: {str(e)}")
    st.error("데이터베이스 초기화에 실패했습니다. 'vector_db' 디렉토리를 확인해주세요.")