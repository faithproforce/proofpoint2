from langchain_community.llms import Ollama

try:
    # Test Ollama connection
    llm = Ollama(model="gpt-oss:20b")
    response = llm.invoke("Say hello in one word:")
    print(f"✅ Ollama test successful: {response}")
    
except Exception as e:
    print(f"❌ Ollama test failed: {e}")