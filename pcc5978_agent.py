from datetime import datetime
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import paho.mqtt.client as mqtt

from langchain.agents import create_agent
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_community.vectorstores import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableParallel, RunnablePassthrough
from langchain_core.tools import tool
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.checkpoint.memory import InMemorySaver

import ssl
import json
import os
import time
from typing import List, Literal

from georesolve import AddressGeocoder

# Defina uma lista estrita de tópicos disponíveis na sua aplicação
MQTT_TOPICS = Literal[
    "iot/A08_PR_NVD_01"
]

CHAT_MODEL = "qwen3.5:0.8b"   # Ollama chat model. Must support tool calling.
EMBEDDING_MODEL = "nomic-embed-text" # Modelo de embedding local do Ollama
ADDRESS_DATASET = Path(
    os.getenv("GEORESOLVE_DATASET", "data/address_sample.csv")
)

SYSTEM_PROMPT = (
    "You are a helpful assistant with access to tools for getting the current time, "
    "counting words in text, searching the internal knowledge base (RAG), "
    "and geocoding addresses in the city of Sao Paulo. "
    "Use tools when the user's request needs one. "
    "Use geocode_address when the user asks to locate an address or obtain coordinates. "
    "If the question doesn't need a tool, answer directly. "
    "If a tool returns an error, explain the error plainly."
)

