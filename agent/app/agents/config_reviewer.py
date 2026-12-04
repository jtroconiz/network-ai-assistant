"""
Config Reviewer Agent

Reviews network device configurations for best practices,
security compliance, and PCI-DSS requirements.
"""

from langchain_ollama import OllamaLLM
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate

from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL


CONFIG_REVIEW_PROMPT = PromptTemplate.from_template("""
You are a network security auditor specializing in PCI-DSS compliance.

Review the following network device configuration and identify:
1. Security vulnerabilities
2. PCI-DSS compliance issues
3. Best practice violations
4. Recommended fixes with specific commands

Device type: {device_type}
Configuration:
```
{config}
```

Provide a structured report with severity levels (CRITICAL, HIGH, MEDIUM, LOW).
""")


def review_config(config: str, device_type: str = "cisco_ios") -> str:
    llm = OllamaLLM(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0.1,
    )

    chain = CONFIG_REVIEW_PROMPT | llm
    return chain.invoke({"config": config, "device_type": device_type})
