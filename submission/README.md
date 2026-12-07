# Day 21 · DMS — bài nộp nhóm LabelKing1 (gói `day21-g01`)

## Phiên bản

| Thành phần | Phiên bản |
|---|---|
| CVAT | Community **2.74.1** (chạy local, `http://localhost:8080`; preflight cảnh báo bản đã thử là 2.75 — không gây lỗi) |
| Toolkit | `dms_lab` **1.1.0** (repo này) |
| Guideline | **dms-lab-v1.1** (`config/taxonomy.v1.1.yaml`, skeleton `bai3-v1+lab-v1.1`) |
| Python / FFmpeg | 3.11.13 / 9.0.2 |
| Định dạng export | `CVAT for video 1.1` (state), `CVAT for images 1.1` (landmark), annotations-only |

## Thành viên và đóng góp

| Thành viên | Vai trò | Đóng góp |
|---|---|---|
| VoDuyThanh (nhóm trưởng) | Annotator A, Report | Gán c1 (task `day21-g01-state-g01-c1`, `day21-g01-landmark-g01-c1`: 3 ảnh tổng hợp + ảnh thật c1r). Sửa các lỗi c1 do check bắt (mắt lệch 140–147, yawn 29 frame). Viết `report.md`, README, gom `submission/`, gắn tag. |
| BuiAnhDung | Annotator B, Annotator độc lập, Data engineer / QC | Gán c2 (state + landmark, gồm c2r). Gán độc lập c1 (`-c1-r2`: video + 3 ảnh tổng hợp) trước khi xem bản của A. Gom ZIP, làm sạch `<owner>`, chạy `normalize`, `check`, `compare --intersect`, viết `qc_input_*.yaml` và chạy `qc`. |
| NguyenMinhHieu | Annotator C, Reviewer / Adjudicator | Gán c3 (state + landmark, gồm c3r). Xem 23 flag lượt 1 trên CVAT, ghi `qc/review_log.csv`, phân xử bất đồng c1 vs c1-r2, điền `qc/qc_form.csv`. |

## Lệnh chạy lại

Chạy từ gốc repo, PowerShell, sau khi giải nén `day21-g01-package.zip` và điền `.env` (không commit).

```powershell
python -m dms_lab prepare --manifest data/manifests/clips.csv --out data/prepared --seed 21
python -m dms_lab preflight --config config/lab.yaml --cvat on        # 0 FAIL, [PASS] CVAT auth

# tạo task (dry-run trước, rồi --apply)
python -m dms_lab create-tasks --clips c1 --apply
python -m dms_lab create-tasks --clips c2 --apply
python -m dms_lab create-tasks --clips c3 --apply
python -m dms_lab create-tasks --clips c1 --replica 2 --apply

# lượt 1
python -m dms_lab export --out exports/before
python -m dms_lab normalize --input exports/before --out work/before
python -m dms_lab check --input work/before --out reports/before     # 23 flag: error 4, review 19

# sau review + sửa trên CVAT
python -m dms_lab export --out exports/after
python -m dms_lab normalize --input exports/after --out work/after
python -m dms_lab check --input work/after --out reports/after       # 5 flag: error 0, review 5

# đồng thuận c1
python -m dms_lab export --replica 2 --out exports/overlap
python -m dms_lab normalize --input exports/overlap --out work/overlap
python -m dms_lab compare --ref work/after --pred work/overlap --intersect --out qc/agreement.json

# quyết định QC + phiếu QC
python -m dms_lab qc --input qc/qc_input_after.yaml --before qc/qc_input_before.yaml --out qc/qc_summary.json
python -m dms_lab qc --form-template qc/qc_form.csv
```

Trước `normalize`, `<owner>` / `<assignee>` trong `annotations.xml` của mọi ZIP đã được làm rỗng (CVAT ghi tên tài khoản và
email ở đó). Tên task, frame và nhãn giữ nguyên. Toàn bộ `normalize`/`check`/`compare` ở trên chạy lại từ đúng các ZIP đã làm sạch
trong `submission/exports/`.

Kiểm tra repo trên máy nhóm: `python -m pytest -q` → 84 passed, 1 skipped (trên Windows cần `PYTHONUTF8=1`, nếu không
`test_report_html_escapes` lỗi đọc file bằng cp1252); `python -m dms_lab demo rehearse --mode offline` → PASS (chỉ chứng
minh pipeline trên fixture tổng hợp, không phải kết quả live).

## Nội dung thư mục

| Đường dẫn | Nội dung |
|---|---|
| `manifest/` | `clips.csv`, `frame_map.csv` của gói g01 (giữ nguyên cột và mã clip) |
| `exports/before/`, `exports/after/` | 6 ZIP annotations-only mỗi lượt (3 state + 3 landmark) |
| `exports/overlap/` | 2 ZIP `-c1-r2` gán độc lập |
| `normalized/` | đầu ra `normalize` từ `exports/after/` |
| `qc/before/`, `qc/after/` | `issues.csv`, `summary.json`, `report.html` mỗi lượt |
| `qc/review_log.csv` | 23 flag lượt 1: 18 fixed, 3 false_positive, 2 unresolved, có quyết định và bằng chứng |
| `qc/agreement.json` | `compare --intersect` c1 (A) vs c1-r2 (bản độc lập) |
| `qc/qc_input_before.yaml`, `qc/qc_input_after.yaml`, `qc/qc_summary.json` | số lỗi đã xác nhận theo tầng và quyết định trước/sau |
| `qc/qc_form.csv` | phiếu QC A1–A8, B1–B7 cho từng clip |
| `report.md` | ca khó, số liệu, phân xử, hạn chế |

Không có ảnh, video, gói đề hay `.env` trong bài nộp. Không làm bonus.
