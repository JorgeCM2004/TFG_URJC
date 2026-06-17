from pathlib import Path
from src.rag.F_Document_Ingester import Document_Ingester

def ingest_docs():
    project_root = Path(__file__).resolve().parent
    ingester = Document_Ingester(data_dir=project_root / 'data', vectorstore_dir=project_root / 'vectorstore')
    ingester.ingest_docs()
if __name__ == '__main__':
    ingest_docs()