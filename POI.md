# POI – Tổng hợp cấu trúc và chức năng

POI (Point of Interest) = **vị trí chuồng của một động vật trên bản đồ** sở thú.
Mỗi POI có tọa độ, và theo từng ngôn ngữ (vi / en / zh): tên chuồng, chỉ đường, lời thuyết minh, file mp3.

- Khách (không đăng nhập): xem POI trên bản đồ, nghe thuyết minh (UC02, UC03).
- Admin: thêm / sửa / xóa POI, dịch lời thuyết minh, tạo âm thanh (UC08).

---

## 1. Cơ sở dữ liệu

```
ZONE 1──n ANIMAL 1──0..1 POI 1──n POI_CONTENT n──1 LANGUAGE
```

### Bảng `poi` – thông tin chung (không phụ thuộc ngôn ngữ)

| Cột | Kiểu | Ràng buộc / ý nghĩa |
|---|---|---|
| `id` | INTEGER | Khóa chính, tự tăng |
| `animalId` | INTEGER | FK → `animal.id`, **NOT NULL + UNIQUE** ⇒ mỗi động vật tối đa 1 POI. **RESTRICT**: xóa động vật còn POI → 409 |
| `icon` | VARCHAR(100) | Emoji, vd 🐯 (có thể NULL) |
| `latitude` | NUMERIC(9,4) | CHECK −90..90 |
| `longitude` | NUMERIC(9,4) | CHECK −180..180 |

### Bảng `poi_content` – nội dung theo ngôn ngữ. Khóa chính ghép `(poiId, lang)`

| Cột | Ý nghĩa |
|---|---|
| `poiId` | FK → `poi.id`, **CASCADE**: xóa POI thì nội dung tự xóa theo |
| `lang` | FK → `language.code` (vi, en, zh), RESTRICT |
| `name` | Tên chuồng, bắt buộc |
| `direction` | Chỉ đường |
| `narration` | Lời thuyết minh dạng chữ |
| `narrationSource` | `manual` (admin tự viết) / `auto` (nút Dịch điền vào) – CHECK |
| `audioFile` | `/static/audio/...mp3` **đã lưu**; NULL = chưa có âm thanh. File nháp không bao giờ ghi vào đây |

Ghi chú:
- POI không lưu khu vực: khu lấy qua động vật (`poi → animal.zoneId`). Tên động vật lấy từ `animal_translation`.
- Định nghĩa: `backend/app/models/poi.py`. Migration: `backend/alembic/versions/e55cb57b86f9_init_seminar_schema.py`.
- **Độ chính xác tọa độ (đã chạy thử):** SQLite lưu đủ 6 chữ số, nhưng khi đọc ra SQLAlchemy làm tròn về
  4 chữ số theo `Numeric(9,4)` (~11 m). Ghim lệch khoảng 5 m sau khi lưu; quy tắc 15 m sai vài mét.
  Không mất dữ liệu. Sửa nếu cần: đổi cột sang `Numeric(9,6)` + migration.

---

## 2. Cấu trúc code

Kiến trúc backend: **Router → Service → Repository → Model** (router không truy vấn CSDL trực tiếp).

| Tầng | File | Việc làm |
|---|---|---|
| Model | `backend/app/models/poi.py` | Bảng `Poi`, `PoiContent` (SQLAlchemy) |
| Schema | `backend/app/schemas/poi.py` | Dữ liệu vào/ra (Pydantic): `PoiCreate`, `PoiUpdate`, `PoiPublic`, `PoiListItem`, `PoiAdmin`, `PoiNearest` *(mới)* |
| Router | `backend/app/routers/pois.py` | Endpoint, kiểm tra quyền (`get_optional_admin` / `require_admin`) |
| Service | `backend/app/services/poi_service.py` | Quy tắc nghiệp vụ: 1 POI / động vật, cách nhau ≥ 15 m, xóa mp3 khi sửa lời, POI gần nhất *(mới)*… |
| Repository | `backend/app/repositories/poi_repository.py` | Truy vấn, không commit |
| Dịch vụ ngoài | `backend/app/services/narration_service.py` | Dịch (Google gtx → deep-translator), đọc giọng (edge-tts → gTTS) |
| Test | `backend/tests/test_pois.py` | Test API POI (có `test_nearest_pois` *mới*) |
| Ôn tập | `backend/practice/poi_bai_tap.py` *(mới)* | Các bài toán khoảng cách, thuần Python |

Frontend (`frontend/src/`):

