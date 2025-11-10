from pymongo import MongoClient
import csv
from tqdm import tqdm  # Thanh tiến độ (pip install tqdm)

# ====== MongoDB Connection ======
MONGO_URI = "mongodb://adminadmin:StrongPassword123!@34.45.158.57:27017/?authSource=admin"
DB_NAME = "countly"
COLLECTION_NAME = "summary"

# File output
output_file = "view_product_detail.csv"

def main():
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]
        print("✅ Đã kết nối MongoDB")
    except Exception as e:
        print(f"❌ Lỗi kết nối MongoDB: {e}")
        return

    try:
        # Không dùng list() — chỉ lấy con trỏ (cursor)
        cursor = collection.find(
            {"collection": "view_product_detail"},
            {"_id": 0},
            no_cursor_timeout=True,  # Giữ cursor không timeout trong quá trình đọc lâu
            batch_size=1000          # Lấy từng lô 1000 document
        )
        print("📥 Đang truy vấn dữ liệu lớn từ MongoDB...")
    except Exception as e:
        print(f"❌ Lỗi khi truy vấn: {e}")
        return

    try:
        first_doc = next(cursor, None)
        if not first_doc:
            print("⚠️ Không có dữ liệu phù hợp!")
            return

        fieldnames = list(first_doc.keys())

        with open(output_file, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            writer.writerow(first_doc)
            count = 1

            # Duyệt phần còn lại (stream)
            for doc in tqdm(cursor, desc="💾 Xuất CSV", unit=" dòng"):
                writer.writerow(doc)
                count += 1

        print(f"✅ Đã xuất {count} dòng ra file: {output_file}")

    except Exception as e:
        print(f"❌ Lỗi khi ghi CSV: {e}")

    finally:
        cursor.close()
        client.close()

if __name__ == "__main__":
    main()