# ----- Tools estáticas -----
@tool
def current_time() -> str:
    """Return the current local date and time.
    Use this when the user asks what time or date it is.
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

@tool
def word_count(text: str) -> int:
    """Count the number of words in a piece of text.
    Use this when the user asks how long a piece of writing is,
    or asks you to count the words in something they've shared.
    Returns the word count as an integer.
    """
    return len(text.split())


@lru_cache(maxsize=1)
def get_address_geocoder() -> AddressGeocoder:
    """Load the local address sample once, on the first geocoding request."""
    return AddressGeocoder(ADDRESS_DATASET)


@tool
def geocode_address(address: str) -> str:
    """Find likely geographic coordinates for an address in Sao Paulo.

    Use this tool when the user asks to locate, geocode, validate, or obtain
    latitude and longitude for a street address. Include street, number and CEP
    whenever they are available.
    """
    try:
        candidates = get_address_geocoder().search(address, limit=5)
    except (FileNotFoundError, ValueError) as exc:
        return json.dumps({"error": str(exc)}, ensure_ascii=False)
    return json.dumps({"query": address, "candidates": candidates}, ensure_ascii=False)

@tool
def read_and_analyze_mqtt(topic: MQTT_TOPICS) -> str:
    """Subscribes to an MQTT topic to collect time-series data points, performs statistical 
    and trend analysis on the telemetry, and returns a summarized report.
    
    Use this tool when the user asks to inspect, read, monitor, or analyze sensor data 
    or time-series streams coming from MQTT brokers.
    """    
    messages: List[float] = []

    broker = "v0ea8aae.ala.asia-southeast1.emqxsl.com"
    port = 8883
    ca_cert_path = "certs/emqxsl-ca.crt"
    timeout_seconds = 60

    def on_message(client, userdata, msg):
        try:            
            payload_str = msg.payload.decode("utf-8")
            print(payload_str)
            # Tenta decodificar se for JSON ou número simples
            try:
                data = json.loads(payload_str)
                # Se for dict, busca por chaves comuns de valor
                if isinstance(data, dict):
                    val = data.get("Temperature") 
                else:
                    val = data
            except json.JSONDecodeError:
                val = payload_str

            messages.append(float(val))
        except (ValueError, TypeError):
            pass

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_message = on_message

    # 1. Set Username & Password
    mqtt_username = os.getenv("MQTT_USERNAME")
    mqtt_password = os.getenv("MQTT_PASSWORD")
    if not mqtt_username or not mqtt_password:
        return "MQTT credentials are not configured in the environment."
    client.username_pw_set(username=mqtt_username, password=mqtt_password)

    # Apply hardcoded TLS settings securely inside the tool
    try:
        client.tls_set(
            ca_certs=ca_cert_path,
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLS_CLIENT
        )
    except Exception as e:
        return f"TLS Configuration Error: {str(e)}"

    try:
        client.connect(broker, port, 60)
        client.subscribe(topic)
        client.loop_start()
        time.sleep(timeout_seconds)
        client.loop_stop()
        client.disconnect()
    except Exception as e:
        return f"Error connecting to MQTT broker: {str(e)}"

    if not messages:
        return f"No numerical time-series data collected from topic '{topic}' within {timeout_seconds} seconds."

    # ----- Análise de Série Temporal -----
    df = pd.DataFrame({"value": messages})
    
    mean_val = df["value"].mean()
    std_val = df["value"].std()
    min_val = df["value"].min()
    max_val = df["value"].max()
    count = len(df)
    
    # Análise de Tendência (Regressão Linear simples)
    if count > 1:
        x = np.arange(count)
        slope, _ = np.polyfit(x, df["value"].values, 1)
        if slope > 0.01:
            trend = "Uptrend (Increasing)"
        elif slope < -0.01:
            trend = "Downtrend (Decreasing)"
        else:
            trend = "Stable (Flat)"
    else:
        slope = 0.0
        trend = "Insufficient data for trend analysis"

    # Detecção de Outliers (Pontos a mais de 2 desvios-padrão da média)
    outliers = []
    if std_val > 0:
        z_scores = np.abs((df["value"] - mean_val) / std_val)
        outliers = df[z_scores > 2]["value"].tolist()

    report = (
        f"--- MQTT Time-Series Analysis Report ---\n"
        f"Topic: {topic}\n"
        f"Data Points Collected: {count}\n"
        f"Latest Reading: {messages[-1]}\n"
        f"Min Value: {min_val:.2f} | Max Value: {max_val:.2f}\n"
        f"Mean: {mean_val:.2f} | Std Dev: {std_val:.2f}\n"
        f"Trend Direction: {trend} (Slope: {slope:.4f})\n"
        f"Detected Outliers count: {len(outliers)} {outliers if outliers else ''}\n"
    )
    return report

# ----- Fabrica de Tool RAG -----
def create_rag_tool(llm, retriever):
    prompt = ChatPromptTemplate.from_template(
        "Answer the question based only on the following context:\n{context}\n\nQuestion: {question}"
    )

    rag_chain_from_docs = (
        RunnablePassthrough.assign(context=(lambda x: format_docs(x["context"])))
        | prompt
        | llm
        | StrOutputParser()
    )

    rag_chain_with_source = RunnableParallel(
        {"context": retriever, "question": RunnablePassthrough()}
    ).assign(answer=rag_chain_from_docs)

    @tool
    def search_knowledge_base(query: str) -> str:
        """Search the internal vector database/documents for relevant domain information.
        Use this tool whenever the user asks questions about specific topics, 
        technical facts, or documents stored in the knowledge base.
        """
        result = rag_chain_with_source.invoke(query)
        return result["answer"]

    return search_knowledge_base

# ----- Agent -----

def build_agent(retriever=None):
    model = ChatOllama(model=CHAT_MODEL, temperature=0)

    # Cria a tool de RAG injetando a mesma instância do LLM e o retriever passado
    tools = [current_time, word_count, geocode_address, read_and_analyze_mqtt]
    if retriever is not None:
        rag_tool = create_rag_tool(llm=model, retriever=retriever)
        tools.append(rag_tool)

    checkpointer = InMemorySaver()    

    return create_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

def setup_retriever():
    """Carrega os PDFs, divide em chunks e inicializa o VectorStore."""
    pdf_directory = Path("pdfs")
    pdf_files = list(pdf_directory.glob("*.pdf")) if pdf_directory.exists() else []
    if not pdf_files:
        print("Nenhum PDF encontrado; a ferramenta RAG será desativada.")
        return None
    print("Carregando documentos e inicializando a base de conhecimento (RAG)...")
    loader = PyPDFDirectoryLoader("pdfs")
    docs_alt = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        is_separator_regex=False,
    )
    splits = text_splitter.split_documents(docs_alt)

    # Exemplo utilizando embeddings locais via Ollama:
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    
    vectorstore = Chroma.from_documents(
        documents=splits,
        embedding=embeddings
    )
    return vectorstore.as_retriever()

# ----- Inicialização no main() -----
def main():    
    # Inicializa o retriever com os PDFs da pasta 'pdfs'
    retriever = setup_retriever()

    # Passa o retriever pronto para construir o agente
    agent = build_agent(retriever=retriever)    

    config = {"configurable": {"thread_id": "thread"}}

    print("\nReady! Ask the agent something. It remembers the conversation.\n")

    prev_message_count = 0

    while True:
        question = input("You: ").strip()        

        if not question or question.lower() == "exit":
            break

        result = agent.invoke(
            {"messages": [{"role": "user", "content": question}]},
            config=config,
        )

        new_messages = result["messages"][prev_message_count:]

        for msg in new_messages:
            tool_calls = getattr(msg, "tool_calls", None)
            if tool_calls:
                for call in tool_calls:
                    print(f"[tool call] {call['name']}({call['args']})")

        print(f"\nAnswer: {result['messages'][-1].content}\n")

        prev_message_count = len(result["messages"])

if __name__ == "__main__":
    main()
