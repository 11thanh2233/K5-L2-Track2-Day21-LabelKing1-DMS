# Nộp bài Day 21 · DMS

## Tên repo

Nhóm nộp một **fork public** của [repo đề](https://github.com/VinUni-AI20k/K5-Track2-Day21-DMS). Dùng tên theo mẫu
`K5-<LevelHoacLop>-Track2-DAY21-<TenNhom>-DMS`. Dùng mã Level/lớp của ca học và tên nhóm viết liền, không dấu.
Ví dụ với lớp L3, nhóm 03 dùng `K5-L3-Track2-DAY21-Nhom03-DMS`. [Quy ước chung](https://docs.google.com/document/d/1B8_fm3z2rF3puF3ehDucY5ZThoDqWEu2QV7tPaaq13g/edit)

## Hạn và kênh nộp

Hạn nộp là **23:59 ngày làm lab, giờ Việt Nam (UTC+7)**. Nhóm trưởng nộp link fork public có tag
`day21-submission` tại mục Day 21 trên LMS. Coach chấm commit mà tag trỏ tới tại thời điểm chốt bài.

## Tệp cần nộp

Gom các tệp sau trong `submission/`.

| Tệp hoặc thư mục | Nội dung |
|---|---|
| `README.md` | Lệnh chạy lại, phiên bản CVAT, toolkit và guideline, phân vai và đóng góp của từng thành viên. |
| `manifest/` | `clips.csv` và `frame_map.csv` từ gói nhóm. Giữ tên cột và mã clip. |
| `exports/before/` và `exports/after/` | Mỗi thư mục có 6 ZIP annotations-only, gồm 3 state và 3 landmark. Giữ tên ZIP theo task. |
| `exports/overlap/` | 2 ZIP annotations-only của task c1 gán độc lập, đuôi `-r2`. |
| `normalized/` | Toàn bộ đầu ra của `normalize` chạy từ `exports/after/`. |
| `qc/before/` và `qc/after/` | `issues.csv`, `summary.json`, `report.html` của từng lượt. |
| `qc/review_log.csv` | Ít nhất 3 flag khác nhau có trạng thái, quyết định và bằng chứng. |
| `qc/agreement.json`, `qc/qc_form.csv`, `qc/qc_summary.json` | Kết quả `compare --intersect`, phiếu QC và quyết định trước/sau kèm lý do và mẫu số theo tầng. |
| `report.md` | 1–2 trang ghi ca khó, số liệu trước/sau, cách phân xử và hạn chế. |
| `bonus/` | Nếu làm bonus, đặt mã, test và kết quả thực nghiệm tại đây. |

## Kiểm ZIP trước khi chuẩn hóa

Trước khi chạy `normalize`, kiểm tra từng ZIP chỉ có nhãn. CVAT có thể ghi tên tài khoản và email trong
`annotations.xml`. Trên bản ZIP dùng để làm bài, bỏ giá trị email và tên thật trong `<owner>` hoặc `<assignee>` nếu có.
Giữ tên task, số frame và nhãn. Chạy lại `normalize`, `check` và `compare` từ đúng các ZIP đã làm sạch.

## Gom bài

Chạy các lệnh từ gốc repo sau khi hoàn tất [quy trình thực hành](STUDENT_LAB.md#5-quy-trình-bắt-buộc).
Nếu nộp lại, cập nhật cả export lẫn kết quả sinh ra từ export đó. Kiểm tra và bỏ ZIP cũ khỏi `submission/` nếu đã thay tên tệp.

### Windows PowerShell

```powershell
New-Item -ItemType Directory -Force -Path 'submission/manifest','submission/exports','submission/normalized','submission/qc' | Out-Null
Copy-Item -LiteralPath 'data/manifests/clips.csv','data/manifests/frame_map.csv' -Destination 'submission/manifest'
Copy-Item -LiteralPath 'exports/before','exports/after','exports/overlap' -Destination 'submission/exports' -Recurse -Force
Copy-Item -Path 'work/after/*' -Destination 'submission/normalized' -Force
Copy-Item -LiteralPath 'reports/before','reports/after' -Destination 'submission/qc' -Recurse -Force
Copy-Item -LiteralPath 'qc/review_log.csv','qc/agreement.json','qc/qc_form.csv','qc/qc_summary.json' -Destination 'submission/qc'
```

### macOS hoặc Linux

```bash
mkdir -p submission/manifest submission/exports submission/normalized submission/qc
cp data/manifests/{clips.csv,frame_map.csv} submission/manifest/
cp -R exports/{before,after,overlap} submission/exports/
cp -R work/after/. submission/normalized/
cp -R reports/{before,after} submission/qc/
cp qc/{review_log.csv,agreement.json,qc_form.csv,qc_summary.json} submission/qc/
```

Viết `submission/README.md` và `submission/report.md`. So danh sách tệp Git chuẩn bị commit với bảng trên.
Ảnh, video, `.env` và gói đề ở lại trên máy.

```sh
git add -- submission
git diff --cached --name-only
```

Khi danh sách đúng, chạy:

```sh
git commit -m "Day 21 submission"
git push
git tag day21-submission
git push origin day21-submission
```

Mở fork trên GitHub và kiểm tra tag trỏ đúng commit vừa nộp. Nếu nộp lại trước hạn, push commit mới, rồi cập nhật
tag bằng `git tag -f day21-submission` và `git push --force origin day21-submission`. Kiểm tra lại tag sau khi push.
Nộp link fork public ở mục Day 21 trên LMS.
