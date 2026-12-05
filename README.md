# Day 21 — DMS Annotation & Quality Lab

Repo học viên + gói demo giảng viên cho Day 21 (Driver Monitoring System: gán nhãn trạng thái/sự kiện và 50 điểm mốc
khuôn mặt, kiểm tra chất lượng trước khi release).

| Tài liệu | Dành cho |
|---|---|
| [STUDENT_LAB.md](STUDENT_LAB.md) | đề bài nhóm, guideline nhãn, quy trình, nộp bài, rubric, bonus |
| [INSTRUCTOR_RUNBOOK.md](INSTRUCTOR_RUNBOOK.md) → [demo/INSTRUCTOR_RUNBOOK.md](demo/INSTRUCTOR_RUNBOOK.md) | kịch bản demo 60 phút, lệnh, câu hỏi + đáp án |
| [demo/QUICK_REFERENCE.md](demo/QUICK_REFERENCE.md), [demo/PREFLIGHT_CHECKLIST.md](demo/PREFLIGHT_CHECKLIST.md) | cue card, checklist trước giờ dạy |
| [demo/REAL_MEDIA_RUNBOOK.md](demo/REAL_MEDIA_RUNBOOK.md) | demo trên dữ liệu thật (plan v1.2): acquire, inspect, prepare, pre-label, review, verify-real R01–R09 |
| [demo/REAL_CLASS_SCRIPT.md](demo/REAL_CLASS_SCRIPT.md) | kịch bản 60 phút trình chiếu trên clip thật, lệnh, câu hỏi + đáp án |
| [fixtures/README.md](fixtures/README.md) | fixture tổng hợp sạch/lỗi để luyện đọc flag |
| [AGENTS.md](AGENTS.md) | quy tắc cho coding agent |
| [BLOCKERS.md](BLOCKERS.md) | những gì chưa thể nghiệm thu và vì sao |
| [TEST_RESULTS.md](TEST_RESULTS.md) | kết quả test/rehearsal đã chạy thật |

Repo gốc: https://github.com/VinUni-AI20k/K5-Track2-Day21-DMS. Mỗi nhóm fork thành repo public của nhóm và nộp bài
bằng repo đó (STUDENT_LAB.md mục 2, 6).

Lời giải mẫu, gold của các nhóm, sinh đề theo seed bí mật và chấm tự động nằm ở repo riêng **day21-dms-lab-coach**
(không phát cho học viên).

## Bắt đầu theo vai trò

| Bạn là | Đọc | Việc đầu tiên |
|---|---|---|
| Học viên | [STUDENT_LAB.md](STUDENT_LAB.md) | fork repo này thành repo **public** của nhóm (nộp bài bằng repo đó), cài CVAT trên máy mình, nhận `day21-gXX-package.zip`, giải nén ở gốc repo, làm theo mục 2–6 |
| Giảng viên (demo) | [demo/INSTRUCTOR_RUNBOOK.md](demo/INSTRUCTOR_RUNBOOK.md), [demo/PREFLIGHT_CHECKLIST.md](demo/PREFLIGHT_CHECKLIST.md) | clone repo này vào `day21-dms-lab/` và repo coach (private) vào `day21-dms-lab-coach/` cạnh nhau, `python -m coach.demo_build` (render media demo), rồi `demo preflight` / `provision` |
| Giảng viên (dữ liệu thật) | [demo/REAL_MEDIA_RUNBOOK.md](demo/REAL_MEDIA_RUNBOOK.md), [demo/REAL_CLASS_SCRIPT.md](demo/REAL_CLASS_SCRIPT.md) | root private `../instructor_private/demo`, `demo verify-real` |
| Lab coach | README của repo **day21-dms-lab-coach** | phát gói nhóm có sẵn, chấm bài |

## Dữ liệu và quyền

Video và phần lớn ảnh trong lab là **tổng hợp**: một tài xế hoạt hình do nhóm giảng dạy render sẵn và phát trong gói của
nhóm, không có người thật, `modality=synthetic_rgb` hoặc `simulated_gray` (không bao giờ gọi là NIR). Nhờ vậy gold chính
xác tuyệt đối và được phép phân phối. Mỗi nhóm có thêm 3 ảnh mặt người thật nguyên bản từ dataset công khai **LaPa**
(giấy phép: phi thương mại, cho phép giảng dạy), kèm `data/ATTRIBUTION.md`; chỉ dùng trong bài lab, không phát lại.
Repo không chứa và không tự tải dữ liệu khuôn mặt thật. Manifest `clips.csv` bắt buộc có `license_id` và
`permission_ref`; thiếu quyền → `NO_PERMISSION` (blocker). Không commit `.env`, phiếu đồng ý hay tên thật.

