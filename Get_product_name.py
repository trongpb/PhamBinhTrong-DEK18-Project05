import csv
import time
import json
import asyncio
import aiohttp
import re
import os
import random
from pymongo import MongoClient
import html as html_lib
import sys
from aiohttp import ClientSession, TCPConnector, ClientTimeout
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# ====== Cấu hình ======
MONGO_URI = "mongodb://adminadmin:StrongPassword123!@136.116.46.148:27017/?authSource=admin"
DB_NAME = "countly"
COLLECTION_NAME = "summary"

PRODUCT_FILE = "product_id_list.csv"
DOMAIN_FILE = "glamira_domains.csv"
OUTPUT_FILE_WITH = "products_with_name_and_url_fast.csv"
OUTPUT_FILE_WITHOUT = "products_without_name_fast.csv"

REQUEST_TIMEOUT = 10
MAX_CONCURRENT = 200     # giảm nhẹ để tránh reset connection
MAX_RETRIES = 3
BATCH_SIZE = 2000        # giữ batch lớn để tận dụng hiệu suất IO

# ====== Kết nối MongoDB ======
client = MongoClient(MONGO_URI, maxPoolSize=200)
collection = client[DB_NAME][COLLECTION_NAME]
print("✅ Kết nối MongoDB thành công!")

# ====== Đọc dữ liệu ======
def read_domains():
    with open(DOMAIN_FILE, "r", encoding="utf-8") as f:
        return [
            row["domain"].lower().replace("www.", "").strip()
            for row in csv.DictReader(f)
            if row.get("domain")
        ]

def read_product_ids():
    with open(PRODUCT_FILE, "r", encoding="utf-8") as f:
        return [
            row["product_id"].strip()
            for row in csv.DictReader(f)
            if row.get("product_id")
        ]

# ====== Truy vấn MongoDB ======
def query_mongo(domains, product_ids):
    pipeline = [
        {"$match": {
            "collection": "view_product_detail",
            "product_id": {"$in": product_ids},
        }},
        {"$group": {
            "_id": "$product_id",
            "current_url": {"$first": "$current_url"}
        }}
    ]
    print("📡 Đang truy vấn MongoDB...")
    cursor = collection.aggregate(pipeline, allowDiskUse=True)
    result = [(str(d["_id"]), d.get("current_url", "")) for d in cursor if d.get("current_url")]
    print(f"✅ Truy vấn xong {len(result):,} sản phẩm có URL")
    return result

# ====== Crawl sản phẩm ======
async def fetch_product(session: ClientSession, pid, url, sem):
    async with sem:
        await asyncio.sleep(random.uniform(0.05, 0.25))  # delay nhẹ tránh bị chặn

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                async with session.get(url, timeout=REQUEST_TIMEOUT) as resp:
                    if resp.status != 200:
                        reason = f"HTTP {resp.status}"
                        continue

                    html = await resp.text(errors="ignore")
                    match = re.search(r"react_data\s*=\s*(\{.*?\});", html, re.DOTALL)
                    if not match:
                        raise ValueError("no react_data")

                    json_str = match.group(1)
                    data = json.loads(json_str)

                    product_name = (data.get("name") or data.get("product", {}).get("name") or "").strip()
                    product_type = (data.get("product_type") or "").strip()
                    category_name = (data.get("category_name") or "").strip()
                    price = (data.get("price") or "").strip()

                    if product_name and product_type and category_name and price:
                        return ("ok", pid, product_name, product_type, category_name, url)
                    else:
                        raise ValueError("missing fields")

            except Exception as e:
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(1.2 * attempt)
                    continue
                return ("fail", pid, "", "", "", url, str(e))

# ====== Chạy theo batch ======
async def process_all(docs):
    timeout = ClientTimeout(total=None, sock_connect=15, sock_read=30)
    connector = TCPConnector(limit_per_host=MAX_CONCURRENT, ssl=False, enable_cleanup_closed=True)
    sem = asyncio.Semaphore(MAX_CONCURRENT)

    results, fails = [], []

    async with ClientSession(timeout=timeout, connector=connector) as session:
        total = len(docs)
        for i in range(0, total, BATCH_SIZE):
            batch = docs[i:i + BATCH_SIZE]
            tasks = [fetch_product(session, pid, url, sem) for pid, url in batch]

            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            for r in batch_results:
                if not r or isinstance(r, Exception):
                    continue
                if r[0] == "ok":
                    results.append((r[1], r[2], r[3], r[4], r[5]))
                else:
                    fails.append((r[1], r[5], r[6]))

            print(f"✅ Batch {i//BATCH_SIZE + 1}: {len(results):,} OK | {len(fails):,} lỗi")

    return results, fails

# ====== Hàm chính ======
async def main():
    start_time = time.time()

    resume_mode = os.path.exists(OUTPUT_FILE_WITHOUT)
    domains = read_domains()

    if resume_mode:
        print("🔁 Resume mode: chỉ xử lý sản phẩm lỗi...")
        with open(OUTPUT_FILE_WITHOUT, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            docs = [(r["product_id"], r["current_url"]) for r in reader if r.get("current_url")]
    else:
        product_ids = read_product_ids()
        docs = await asyncio.to_thread(query_mongo, domains, product_ids)

    results, fails = await process_all(docs)

    # --- Ghi kết quả ---
    with open(OUTPUT_FILE_WITH, "a" if resume_mode else "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not resume_mode:
            writer.writerow(["product_id", "product_name", "product_type", "category_name", "current_url"])
        writer.writerows(results)

    with open(OUTPUT_FILE_WITHOUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "current_url", "reason"])
        writer.writerows(fails)

    print(f"\n✅ Hoàn tất: {len(results):,} OK, {len(fails):,} lỗi")
    print(f"⏱️ Tổng thời gian: {time.time() - start_time:.2f} giây")

# ====== Chạy ======
if __name__ == "__main__":
    asyncio.run(main())

