import sys
from pathlib import Path

# Ensure the repository 'backend' package is importable regardless of CWD
repo_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo_root))
from app.summarization.service import summarize_text

# Create a long text (~2000 words)
text = "This sentence talks about the document's content. " * 2000

result = summarize_text(text, metadata={"preferences": {"summary_mode": "short"}})

print("Provider:", result.get('provider'))
print("Strategy:", result.get('strategy'))
print("Synthesized summary:\n", result.get('synthesized'))