## Môi trường đã kiểm thử

| Thành phần | Phiên bản |
|---|---|
| macOS 26 (Darwin 25.5), Apple Silicon | |
| Python | 3.12.13 (conda) và venv mới từ `requirements.txt` |
| FFmpeg / ffprobe | Homebrew (cần cho `prepare`, không cần cho `normalize/check`) |
| CVAT Community | **2.75.1** (Docker Compose, localhost:8080) |
| Chrome | dùng cho `scripts/ui_smoke_qc01.py` và `scripts/ui_show_check.py` (tuỳ chọn, Playwright 1.65) |

Không cần GPU, Node hay Nuclio. Windows/Linux: code chỉ dùng `pathlib` và Python thuần, nhưng **chưa chạy thử** trên hai hệ
này (ghi trong BLOCKERS).

## Cài đặt nhanh

```bash
python -m venv .venv
source .venv/bin/activate                 # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cp .env.example .env                      # CVAT_HOST, CVAT_TOKEN (hoặc CVAT_USER/CVAT_PASSWORD cho sandbox)
python -m dms_lab preflight --config config/lab.yaml
python -m pytest -q
```

Luồng của học viên (slide 63). Mỗi thành viên chạy CVAT trên máy mình và tự tạo task cho phần việc của mình. Gói nhóm
không chứa task ID:

```bash
unzip day21-gXX-package.zip                # tạo data/manifests, data/prepared, data/README_day21-gXX.md (data/ bị .gitignore)
python -m dms_lab preflight --config config/lab.yaml
python -m dms_lab prepare --manifest data/manifests/clips.csv --out data/prepared --seed 21   # chỉ kiểm, không tải gì
python -m dms_lab create-tasks --clips c1             # dry-run: xem task sẽ tạo (annotator A; B dùng c2, C dùng c3)
python -m dms_lab create-tasks --clips c1 --apply     # tạo state task c1 + landmark task (ảnh của c1 + ảnh thật c1r)
# Trên CVAT của bạn: annotate, Save
python -m dms_lab export --out exports/before            # annotations-only các task trong data/manifests/tasks.json
python -m dms_lab normalize --input exports/before --out work/before
python -m dms_lab check --input work/before --out reports/before
```

Người gán độc lập dùng `create-tasks --clips c1 --replica 2 --apply` và `export --replica 2`. Data engineer gom zip export
của cả nhóm vào một thư mục rồi chạy `normalize`/`check` trên bản gộp (STUDENT_LAB.md mục 5). Mọi lệnh ghi lên CVAT
dry-run mặc định, chỉ chạm tiền tố `day21-*`.

## CLI

| Lệnh | Việc | Ghi |
|---|---|---|
| `preflight` | Python, deps, ffmpeg, schema, label JSON đồng bộ YAML, CFR30/step 1, manifest, media, CVAT | chỉ đọc; exit 0 = pass |
| `labels` | sinh `config/cvat_*_labels.json` từ YAML | không hard-code ID server |
| `prepare` | kiểm hash/CFR của media trong gói nhóm, trích anchor, ghi `frame_map.csv` | idempotent, không ghi đè raw, không tải mạng |
| `create-tasks` | tạo/dùng lại project + task tiền tố `day21-demo`/`day21-gXX`; `--clips c1` = task của một thành viên (state + landmark của clip đó), `--replica 2` = bản overlap | dry-run mặc định; `--apply`; không trùng, không xoá; chạy nhiều lần trên cùng CVAT thì gộp vào `tasks.json` |
| `export` | tải annotations-only mọi task trong `tasks.json` | chỉ đọc phía server; không ghi đè file |
| `normalize` | XML/zip CVAT → `states/landmarks/faces/events/unknown.csv` + `normalization_report.json` | fail-closed khi không map được frame |
| `check` | luật QC nền → `issues.csv`, `summary.json`, `report.html` | exit 0 / 2 (blocker) / 1 (lỗi chạy); `--rule`, `--format` |
| `compare` | chỉ số giữa hai thư mục chuẩn hóa (đồng thuận hoặc so reference) | `--intersect` cho phần overlap |
| `qc` | Release / Hold / Rework từ số lỗi đã xác nhận theo tầng (`--before` cho before/after, `--out`); `--form-template` sinh phiếu QC | mẫu số từng tầng riêng |
| `demo prepare/preflight/provision/reset/rehearse/compare` | workflow giảng viên | xem runbook |
| `demo acquire/inspect-media/verify-real` | dữ liệu thật cho demo (root private ngoài git) | dry-run mặc định; xem demo/REAL_MEDIA_RUNBOOK.md |

