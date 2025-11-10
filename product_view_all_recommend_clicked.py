from pymongo import MongoClient
import IP2Location
import csv

# ====== MongoDB Connection ======
MONGO_URI = "mongodb://adminn:StrongPassword123!@34.142.142.66:27017/?authSource=admin"
DB_NAME = "countly"
COLLECTION_NAME = "summary"
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
# ====== Tạo hoặc chọn database ======
db = client[DB_NAME]

# ====== Tạo hoặc chọn collection ======
collection = db[COLLECTION_NAME]
# Filter data from product_view_all_recommend_clicked → Retrieve viewing_product_id and referrer_url
try:
    product_id_list = list(collection.find({"collection":"product_view_all_recommend_clicked"}, {"collection": 1,"viewing_product_id":1,"referrer_url":1,"_id":0}).limit(500000))
except Exception as e:
    print(f"❌ Lỗi khi lấy IP: {e}")
for item in product_id_list:
        collectionn=item.get("collection") or ""
        viewing_product_idd=item.get("viewing_product_id") or ""
        referrer_urll=item.get("referrer_url") or ""
        print(f"{collectionn}--{viewing_product_idd}--{referrer_urll}")

# with open("product_clicks.csv", "w", newline="", encoding="utf-8") as f:
#     writer = csv.writer(f)
#     writer.writerow(["collection", "viewing_product_id", "referrer_url"])
#     for item in product_id_list:
#         if item.get("collection") == "product_view_all_recommend_clicked":
#             writer.writerow([
#                 item.get("collection") or "",
#                 item.get("viewing_product_id") or "",
#                 item.get("referrer_url") or ""
#             ])
# print("✅ Đã ghi dữ liệu vào file product_clicks.csv")
