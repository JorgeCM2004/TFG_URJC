import os
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

class Document_Ingester:

    def __init__(self, data_dir: Path=None, vectorstore_dir: Path=None, index_name: str='faiss_index', embedding_model: str=None):
        project_root = Path(__file__).resolve().parents[2]
        self.data_dir = Path(data_dir) if data_dir is not None else project_root / 'data'
        self.vectorstore_dir = Path(vectorstore_dir) if vectorstore_dir is not None else project_root / 'vectorstore'
        self.index_name = index_name
        self.embedding_model = embedding_model or os.getenv('EMBEDDING_MODEL_NAME', 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')

    def _load_pdfs(self) -> list[Path]:
        pdf_files = []
        if self.data_dir.exists():
            for filepath in self.data_dir.glob('*'):
                if filepath.suffix.lower() == '.pdf':
                    pdf_files.append(filepath)
        return pdf_files

    def _process_and_split(self, pdf_files: list[Path]) -> list:
        all_chunks = []
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200, length_function=len)
        for i, pdf_path in enumerate(pdf_files):
            try:
                loader = PyPDFLoader(str(pdf_path))
                pages = loader.load()
                for page in pages:
                    page.metadata['filename'] = pdf_path.name
                chunks = text_splitter.split_documents(pages)
                all_chunks.extend(chunks)
            except Exception:
                pass
        return all_chunks

    def _create_and_save_index(self, chunks: list) -> None:
        embeddings = HuggingFaceEmbeddings(model_name=self.embedding_model, model_kwargs={'device': 'cpu'})
        vector_store = FAISS.from_documents(chunks, embeddings)
        self.vectorstore_dir.mkdir(parents=True, exist_ok=True)
        vector_store.save_local(str(self.vectorstore_dir), self.index_name)

    def ingest_docs(self) -> None:
        pdf_files = self._load_pdfs()
        if not pdf_files:
            return
        chunks = self._process_and_split(pdf_files)
        if not chunks:
            return
        self._create_and_save_index(chunks)