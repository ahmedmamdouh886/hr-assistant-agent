import os
import shutil
from typing import Dict, List, Optional

import requests
from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_pymupdf4llm import PyMuPDF4LLMLoader

from agent.graph.consts import EMBEDDING_MODEL, LLM
from agent.llm.models.CandidateSummary import CandidateSummary

load_dotenv()


class PDFRAGPipeline:
    """
    Retrieval-Augmented Generation (RAG) pipeline for PDF documents from URLs.
    Each PDF is treated as a full document (no chunking).
    Embeddings are stored and retrieved using FAISS.

    Attributes:
        db_path (str): database path.
        download_dir (str): downloaded resumes path.
        model_name (str): Model name.
    """

    def __init__(
        self,
        db_path: str = "faiss_resume_full_db",
        download_dir: str = "resumes",
        model_name: str = LLM,
    ):
        self.candidateSummaryParser = PydanticOutputParser(
            pydantic_object=CandidateSummary
        )
        self.db_path = db_path
        self.download_dir = download_dir

        os.makedirs(download_dir, exist_ok=True)

        self.embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
        self.llm = ChatOllama(model=model_name)
        self.vectorstore: Optional[FAISS] = None

    # ------------------------
    # STEP 1: Download PDFs
    # ------------------------
    def download_pdfs(self, resume_list: List[Dict[str, str]]) -> List[str]:
        pdf_files = []
        for item in resume_list:
            pdf_url = item.get("resume_url")
            if not pdf_url:
                continue

            file_name = os.path.join(self.download_dir, pdf_url.split("/")[-1])

            print(f"⬇️ Downloading {file_name} ...")

            response = requests.get(pdf_url)
            if response.status_code == 200:
                with open(file_name, "wb") as f:
                    f.write(response.content)

                pdf_files.append(file_name)
                print(f"✅ Downloaded {len(pdf_files)} PDFs successfully")
            else:
                print(f"⚠️ Failed to download {pdf_url}")

        return pdf_files

    # ------------------------
    # STEP 2: Load PDFs as Documents
    # ------------------------
    def load_documents(self, pdf_files: List[str]) -> List[Document]:
        all_docs = []
        for file_path in pdf_files:
            loader = PyMuPDF4LLMLoader(file_path)
            pages = loader.load()
            full_text = "\n".join([p.page_content for p in pages])

            doc = Document(
                page_content=full_text,
                metadata={
                    "filename": os.path.basename(file_path),
                    "source": file_path,
                },
            )

            all_docs.append(doc)

        print(f"✅ Loaded {len(all_docs)} full documents")

        return all_docs

    # ------------------------
    # STEP 3: Embed and Store in FAISS
    # ------------------------
    def build_faiss_index(self, documents: List[Document]):
        print("🔄 Building FAISS vector store ...")

        self.vectorstore = FAISS.from_documents(documents, self.embeddings)
        self.vectorstore.save_local(self.db_path)

        print(f"✅ FAISS vector store saved at '{self.db_path}'")

        if os.path.exists(self.download_dir):
            shutil.rmtree(self.download_dir)
            print(f"🧹 Cleaned up download directory: {self.download_dir}")

    # ------------------------
    # STEP 4: Load Existing FAISS DB
    # ------------------------
    def load_faiss_index(self):
        print(f"📂 Loading FAISS DB from '{self.db_path}' ...")

        self.vectorstore = FAISS.load_local(
            self.db_path, self.embeddings, allow_dangerous_deserialization=True
        )

        print("✅ FAISS database loaded successfully")

    # ------------------------
    # STEP 5: Query the System
    # ------------------------
    def query(self, jd: str, top_k: int = 1) -> CandidateSummary:
        if not self.vectorstore:
            raise ValueError(
                "❌ FAISS index not loaded. Run build_faiss_index() or load_faiss_index()."
            )

        retriever = self.vectorstore.as_retriever(
            search_type="similarity", search_kwargs={"k": top_k}
        )

        documents = retriever.invoke(jd)

        documents = "\n\n".join(doc.page_content for doc in documents)

        prompt = ChatPromptTemplate.from_template(
            template="Based on the provided {JD}, and given the following resumes: \n {documents}, Which person best fits for position. If you found nothing return empty.  Return the details in a structured format. \n {format_instruction}",
        )

        structured_llm = self.llm.with_structured_output(CandidateSummary)

        chain = prompt | structured_llm

        candidate_summary = chain.invoke(
            {
                "JD": jd,
                "documents": documents,
                "format_instruction": self.candidateSummaryParser.get_format_instructions(),
            }
        )

        print("✅ Query completed.")

        return candidate_summary

    def full_run(self, resume_list: List[Dict[str, str]], jd: str) -> CandidateSummary:
        # 1️⃣ Download PDFs
        pdf_files = self.download_pdfs(resume_list)

        # 2️⃣ Load into documents
        docs = self.load_documents(pdf_files)

        # 3️⃣ Build FAISS DB
        self.build_faiss_index(docs)

        # # 4️⃣ Query the RAG system
        candidate_summary = self.query(jd)

        return candidate_summary


# ==============================================
# 🧠 Example Usage
# ==============================================
if __name__ == "__main__":
    resume = [
        {
            "resume_url": "https://drive.google.com/uc?export=download&id=1SAUCtK_FC0jHa14LyIDeGiH9ZJvf2L5W"
        },
        {
            "resume_url": "https://drive.google.com/uc?export=download&id=1KH_4AJrvPtG_ZEFNGP0hWzLugzAMOXaK"
        },
    ]

    # Initialize pipeline
    rag = PDFRAGPipeline(model_name=LLM)

    # 1️⃣ Download PDFs
    pdf_files = rag.download_pdfs(resume)

    # 2️⃣ Load into documents
    docs = rag.load_documents(pdf_files)

    # 3️⃣ Build FAISS DB
    rag.build_faiss_index(docs)

    # 4️⃣ Query the RAG system
    answer = rag.query("Software engineering.")

    print("\n💡 Answer:", answer)
