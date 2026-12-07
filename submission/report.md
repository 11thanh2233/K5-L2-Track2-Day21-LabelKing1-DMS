# Báo cáo Day 21 · DMS — nhóm LabelKing1 (g01)

Phạm vi: 3 clip tổng hợp (g01-c1/c2/c3, 480 frame, 30 fps), 12 ảnh landmark (9 tổng hợp + 3 ảnh LaPa), 1 bản gán độc lập
c1 (`-r2`). Guideline dms-lab-v1.1, CVAT 2.74.1 local, dms_lab 1.1.0.

## 1. Cách làm

- Mỗi người tạo task của clip mình bằng `create-tasks` (dry-run rồi `--apply`), gán trên CVAT, Save, export annotations-only.
- Trạng thái mắt: so độ cao khe mắt ở từng frame với lúc mở hẳn. c1: mở ≈ 22 px, nửa ≈ 14 px (mi che ~50 % → `half`), nhắm
  là một vạch ≈ 6 px (`closed`). Biên sự kiện được đếm bằng tay theo n = end − start + 1.
- Landmark ảnh tổng hợp: điểm đặt trên tâm nét vẽ (lông mày, viền mi, viền môi), chia đều theo bề ngang như §4.3, rồi chồng
  điểm lên ảnh phóng to để soát thứ tự ID và trái/phải theo ảnh.
- Ảnh LaPa: ước lượng vị trí bằng MediaPipe Face Mesh chạy hoàn toàn trên máy (không gửi ảnh ra ngoài), ánh xạ 478 → 50 điểm
  theo ID Bài 3, rồi đặt trạng thái điểm theo vùng bị che.

## 2. Ca khó và cách gán

| Clip / frame | Bằng chứng | Nhãn |
|---|---|---|
| c1 18–33, 278–293 | hai mắt nhắm đúng 16 frame | `eyes_closed` true, false ở 34 / 294 |
| c1 331–359 | miệng há rộng 29 frame | `mouth=yawn`, `yawn_event=false` (thiếu 1 frame so với ≥ 30) |
| c1 140–147 | mắt trái theo ảnh nhắm, mắt phải mở | `eye=unknown`, `review_reason=asymmetric`, `can_review` |
| c1 468–479 | nhắm đến frame cuối, 12 frame | true + `partial_event` → công cụ ghi `pending`, không tính positive |
| c1 71–109 | miệng mở/khép lặp lại | `talk`, không phải yawn |
| c2 20–30 | điện thoại trong tay, mắt vẫn nhìn thẳng | `gaze=road` (thấy điện thoại ≠ nhìn điện thoại) |
| c2 55–79 | cúi đầu, nhìn xuống đùi | `head=down`, `gaze=other` |
| c2 118–125 | chỉ thấy gáy, không còn vùng mặt | track `outside`, không nối event qua đoạn này |
| c2 267–295 | cúi nhìn điện thoại 29 frame | `gaze=phone`, `phone_event=false` |
| c3 15–29 | nhắm 15 frame = 0,5 s | `eyes_closed_event=false` (cần > 0,5 s) |
| c3 70–99, 349–381 | khẩu trang | `mouth=occluded`, `yawn_event=unknown`, `occlusion` |
| c3 127–135 | ảnh nhoè | mắt/gaze `unknown`, `review_reason=blur` |
| c3 164–177 | tay che mắt trái | `eye_left=occluded` → `eye=occluded`, event mắt `unknown` |
| c3 217–246 | kính râm | hai mắt `occluded`, gaze `unknown` |
| c3 282–311 | ngáp đủ 30 frame | `yawn_event` true, false ở 312 |
| ảnh c3_f00095 / f00170 / f00217 | khẩu trang / tay / kính râm | môi outside+mask, mũi 12–13 occluded; mattrai occluded+hand; hai mắt outside+sunglasses |

## 3. Số liệu trước / sau

