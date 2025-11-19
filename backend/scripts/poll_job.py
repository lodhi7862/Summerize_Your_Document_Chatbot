import time
import httpx
import sys

JOB_ID = sys.argv[1]
URL = f"http://127.0.0.1:8000/jobs/{JOB_ID}"

def main(job_id: str):
    url = f"http://127.0.0.1:8000/jobs/{job_id}"
    with httpx.Client(timeout=120) as client:
        for i in range(30):
            r = client.get(url)
            if r.status_code != 200:
                print("GET failed", r.status_code, r.text)
                break
            data = r.json()
            status = data.get('status')
            print(f"Attempt {i+1}: status={status}")
            if status in ('completed', 'error'):
                print("Result:", data)
                break
            time.sleep(1)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: poll_job.py <job_id>")
        sys.exit(1)
    main(sys.argv[1])
