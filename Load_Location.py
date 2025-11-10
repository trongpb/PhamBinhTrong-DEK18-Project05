from pymongo import MongoClient
import IP2Location
import csv

# ====== MongoDB Connection ======
MONGO_URI = "mongodb://adminn:StrongPassword123!@34.142.142.66:27017/?authSource=admin"
DB_NAME = "countly"
COLLECTION_NAME = "summary"

# File output
output_file = "distinct_ip_location.csv"

# ====== IP2Location DB File ======
BIN_FILE = "IP-COUNTRY-REGION-CITY.BIN"  # tải từ IP2Location

def main():
    # 1. Kết nối MongoDB
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]
        print("✅ Kết nối MongoDB thành công!")
    except Exception as e:
        print(f"❌ Không thể kết nối MongoDB: {e}")
        return

    # 2. Kết nối IP2Location
    try:
        ip2loc = IP2Location.IP2Location(BIN_FILE)
        print("✅ Đã load file IP2Location.")
    except Exception as e:
        print(f"❌ Lỗi khi load file IP2Location: {e}")
        return

    # 3. Thu thập IP distinct
    ip_set = set()
    cursor = collection.find({}, {"ip": 1, "_id": 0}, no_cursor_timeout=True).batch_size(1000)

    count = 0
    for doc in cursor:
        ip_value = doc.get("ip")
        if ip_value:
            ip_set.add(ip_value)
        count += 1
        if count % 100000 == 0:
            print(f"🔎 Đã quét {count} record...")

    cursor.close()
    print(f"✅ Hoàn tất quét MongoDB, có {len(ip_set)} IP distinct.")

    # 4. Xuất ra CSV
    with open(output_file, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["No", "IP", "Country", "Region", "City"])  # header

        for idx, ip_value in enumerate(ip_set, start=1):
            try:
                rec = ip2loc.get_all(ip_value)
                writer.writerow([idx, ip_value, rec.country_long, rec.region, rec.city])
            except Exception as e:
                print(f"⚠️ Lỗi lookup IP {ip_value}: {e}")

    print(f"✅ Xuất xong {len(ip_set)} IP distinct → {output_file}")

if __name__ == "__main__":
    main()
