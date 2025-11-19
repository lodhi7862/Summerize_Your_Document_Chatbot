import httpx
import sys

URL = "http://127.0.0.1:8000/upload"

# Create a large text payload to upload (~1,000 sentences)
filename = "test_long_upload.txt"
with open(filename, "w", encoding="utf-8") as f:
    sentence = "This is a sample sentence about the document content. "
    for i in range(1000):
        f.write(sentence)

files = {
    "file": (filename, open(filename, "rb"), "text/plain")
}

data = {"summary_mode": "short", "model_provider": "auto"}

print("Posting to", URL)
with httpx.Client(timeout=120) as client:
    r = client.post(URL, data=data, files=files)
    print("Status:", r.status_code)
    try:
        print(r.json())
    except Exception:
        print(r.text)

if __name__ == '__main__':
    pass
