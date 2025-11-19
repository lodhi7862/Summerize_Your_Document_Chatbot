import httpx
import sys

URL = "http://127.0.0.1:8000/upload"

def main():
    # Create a small text payload to upload
    filename = "test_short_upload.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("DocSummarize sample text. " * 50)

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


if __name__ == "__main__":
    main()
