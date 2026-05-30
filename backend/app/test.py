# pyright: ignore# pyrefly: ignore [missing-import]
from langchain_nvidia_ai_endpoints import ChatNVIDIA
import warnings

warnings.filterwarnings(
    "ignore", 
    category=UserWarning, 
    module="langchain_nvidia_ai_endpoints"
)

client = ChatNVIDIA(
  model="minimaxai/minimax-m2.7",
  api_key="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", 
  temperature=1,
  top_p=0.95,
  max_tokens=8192,
)

response = client.invoke([{"role":"user","content":"who is prime minister of india"}])
print(response.content)