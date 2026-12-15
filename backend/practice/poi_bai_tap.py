"""[MỚI] Ôn tập các bài toán khoảng cách giữa các POI – thuần Python, KHÔNG cần CSDL hay server.

Chạy (đứng trong thư mục backend):   python practice/poi_bai_tap.py

Mỗi POI ở đây là một dict {"id", "name", "zone", "lat", "lng"} cho dễ đọc.
Trong dự án thật, POI là đối tượng Poi (app/models/poi.py) với poi.latitude / poi.longitude,
và hàm khoảng cách nằm ở app/services/poi_service.py (distance_m). Xem tổng hợp trong ../POI.md.
"""
import heapq
import math

# Dữ liệu thử: tọa độ gần giống dữ liệu mẫu (app/core/sample_data.py)
POIS = [
    {"id": 1, "name": "Hổ",          "zone": 1, "lat": 10.7892, "lng": 106.7040},
    {"id": 2, "name": "Sư tử",       "zone": 1, "lat": 10.7895, "lng": 106.7040},
    {"id": 3, "name": "Khỉ",         "zone": 2, "lat": 10.7896, "lng": 106.7062},
    {"id": 4, "name": "Hươu cao cổ", "zone": 3, "lat": 10.7872, "lng": 106.7066},
    {"id": 5, "name": "Hồng hạc",    "zone": 4, "lat": 10.7876, "lng": 106.7034},
    {"id": 6, "name": "Cá sấu",      "zone": 5, "lat": 10.7864, "lng": 106.7049},
]


# =====================================================================
# 1. KHOẢNG CÁCH GIỮA 2 POI
# =====================================================================
def distance_m(a, b):
    """Khoảng cách (mét) bằng công thức PHẲNG (equirectangular) – giống poi_service.distance_m.

    - 1 độ vĩ  ≈ 110 574 m (gần như không đổi).
    - 1 độ kinh ≈ 111 320 m × cos(vĩ độ): kinh tuyến chụm lại khi đi về hai cực,
      nên phải nhân cos của vĩ độ trung bình.
    - Đổi chênh lệch độ ra mét theo 2 trục rồi dùng Pytago: √(dx² + dy²).
    Đủ chính xác trong phạm vi vài km (một sở thú).
    """
    dy = (b["lat"] - a["lat"]) * 110_574
    dx = (b["lng"] - a["lng"]) * 111_320 * math.cos(math.radians((a["lat"] + b["lat"]) / 2))
    return math.hypot(dx, dy)


