import json
import os
from typing import List, Dict, Any
from dotenv import load_dotenv

import chromadb
from chromadb.config import Settings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import Chroma
from langchain.schema import Document
from langchain.chat_models import ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langsmith import Client

load_dotenv()

class StardewRAG:
    def __init__(self, jsonl_file: str = "stardew_pages.jsonl", persist_directory: str = "./chroma_db"):
        self.jsonl_file = jsonl_file
        self.persist_directory = persist_directory
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        self.vectorstore = None
        self.retriever = None
        self.qa_chain = None

        # Initialize LangSmith client
        self.langsmith_client = Client()

    def load_documents(self) -> List[Document]:
        """Load documents from JSONL file and convert to LangChain Document format."""
        documents = []

        with open(self.jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line.strip())

                # Create document content combining title and text
                content = f"Title: {data['title']}\n\n{data['text']}"

                # Create metadata
                metadata = {
                    "title": data['title'],
                    "url": data['url'],
                    "pageid": data['pageid'],
                    "categories": data.get('categories', []),
                    "sections": [section.get('line', '') for section in data.get('sections', [])]
                }

                documents.append(Document(page_content=content, metadata=metadata))

        return documents

    def create_vectorstore(self):
        """Create or load the vector store."""
        # Check if vectorstore already exists
        if os.path.exists(self.persist_directory):
            print("Loading existing vectorstore...")
            self.vectorstore = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings
            )
        else:
            print("Creating new vectorstore...")
            documents = self.load_documents()
            print(f"Loaded {len(documents)} documents")

            # Split documents into chunks
            split_docs = self.text_splitter.split_documents(documents)
            print(f"Split into {len(split_docs)} chunks")

            # Create vectorstore
            self.vectorstore = Chroma.from_documents(
                documents=split_docs,
                embedding=self.embeddings,
                persist_directory=self.persist_directory
            )

            # Persist the vectorstore
            self.vectorstore.persist()
            print("Vectorstore created and persisted")

    def setup_retriever(self, k: int = 5):
        """Setup the retriever with similarity search."""
        if not self.vectorstore:
            raise ValueError("Vectorstore not initialized. Call create_vectorstore() first.")

        self.retriever = self.vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": k}
        )

    def setup_qa_chain(self):
        """Setup the QA chain with custom prompt."""
        if not self.retriever:
            raise ValueError("Retriever not initialized. Call setup_retriever() first.")

        # Custom prompt template
        prompt_template = """You are a helpful assistant that answers questions about Stardew Valley using the provided context.

Context: {context}

Question: {question}

Instructions:
- Use only the information provided in the context to answer the question
- If the context doesn't contain enough information to answer the question, say so
- Be specific and detailed in your answers
- If mentioning items, characters, or locations, include relevant details from the context
- Format your answer in a clear and readable way

Answer:"""

        PROMPT = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )

        # Initialize OpenAI model
        llm = ChatOpenAI(
            model_name="gpt-3.5-turbo",
            temperature=0.1,
            max_tokens=500
        )

        # Create QA chain
        self.qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=self.retriever,
            chain_type_kwargs={"prompt": PROMPT},
            return_source_documents=True
        )

    def query(self, question: str) -> Dict[str, Any]:
        """Query the RAG system."""
        if not self.qa_chain:
            raise ValueError("QA chain not initialized. Call setup_qa_chain() first.")

        # Run the query with LangSmith tracing
        result = self.qa_chain({"query": question})

        # Format the response
        response = {
            "answer": result["result"],
            "source_documents": [
                {
                    "title": doc.metadata.get("title", "Unknown"),
                    "url": doc.metadata.get("url", ""),
                    "content": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content
                }
                for doc in result["source_documents"]
            ]
        }

        return response

    def initialize(self):
        """Initialize the complete RAG pipeline."""
        print("Initializing Stardew Valley RAG system...")
        self.create_vectorstore()
        self.setup_retriever()
        self.setup_qa_chain()
        print("RAG system ready!")

def main():
    # Initialize the RAG system
    rag = StardewRAG()
    rag.initialize()

    # Example queries
    example_queries = [
        "How do I get iridium?",
        "What crops are best for profit in summer?",
        "How do I catch a legendary fish?",
        "What gifts does Abigail like?",
        "How do I upgrade my house?",
        "What are the community center bundles?",
        "How do I get a horse?",
        "What's the best way to make money in year 1?"
    ]

    print("\n" + "="*50)
    print("STARDEW VALLEY RAG SYSTEM DEMO")
    print("="*50)

    for query in example_queries:
        print(f"\nQuery: {query}")
        print("-" * 40)

        try:
            response = rag.query(query)
            print(f"Answer: {response['answer']}")
            print(f"\nSources ({len(response['source_documents'])}):")
            for i, source in enumerate(response['source_documents'], 1):
                print(f"{i}. {source['title']} - {source['url']}")
        except Exception as e:
            print(f"Error: {e}")

        print("\n" + "="*50)

if __name__ == "__main__":
    main()