import os
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from ..rag.F_RAG_Service import RAG_Service

class Axel_Agent:

    def __init__(self, rag_service: RAG_Service=None, api_key: str=None, model_name: str=None, temperature: float=0.0):
        load_dotenv()
        self.api_key = api_key or os.getenv('GROQ_API_KEY')
        self.model_name = model_name or os.getenv('MODEL_NAME', 'llama-3.3-70b-versatile')
        self.temperature = temperature
        self.rag_service = rag_service
        self.llm = None

    def initialize(self) -> None:
        if not self.rag_service:
            self.rag_service = RAG_Service(api_key=self.api_key, model_name=self.model_name)
            self.rag_service.initialize()
        elif not self.rag_service.rag_chain:
            self.rag_service.initialize()
        self.llm = ChatGroq(groq_api_key=self.api_key, model_name=self.model_name, temperature=self.temperature)

    def _web_search(self, query: str, max_results: int=3) -> list[dict]:
        yahoo_url = f'https://search.yahoo.com/search?p={urllib.parse.quote_plus(query)}'
        yahoo_headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
        yahoo_results = []
        for attempt in range(2):
            try:
                r = requests.get(yahoo_url, headers=yahoo_headers, timeout=8)
                if r.status_code == 200:
                    soup = BeautifulSoup(r.text, 'html.parser')
                    h3s = soup.find_all('h3')
                    for h3 in h3s:
                        classes = h3.get('class', [])
                        if not classes or 'title' not in classes:
                            continue
                        title = h3.get_text().strip()
                        link = ''
                        if h3.parent and h3.parent.name == 'a':
                            link = h3.parent.get('href', '')
                        else:
                            a_inside = h3.find('a')
                            if a_inside:
                                link = a_inside.get('href', '')
                        if not link:
                            continue
                        if '/RU=' in link:
                            try:
                                url_part = link.split('/RU=')[1].split('/')[0]
                                link = urllib.parse.unquote(url_part)
                            except Exception:
                                pass
                        snippet = ''
                        p = h3.parent
                        for _ in range(5):
                            if not p:
                                break
                            comp_text = p.find(class_='compText')
                            if comp_text:
                                snippet = comp_text.get_text().strip()
                                break
                            p = p.parent
                        yahoo_results.append({'title': title, 'link': link, 'snippet': snippet})
                        if len(yahoo_results) >= max_results:
                            break
                    if yahoo_results:
                        return yahoo_results
            except Exception:
                pass
            time.sleep(1)
        bing_url = f'https://www.bing.com/search?q={urllib.parse.quote_plus(query)}'
        bing_headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        try:
            r = requests.get(bing_url, headers=bing_headers, timeout=8)
            if r.status_code != 200:
                return []
            soup = BeautifulSoup(r.text, 'html.parser')
            bing_results = []
            for item in soup.find_all('li', class_='b_algo')[:max_results]:
                h2 = item.find('h2')
                if not h2:
                    continue
                a = h2.find('a')
                if not a:
                    continue
                title = a.get_text().strip()
                link = a['href']
                snippet = ''
                caption = item.find('div', class_='b_caption')
                if caption:
                    p = caption.find('p')
                    if p:
                        snippet = p.get_text().strip()
                if not snippet:
                    p = item.find('p')
                    if p:
                        snippet = p.get_text().strip()
                bing_results.append({'title': title, 'link': link, 'snippet': snippet})
            return bing_results
        except Exception:
            return []

    def _is_context_sufficient(self, question: str, context: str) -> bool:
        if not context.strip():
            return False
        system_prompt = "Eres un evaluador lógico extremadamente preciso y estricto.\nTu tarea es determinar si el texto proporcionado (Contexto) contiene información suficiente y específica para responder a la pregunta del usuario de forma completa.\nSi el contexto habla del tema y da respuestas claras o plazos/requisitos específicos, responde SI.\nSi el contexto es genérico, no responde a la pregunta específica, o dice claramente que no se encuentra información, responde NO.\nResponde ÚNICAMENTE con 'SI' o 'NO' (sin explicaciones, preámbulos ni signos de puntuación)."
        user_prompt = f'Pregunta: {question}\n\nContexto:\n{context}'
        try:
            messages = [('system', system_prompt), ('human', user_prompt)]
            response = self.llm.invoke(messages)
            result = response.content.strip().upper()
            return 'SI' in result
        except Exception:
            return False

    def _rewrite_query(self, question: str, previous_searches_str: str) -> str:
        system_prompt = "Eres un optimizador de búsquedas web experto.\nTu objetivo es reescribir la pregunta original del usuario para convertirla en una consulta de búsqueda en la web corta y altamente efectiva, evitando repetir los términos que fallaron en búsquedas anteriores.\nEs crucial que la consulta SIEMPRE termine con el operador ' site:urjc.es' para que los resultados correspondan únicamente a esta universidad.\nDevuelve únicamente la consulta de búsqueda optimizada (sin explicaciones, comentarios, comillas ni preámbulos)."
        user_prompt = f'Pregunta original: {question}\n\nResultados fallidos de búsquedas anteriores:\n{previous_searches_str}\n\nGenera la nueva consulta de búsqueda optimizada:'
        try:
            messages = [('system', system_prompt), ('human', user_prompt)]
            response = self.llm.invoke(messages)
            rewritten = response.content.strip().replace('"', '')
            if 'site:urjc.es' not in rewritten.lower():
                rewritten += ' site:urjc.es'
            return rewritten
        except Exception:
            return question + ' site:urjc.es'

    def query(self, question: str, chat_history: list=None) -> dict:
        if chat_history is None:
            chat_history = []
        if not self.llm or not self.rag_service or (not self.rag_service.rag_chain):
            self.initialize()
        try:
            retrieved_docs = self.rag_service.retriever.invoke(question)
        except Exception:
            retrieved_docs = []
        rag_context = '\n\n'.join([f'Origen: {doc.metadata.get('filename', 'Desconocido')}\nContenido: {doc.page_content}' for doc in retrieved_docs])
        is_rag_sufficient = self._is_context_sufficient(question, rag_context)
        if is_rag_sufficient and retrieved_docs:
            response = self.rag_service.query(question, chat_history=chat_history)
            return {'answer': response['answer'], 'source_documents': response.get('source_documents', []), 'is_web_based': False}
        search_query = question
        if 'site:urjc.es' not in search_query.lower():
            search_query += ' site:urjc.es'
        accumulated_web_results = []
        web_context_str = ''
        is_sufficient = False
        for search_idx in range(3):
            results = self._web_search(search_query, max_results=3)
            if results:
                accumulated_web_results.extend(results)
                web_context_str = '\n\n'.join([f'Título: {r['title']}\nEnlace: {r['link']}\nResumen: {r['snippet']}' for r in accumulated_web_results])
                is_sufficient = self._is_context_sufficient(question, web_context_str)
                if is_sufficient:
                    break
            if search_idx == 2 or is_sufficient:
                break
            search_query = self._rewrite_query(question, web_context_str if web_context_str else 'Sin resultados')
        if accumulated_web_results:
            system_prompt = f'Eres un asistente virtual de la Universidad Rey Juan Carlos (URJC).\nResponde a la pregunta del usuario utilizando únicamente el siguiente contexto obtenido de búsquedas web.\nSé preciso, estructurado y responde en español. Da detalles, plazos y requisitos si los encuentras.\nMenciona las fuentes web consultadas en tu respuesta.\nNo inventes información que no esté sustentada en el contexto.\n\nContexto de búsqueda web:\n{web_context_str}'
            try:
                messages = [('system', system_prompt), ('human', question)]
                response = self.llm.invoke(messages)
                answer = response.content.strip()
                warning_prefix = '[AVISO]: Esta respuesta se basa en información obtenida mediante búsquedas web (no contenida en la normativa oficial disponible), por lo que podría estar desactualizada o contener imprecisiones.\n\n'
                answer = warning_prefix + answer
                from langchain_core.documents import Document
                source_documents = []
                seen_links = set()
                for r in accumulated_web_results:
                    if r['link'] not in seen_links:
                        seen_links.add(r['link'])
                        source_documents.append(Document(page_content=r['snippet'], metadata={'filename': r['title'] + ' (Enlace Web)', 'page': 0, 'link': r['link']}))
                return {'answer': answer, 'source_documents': source_documents, 'is_web_based': True}
            except Exception:
                pass
        response = self.rag_service.query(question, chat_history=chat_history)
        return {'answer': response['answer'], 'source_documents': response.get('source_documents', []), 'is_web_based': False}