| File | Việc làm |
|---|---|
| `services/api.js` | Mọi lời gọi API POI (`getPois`, `createPoi`, `translateNarration`, `createAudioPreview`…) |
| `pages/admin/AdminPois.jsx` | Bảng POI, tag ngôn ngữ đã có thuyết minh / âm thanh, nút Thêm / Sửa / Xóa |
| `components/admin/PoiFormModal.jsx` | Form 3 tab ngôn ngữ, nút Dịch, Tạo âm thanh → nghe thử → Lưu âm thanh |
| `components/admin/LocationPicker.jsx` | Bấm / kéo ghim trên bản đồ để chọn tọa độ, báo trước nếu gần chuồng khác < 15 m |
| `pages/Map.jsx` | Trang bản đồ khách, lọc theo khu (`?zone=`), chọn sẵn điểm (`?focus=`) |
| `components/map/ZooMap.jsx` | Bản đồ minh họa tự vẽ bằng SVG, chiếu lat/lng vào khung hình |
| `components/map/MapInfoPanel.jsx` | Khung thông tin khi bấm một điểm |
| `components/animals/NarrationPlayer.jsx` | Đọc lời thuyết minh + phát mp3 đã lưu |

---

## 3. API

| Phương thức | Đường dẫn | Ai | Việc làm |
|---|---|---|---|
| GET | `/api/pois?lang=&zone_id=` | Khách / admin | Danh sách POI (khách không thấy POI của động vật đang ẩn) |
| GET | `/api/pois/{id}?lang=` | Khách / admin | Một POI theo ngôn ngữ; 404 nếu không có / đang ẩn |
| GET | `/api/pois/{id}/nearest?k=2&lang=` | Khách / admin | **[MỚI]** k POI gần nhất kèm `distance_m`, gần trước xa sau |
| GET | `/api/pois/{id}/admin` | Admin | POI + nội dung mọi ngôn ngữ (form sửa) |
| POST | `/api/pois` | Admin | Thêm POI |
| PATCH | `/api/pois/{id}` | Admin | Sửa một phần |
| DELETE | `/api/pois/{id}` | Admin | Xóa POI + nội dung + file mp3 |
| POST | `/api/translate` | Admin | Dịch lời thuyết minh sang ngôn ngữ khác (không lưu) |
| POST | `/api/pois/{id}/audio/preview?lang=` | Admin | Tạo mp3 nháp từ lời ĐÃ LƯU |
| GET | `/api/pois/{id}/audio/preview/{draft_id}` | Admin | Nghe thử file nháp |
| PUT | `/api/pois/{id}/audio?lang=` | Admin | Lưu nháp thành file chính |
| DELETE | `/api/pois/{id}/audio?lang=` | Admin | Xóa mp3 đã lưu |

Mã lỗi (lỗi nghiệp vụ trả `{"detail": "..."}` tiếng Việt):
400 ngôn ngữ không hỗ trợ / đang tắt · 404 không tìm thấy · 409 động vật đã có POI, vị trí trùng < 15 m ·
422 dữ liệu sai (tọa độ, thiếu ngôn ngữ mặc định, chưa có lời thuyết minh, k ngoài 1..20) · 503 dịch vụ dịch / giọng đọc lỗi.

---

## 4. Quy tắc nghiệp vụ (poi_service.py)

1. **Thêm POI:** động vật phải tồn tại (404), chưa có POI (409), ngôn ngữ hợp lệ,
   **bắt buộc có nội dung ở ngôn ngữ mặc định** (422), cách mọi chuồng khác ≥ 15 m (409).
2. **Sửa POI:** nội dung gửi lên thay bản cùng ngôn ngữ (chưa có thì thêm).
   Lời thuyết minh **đổi** mà đang có mp3 → xóa file, `audioFile = NULL`. File chỉ xóa **sau khi** commit CSDL.
3. **Xóa POI:** nội dung xóa theo (CASCADE), file mp3 bị xóa. Động vật vẫn còn.
4. **Khách đọc POI:** chọn nội dung theo thứ tự ngôn ngữ đang chọn → ngôn ngữ mặc định → bản bất kỳ (`_pick`).
5. **Ẩn động vật** (`available = false`) → POI của nó biến mất với khách, admin vẫn thấy.

### Luồng thuyết minh và âm thanh

```
Nhập lời (1 ngôn ngữ) → [Dịch]  POST /api/translate      → bản dịch, CHƯA lưu
                      → [Lưu POI] POST / PATCH /api/pois → ghi poi_content
                      → [Tạo âm thanh] POST .../audio/preview?lang=
                            → app/audio_drafts/<poiId>_<lang>_<uuid>.mp3 (ngoài static: khách không mở được)
                      → [Nghe thử] GET .../audio/preview/{draft_id} (cần token)
                      → [Lưu âm thanh] PUT .../audio?lang=
                            → chuyển sang app/static/audio/, ghi audioFile, xóa file cũ → khách nghe được
```
File nháp không lưu sẽ tự bị dọn sau 1 giờ.

---

## 5. Bài toán khoảng cách POI