| | Lượt 1 (`before`) | Lượt 2 (`after`) |
|---|---|---|
| Flag `check` | 23 (blocker 0, error 4, review 19) | 5 (error 0, review 5) |
| Tầng frame state | 46 / 1440 = 3,19 % | 0 / 1440 = 0 % |
| Tầng điểm landmark | 16 / 600 = 2,67 % | 0 / 600 = 0 % |
| Tầng event | 3 / 7 = 42,9 % | 0 / 4 = 0 % |
| Quyết định `qc` | **Hold** (chưa phân xử overlap; tầng event > 10 % nên dù có reference vẫn là Rework) | **Release** |

Lỗi thật của lượt 1: 3 event ngắn hơn ngưỡng bị đặt true (yawn 29 f, phone 29 f, eyes_closed 15 f), mắt lệch c1 140–147 gán
`eye=closed`, c2 118–125 gán `unknown` không lý do thay vì `outside`, c3 70–99 thiếu `can_review`, ảnh c3_f00217 thiếu
`visibility_reason`. 5 flag còn lại sau khi sửa là ca đúng guideline: 1 event `pending` ở biên clip và 4 `VISIBILITY_MIN` trên cụm
bị che (tay, mặt nghiêng, kính râm) — ghi `false_positive` hoặc `unresolved` trong `review_log.csv` kèm bằng chứng.
Mẫu số giữ riêng từng tầng, không cộng frame với điểm hay event.

## 4. Đồng thuận và phân xử (c1 vs c1-r2)

`compare --intersect`: 480 frame, 5 frame lệch (1,04 %); `eye` agreement 0,989, κ = 0,964; `mouth` 1,0; event F1 = 1,0
(18–33 vs 16–33, tIoU 8/9, lệch biên 2 frame < 3); landmark 150/150 điểm trong dung sai, NME 0,0016.

| Bất đồng | A | r2 | Phân xử |
|---|---|---|---|
| frame 16–17 | half | closed | khe mắt còn ≈ 14 px trên 22 px → mi che ~50 % → **half**; event bắt đầu 18 |
| frame 34–35, 230 | half | open | cùng mức 14 px → **half** |
| p13 chóp mũi (3 ảnh) | cuối nét dọc | đáy cánh mũi (+3 px) | giữ cuối nét dọc; lệch trong ±5 px |
| p0/p4/p5/p9 | tâm đầu nét lông mày | mép ngoài nét (±4,5 px) | giữ tâm nét; trong dung sai |

Agreement ≠ accuracy: hai bản cùng một quy trình đo nên mức đồng thuận cao không chứng minh nhãn đúng gold.
Các trường không đổi trong c1 (`head`, `gaze`, `phone_event`) có κ = 0 vì chỉ có một lớp, không phải bất đồng.

## 5. Hạn chế

- **Ảnh LaPa**: vị trí là ước lượng của MediaPipe chạy local, chưa chỉnh tay từng điểm; ánh xạ 478 → 50 do nhóm tự chọn nên
  điểm mi ở ¼/½/¾ và môi trong có thể lệch chuẩn LaPa. c2r: mắt sau kính râm để `occluded` (giữ vị trí ước lượng) thay vì
  `outside` như §4.3 vì §4.4 coi outside là sai vị trí — ghi `unresolved`, cần giảng viên xác nhận.
- **Lựa chọn còn tranh luận**: c2 162–180 và 211–228 (quay đầu sang phải theo ảnh) gán `gaze=mirror`, có thể là `side`;
  c2 118–125 chọn `outside` dù đầu vẫn trong khung; c3 127–135 vẫn gán `mouth=closed` dù ảnh nhoè.
- **Đo pixel**: landmark tổng hợp lệch vài pixel tuỳ cách hiểu "đầu nét" và "chóp mũi"; biên half/closed phụ thuộc ngưỡng
  20 %/80 % áp lên ảnh hoạt hình.
- **QC**: chỉ c1 có bản độc lập; quyết định Release chỉ áp cho mẫu đã kiểm, không phải tuyên bố sản phẩm. Số lỗi lượt 2 = 0
  nghĩa là không còn lỗi đã biết, không phải đã so với gold. Media là tổng hợp (`synthetic_rgb`, c2 `simulated_gray`, không phải NIR).
