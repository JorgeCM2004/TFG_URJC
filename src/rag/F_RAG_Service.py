import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_classic.chains import create_history_aware_retriever, create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings

class RAG_Service:

    def __init__(self, api_key: str=None, model_name: str=None, temperature: float=0.0, vectorstore_dir: Path=None, index_name: str='faiss_index', embedding_model: str=None):
        load_dotenv()
        project_root = Path(__file__).resolve().parents[2]
        self.api_key = api_key or os.getenv('GROQ_API_KEY')
        self.model_name = model_name or os.getenv('MODEL_NAME', 'llama-3.3-70b-versatile')
        self.temperature = temperature
        self.vectorstore_dir = Path(vectorstore_dir) if vectorstore_dir is not None else project_root / 'vectorstore'
        self.index_name = index_name
        self.embedding_model = embedding_model or os.getenv('EMBEDDING_MODEL_NAME', 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
        self.embeddings = None
        self.vector_store = None
        self.retriever = None
        self.rag_chain = None

    def check_index_exists(self) -> bool:
        index_file = self.vectorstore_dir / f'{self.index_name}.faiss'
        return index_file.exists()

    def initialize(self) -> None:
        if not self.check_index_exists():
            raise FileNotFoundError(f"La base de datos vectorial no existe en '{self.vectorstore_dir}'. Por favor, ejecuta ingest.py primero para indexar los documentos.")
        if not self.api_key:
            raise ValueError('No se ha configurado la clave API de Groq (GROQ_API_KEY).')
        self.embeddings = HuggingFaceEmbeddings(model_name=self.embedding_model, model_kwargs={'device': 'cpu'})
        self.vector_store = FAISS.load_local(str(self.vectorstore_dir), self.embeddings, index_name=self.index_name, allow_dangerous_deserialization=True)
        self.retriever = self.vector_store.as_retriever(search_type='similarity', search_kwargs={'k': 3})
        llm = ChatGroq(groq_api_key=self.api_key, model_name=self.model_name, temperature=self.temperature)
        contextualize_q_system_prompt = 'Dada una conversación previa (historial) y la última pregunta del usuario que podría hacer referencia al historial, formula una pregunta independiente que pueda entenderse sin el historial. NO respondas a la pregunta, solo reformúlala si es necesario, y si no es necesario, devuélvela tal cual.'
        contextualize_q_prompt = ChatPromptTemplate.from_messages([('system', contextualize_q_system_prompt), MessagesPlaceholder('chat_history'), ('human', '{input}')])
        history_aware_retriever = create_history_aware_retriever(llm, self.retriever, contextualize_q_prompt)
        system_prompt = "Eres un asistente virtual experto en la normativa y reglamentos oficiales de la Universidad Rey Juan Carlos (URJC).\nResponde a la pregunta del usuario utilizando únicamente el siguiente contexto recuperado del reglamento.\nSi no sabes la respuesta o el contexto no la contiene, di claramente: 'Lo siento, no he encontrado información sobre ese tema en la normativa de la URJC disponible en mis documentos.'\nNo inventes ni alucines respuestas bajo ningún concepto.\nPara cada dato o afirmación importante que proporciones, menciona explícitamente el nombre del archivo PDF de origen (ej. 'Según el Reglamento de Evaluación de los Resultados de Aprendizaje.pdf...') para dar transparencia al usuario.\n\nContexto:\n{context}"
        qa_prompt = ChatPromptTemplate.from_messages([('system', system_prompt), MessagesPlaceholder('chat_history'), ('human', '{input}')])
        question_answer_chain = create_stuff_documents_chain(llm, qa_prompt)
        self.rag_chain = create_retrieval_chain(history_aware_retriever, question_answer_chain)

    def query(self, question: str, chat_history: list=None) -> dict:
        if chat_history is None:
            chat_history = []
        if not self.rag_chain:
            self.initialize()
        response = self.rag_chain.invoke({'input': question, 'chat_history': chat_history})
        return {'answer': response['answer'], 'source_documents': response.get('context', [])}