Luật QC nền: `SCHEMA_ENUM, MISSING_FIELD, DUPLICATE_POINT_ID, MISSING_POINT_ID, INVALID_COORD, BAD_GROUP,
OUT_OF_FRAME_VISIBLE, BAD_FRAME_MAP, MISSING_DRIVER, NO_PERMISSION, OUTSIDE_REASON, VISIBILITY_MIN, EVENT_RANGE,
EVENT_DURATION, EVENT_OVERLAP, EVENT_UNKNOWN, EVENT_STATE_CONFLICT, EYE_AGGREGATE_MISMATCH` + `UNKNOWN_NO_REASON,
REVIEW_FLAG, MULTIPLE_DRIVER, EXPORT_COVERAGE, EXPORT_CONFLICT, DELETED_FRAME`. Mỗi issue có ID ổn định
(rule + clip + face + frame + point + field), không chứa ảnh hay token; HTML được escape.

## Hành vi CVAT 2.75.1 đã kiểm chứng (dùng trong adapter)

* Export `CVAT for video 1.1`: frame trong XML là frame tuyệt đối của task, kể cả khi export từng job (`<meta><job>` có
  `start_frame/stop_frame`); frame bị xoá chỉ biến mất (không có cờ) → normalizer ghi `DELETED_FRAME`, không forward-fill;
  sau keyframe `outside` các frame bị bỏ qua.
* Keyframe `outside` vẫn mang giá trị thuộc tính trước đó; export lặp lại thuộc tính bất biến (`role`, `driver_id`) trên từng box.
* Skeleton ở shape mode giữ `outside`/`occluded` từng điểm và `group_id`; điểm outside vẫn có tọa độ vô nghĩa → normalizer
  ghi null.
* Import `CVAT 1.1` rồi export lại cho dữ liệu chuẩn hóa giống hệt (rehearse D03), trừ cờ keyframe nội bộ.
* URL UI `/tasks/<task>/jobs/<job>?frame=<n>` mở đúng frame (đọc mã `annotation-page.tsx` và kiểm bằng trình duyệt).
* Tạo issue: `POST /api/issues {job, frame, position, message}` (dùng trong lời giải bonus D ở repo coach).

## Cấu trúc

```text
config/        lab.yaml, taxonomy.v1.1.yaml, skeleton50.yaml, cvat_*_labels.json (sinh), sources.example.yaml
dms_lab/       CLI + truth (cấu trúc dữ liệu), prepare, cvat_api/adapter/build/xml, normalize, base_checks, report, metrics, qc, demo
               student_extensions/ (giao diện bonus, không có thuật toán)
demo/          gói demo giảng viên: config, manifests, snapshots, offline, expected, runbook (runs/ bị ignore)
fixtures/      fixture tổng hợp public + expected
tests/         T01–T05, T09–T17, T20–T21, T24–T26 + unit; test live bật bằng DMS_LIVE=1
scripts/       ui_smoke_qc01.py, ui_show_check.py, prelabel_mediapipe.py
examples/      output mẫu thật của demo offline
```

## Sao lưu và an toàn

* `normalize`/`check` không bao giờ sửa export gốc.
* Lệnh ghi lên CVAT (`create-tasks`, `demo provision`, `demo reset`) đều dry-run mặc định, chỉ chạm tên `day21-*`;
  `demo reset` sao lưu trạng thái hiện tại vào `demo/backups/` trước khi ghi và kiểm lại sau khi ghi.
* Token đọc từ env/.env, không ghi log. Báo cáo không chứa ảnh.
* `data/`, `exports/`, `work/`, `reports/`, `qc/`, `submission/` nằm trong `.gitignore`: gói nhóm có ảnh LaPa (không được phát
  lại). Repo của nhóm là public để lab coach chấm: chỉ commit `submission/` (nhãn dạng text, không ảnh; xem STUDENT_LAB.md mục 2, 6).

## Giới hạn

Schema v1.1 là đề xuất cần giảng viên duyệt; media tổng hợp không đại diện cho NIR/khuôn mặt thật; checker chỉ báo flag,
không đo accuracy (`accuracy: not_evaluated`). Chi tiết: [BLOCKERS.md](BLOCKERS.md).