def haversine_m(a, b):
    """Khoảng cách (mét) bằng công thức HAVERSINE – chuẩn trên mặt cầu bán kính R = 6 371 km.
    Dùng khi hai điểm ở xa nhau (hàng chục km trở lên). Ở sở thú chỉ chênh công thức phẳng vài chục cm."""
    R = 6_371_000
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp, dl = p2 - p1, math.radians(b["lng"] - a["lng"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def find(poi_id):
    """Tìm POI theo id. Không có -> lỗi (trong dự án: NotFoundError -> HTTP 404)."""
    for p in POIS:
        if p["id"] == poi_id:
            return p
    raise ValueError(f"Không có POI {poi_id}")


# =====================================================================
# 2. POI GẦN NHẤT VỚI POI ĐÃ CHỌN  – O(n)
# =====================================================================
def nearest(poi_id):
    """Duyệt một lượt, giữ lại POI có khoảng cách nhỏ nhất.
    Trả (poi, khoảng cách); nếu không có POI nào khác -> (None, inf)."""
    me = find(poi_id)
    best, best_d = None, math.inf      # inf: mọi khoảng cách thật đều nhỏ hơn
    for p in POIS:
        if p["id"] == me["id"]:        # BẮT BUỘC bỏ qua chính nó, nếu không kết quả luôn là nó (0 m)
            continue
        d = distance_m(me, p)
        if d < best_d:
            best, best_d = p, d
    return best, best_d


def nearest_short(poi_id):
    """Cách viết gọn của nearest() bằng min(..., key=...). default=None khi không còn POI khác."""
    me = find(poi_id)
    others = (p for p in POIS if p["id"] != me["id"])
    return min(others, key=lambda p: distance_m(me, p), default=None)


# =====================================================================
# 3. k POI GẦN NHẤT (mặc định k = 2) KÈM KHOẢNG CÁCH  – O(n log n)
# =====================================================================
def k_nearest(poi_id, k=2):
    """Tính khoảng cách tới mọi POI khác -> sắp xếp tăng dần -> lấy k phần tử đầu.
    Sắp theo (khoảng cách, id) để khi bằng nhau thì kết quả vẫn cố định.
    Nếu k lớn hơn số POI còn lại, [:k] chỉ trả về ít hơn, không lỗi."""
    me = find(poi_id)
    others = [(distance_m(me, p), p) for p in POIS if p["id"] != me["id"]]
    others.sort(key=lambda x: (x[0], x[1]["id"]))
    return others[:k]


def k_nearest_heap(poi_id, k=2):
    """Cùng kết quả nhưng dùng heap: O(n log k), nhanh hơn khi n rất lớn mà k nhỏ."""
    me = find(poi_id)
    others = ((distance_m(me, p), p["id"], p) for p in POIS if p["id"] != me["id"])
    return [(d, p) for d, _, p in heapq.nsmallest(k, others)]


# =====================================================================
# BÀI MỞ RỘNG
# =====================================================================
def within_radius(poi_id, radius_m):
    """Các POI nằm trong bán kính R quanh POI đã chọn, gần trước xa sau."""
    return [(d, p) for d, p in k_nearest(poi_id, len(POIS)) if d <= radius_m]


def nearest_in_same_zone(poi_id):
    """POI gần nhất NHƯNG chỉ xét cùng khu – chỉ thêm một điều kiện lọc."""
    me = find(poi_id)
    same = [p for p in POIS if p["id"] != me["id"] and p["zone"] == me["zone"]]
    return min(same, key=lambda p: distance_m(me, p), default=None)


def nearest_to_location(lat, lng):
    """POI gần vị trí GPS của khách. Điểm gốc không phải POI nên không cần loại 'chính nó'."""
    here = {"lat": lat, "lng": lng}
    return min(POIS, key=lambda p: distance_m(here, p), default=None)


def closest_pair():
    """Cặp POI gần nhau nhất toàn sở thú: xét mọi cặp i < j (mỗi cặp 1 lần) – O(n²)."""
    best = (math.inf, None, None)
    for i in range(len(POIS)):
        for j in range(i + 1, len(POIS)):
            d = distance_m(POIS[i], POIS[j])
            if d < best[0]:
                best = (d, POIS[i], POIS[j])
    return best


def can_place(lat, lng, min_m=15, exclude_id=None):
    """Đặt chuồng mới ở (lat, lng) được không: phải cách mọi chuồng khác >= min_m mét.
    Giống poi_service._check_spacing (backend trả 409 nếu vi phạm). exclude_id: bỏ qua chính POI đang sửa."""
    new = {"lat": lat, "lng": lng}
    for p in POIS:
        if p["id"] != exclude_id and distance_m(new, p) < min_m:
            return False, p
    return True, None


def tour(start_id):
    """Lộ trình tham quan THAM LAM (nearest neighbour): từ POI đầu, luôn đi tới POI gần nhất chưa ghé.
    Nhanh và dễ code nhưng KHÔNG chắc là ngắn nhất (bài toán người bán hàng – TSP)."""
    cur = find(start_id)
    left = [p for p in POIS if p["id"] != start_id]
    route, total = [start_id], 0.0
    while left:
        nxt = min(left, key=lambda p: distance_m(cur, p))
        total += distance_m(cur, nxt)
        route.append(nxt["id"])
        left.remove(nxt)
        cur = nxt
    return route, total


def walk_minutes(d_m, speed=1.2):
    """Thời gian đi bộ (phút) với tốc độ người đi bộ khoảng 1,2 m/s."""
    return d_m / speed / 60


def direction(a, b):
    """Hướng đi từ a tới b theo 8 hướng. atan2(dx, dy): 0° = Bắc, 90° = Đông (theo chiều kim đồng hồ)."""
    dy = b["lat"] - a["lat"]
    dx = (b["lng"] - a["lng"]) * math.cos(math.radians(a["lat"]))
    angle = math.degrees(math.atan2(dx, dy)) % 360
    names = ["Bắc", "Đông Bắc", "Đông", "Đông Nam", "Nam", "Tây Nam", "Tây", "Tây Bắc"]
    return names[round(angle / 45) % 8]  # mỗi hướng chiếm 45°


def zone_center(zone_id):
    """Tâm của một khu = trung bình lat/lng các POI trong khu."""
    pts = [p for p in POIS if p["zone"] == zone_id]
    if not pts:
        return None
    return sum(p["lat"] for p in pts) / len(pts), sum(p["lng"] for p in pts) / len(pts)


if __name__ == "__main__":
    tiger, monkey = find(1), find(3)
    print(f"1) Hổ -> Khỉ: phẳng {distance_m(tiger, monkey):.1f} m, haversine {haversine_m(tiger, monkey):.1f} m")
    p, d = nearest(1)
    print(f"2) Gần Hổ nhất: {p['name']} ({d:.1f} m) | cách gọn: {nearest_short(1)['name']}")
    print("3) 2 POI gần Hổ nhất:", [(p["name"], round(d, 1)) for d, p in k_nearest(1, 2)])
    print("   (bản heap)       :", [(p["name"], round(d, 1)) for d, p in k_nearest_heap(1, 2)])
    print("-- Mở rộng --")
    print("Trong 250 m quanh Hổ:", [(p["name"], round(d, 1)) for d, p in within_radius(1, 250)])
    print("Gần Hổ nhất cùng khu:", nearest_in_same_zone(1)["name"])
    print("Gần vị trí GPS (10.7870, 106.7065):", nearest_to_location(10.7870, 106.7065)["name"])
    d, x, y = closest_pair()
    print(f"Cặp gần nhất: {x['name']} - {y['name']} ({d:.1f} m)")
    print("Đặt chuồng sát Hổ (10.78925, 106.7040):", can_place(10.78925, 106.7040)[0])
    route, total = tour(1)
    print(f"Lộ trình từ Hổ: {route}, tổng {total:.0f} m, ~{walk_minutes(total):.0f} phút đi bộ")
    print("Từ Hổ đi Khỉ theo hướng:", direction(tiger, monkey))
    print("Tâm khu 1:", zone_center(1))