Code đầy đủ, chạy được: `backend/practice/poi_bai_tap.py` (`python practice/poi_bai_tap.py` trong thư mục `backend`).

### 5.1 Khoảng cách giữa 2 POI

| Công thức | Ý tưởng | Dùng khi |
|---|---|---|
| **Phẳng** (dự án dùng, `poi_service.distance_m`) | `dy = Δlat × 110 574`, `dx = Δlng × 111 320 × cos(vĩ độ TB)`, `d = √(dx² + dy²)` | Phạm vi vài km |
| **Haversine** | Khoảng cách trên mặt cầu R = 6 371 km | Khoảng cách xa |

Vì sao nhân `cos(vĩ độ)`: kinh tuyến chụm lại về hai cực, 1 độ kinh ngắn dần. Ở sở thú hai công thức chênh ~0,2 m.

### 5.2 POI gần nhất – O(n)
Duyệt một lượt, giữ khoảng cách nhỏ nhất. **Phải bỏ qua chính nó** (nếu không, kết quả luôn là nó, 0 m).

### 5.3 k POI gần nhất – O(n log n)
Tính khoảng cách tới mọi POI khác → sắp xếp theo `(khoảng cách, id)` → lấy k phần tử đầu.
`heapq.nsmallest` cho O(n log k) khi n lớn, k nhỏ.

Trong dự án: `GET /api/pois/{id}/nearest?k=2` (*mới*) – `poi_service.nearest_pois`.
Kết quả với dữ liệu mẫu (file ôn tập): gần Hổ nhất là Sư tử 33,2 m; 2 POI gần nhất: Sư tử 33,2 m, Hồng hạc 188,7 m.

### 5.4 Bài mở rộng (đều có trong file ôn tập)

| Bài | Hàm | Ý tưởng |
|---|---|---|
| POI trong bán kính R | `within_radius` | Lọc `d ≤ R`, sắp gần → xa |
| Gần nhất cùng khu | `nearest_in_same_zone` | Thêm điều kiện lọc `zone` |
| Gần vị trí GPS của khách | `nearest_to_location` | Điểm gốc không phải POI → không cần bỏ "chính nó" |
| Cặp gần nhau nhất toàn sở thú | `closest_pair` | Mọi cặp `i < j`, O(n²) |
| Đặt chuồng mới được không | `can_place` | Còn POI nào < 15 m → không (giống `_check_spacing`) |
| Lộ trình tham quan | `tour` | Tham lam: luôn tới POI gần nhất chưa ghé – không chắc ngắn nhất (TSP) |
| Thời gian đi bộ | `walk_minutes` | `d / 1,2 m/s` |
| Hướng đi (8 hướng) | `direction` | `atan2(dx, dy)`: 0° Bắc, 90° Đông, mỗi hướng 45° |
| Tâm một khu | `zone_center` | Trung bình lat/lng các POI trong khu |

### 5.5 Trường hợp biên hay bị hỏi
- POI đã chọn không tồn tại → 404.
- Chỉ có 1 POI → không có POI gần nhất (`None` / danh sách rỗng); k > số POI còn lại → trả ít hơn k, không lỗi.
- Hai POI cách đều → sắp theo `(d, id)` để kết quả cố định.
- Quên loại chính nó → luôn trả chính nó, 0 m.
- Khách không được thấy POI của động vật đang ẩn → lọc trước khi tính (`list_with_animal`).
- Tọa độ trùng → khoảng cách 0; dự án chặn bằng quy tắc ≥ 15 m.
- Vì sao không tính khoảng cách bằng SQL: SQLite không chắc có `cos` / `sqrt` → lấy dữ liệu lên Python rồi tính.

---

## 6. Code mới thêm (đánh dấu `[MỚI]` trong comment)

| File | Thêm gì |
|---|---|
| `backend/practice/poi_bai_tap.py` | File ôn tập: khoảng cách, POI gần nhất, k gần nhất, 9 bài mở rộng |
| `backend/app/schemas/poi.py` | `PoiNearest` = `PoiListItem` + `distance_m` |
| `backend/app/services/poi_service.py` | `_poi_distance`, `nearest_pois` |
| `backend/app/routers/pois.py` | `GET /api/pois/{poi_id}/nearest` |
| `backend/tests/test_pois.py` | `test_nearest_pois`: sắp gần → xa, không chứa chính nó, khớp cách tính tay, POI ẩn, 404, 422 |

Chạy test: trong `backend`, `python -m pytest -q` → 39 test đều qua.

Ví dụ gọi:
```
GET http://127.0.0.1:8000/api/pois/1/nearest?k=2&lang=vi
→ [ { "id": ..., "name": "...", "animal_name": "...", "distance_m": ..., ... }, { ... } ]   (gần trước, xa sau)
```
