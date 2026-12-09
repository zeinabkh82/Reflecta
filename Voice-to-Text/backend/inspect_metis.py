import os

import requests

from stt_service import BASE_URL


def find_text(value, path="task"):
    if isinstance(value, dict):
        for key, child in value.items():
            find_text(child, f"{path}.{key}")

    elif isinstance(value, list):
        for index, child in enumerate(value):
            find_text(child, f"{path}[{index}]")

    elif isinstance(value, str) and "امروز" in value and "پروژه" in value:
        print("FOUND:", path)


# این شناسه فقط برای خواندن تست قبلی است.
# برنامهٔ اصلی شناسهٔ هر ضبط جدید را خودش از متیس می‌گیرد.
task_id = "cbc7fb75-58d2-4d83-b16b-4d8b26efd54b"

response = requests.get(
    f"{BASE_URL}/generate/{task_id}",
    headers={"Authorization": f"Bearer {os.environ['METIS_API_KEY']}"},
    timeout=30,
)

print("HTTP:", response.status_code)

if response.ok:
    task = response.json()
    print("Fields:", list(task))
    from stt_service import _extract_text
    print("متن نهایی:", _extract_text(task))