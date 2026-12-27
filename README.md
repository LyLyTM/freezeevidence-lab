# freezeevidence-lab

Mô phỏng exact (số hữu tỉ `Fraction`, thư viện chuẩn thuần) **đóng
băng bằng chứng ngữ cảnh khi phát hành dữ liệu vị trí phụ thuộc ngữ
cảnh: tập ngữ cảnh khả thi đã hiệu chỉnh (conformal) gắn cố định với
mỗi bản ghi, chỉ phát hành khi mọi ngữ cảnh trong tập đều cho phép —
thắng dự đoán điểm và ngữ cảnh lúc yêu cầu ở đâu, và giới hạn của
chính nó nằm ở đâu** — lấy cảm hứng từ paper *Freeze the Evidence:
Bounding Sensitive-Record Exposure in Context-Dependent Release of
Mobile Location Data* (Tran Thanh Lam Nguyen, Minh Hau Do,
arXiv:2612.40818, nộp 24/12/2026, https://arxiv.org/abs/2612.40818).

> **Phạm vi trung thực:** lab này chỉ đọc abstract của paper. Nó
> **không** tái lập 34 trace ExtraSensory, số 58 bản ghi "ở nhà" lộ
> với bằng chứng đóng băng so 416 dự đoán điểm từng bản ghi và 543
> ngữ cảnh lúc yêu cầu cho toàn khoảng, tái hiệu chỉnh 52→20 nhưng
> lộ 3 bản ghi ngoài tập lỗi gốc, hay giới hạn phản hồi conformal
> thích ứng giảm 46,5–52,2 điểm phần trăm số bản ghi được phép trả
> trong 5 phút (cuối cùng nhận 87,1–92,1%) của tác giả. Khẳng định
> trong abstract — bản ghi ở nhà chỉ lộ khi tập gốc đã loại trừ
> "nhà"; conformal thích ứng chặn số lỗi như vậy dưới dịch chuyển
> phân phối tuỳ ý nếu giới hạn số miss đang chờ phản hồi đúng —
> được lab kiểm tra định tính bằng một quần thể tự hình thức hoá,
> mọi tham số ghi rõ trong code.

## Mô hình

- 4 ngữ cảnh: `home` (nhạy cảm, cấm phát hành vô điều kiện), `work`,
  `transit`, `public`; prior 2/5, 3/10, 1/10, 1/5. Mỗi bản ghi mang
  tập đóng băng `S`: với xác suất `1−alpha` tập phủ ngữ cảnh thật
  `c`, với xác suất `alpha` nó miss (`c ∉ S`, lỗi conformal); mỗi
  ngữ cảnh khác được đưa vào độc lập với xác suất `q` (độ rộng tập).
  Mặc định `alpha=1/10`, `q=1/2`.
- Chính sách: **frozen** (phát hành iff `home ∉ S`), **point** (dự
  đoán điểm đúng 3/4, phát hành iff dự đoán ≠ home), **interval**
  (một ngữ cảnh suy luận lúc yêu cầu cho toàn khoảng quyết định mọi
  bản ghi), **oracle**, phát hành tất cả. Tái hiệu chỉnh = rút lại
  tập độc lập với `(alpha, q)` mới. Census đủ 16 loại tập con; tối
  ưu chi phí `exposure + lambda·withheld` exact (ngưỡng posterior,
  kiểm chứng brute-force 2^16). Conformal thích ứng (ACI) trên dòng
  miss bằng DP exact trên trạng thái alpha; miss tương quan dùng
  chung một lần hỏng hiệu chỉnh; giới hạn phản hồi chặn số bản ghi
  được phép trả mỗi vòng.
- Chỉ số: exposure `P(phát hành ∧ home)`, utility `P(phát hành ∧
  không home)`, tỉ lệ trả lời, `P(home | đã phát hành)`, khối lượng
  bản ghi được phép nhưng bị giữ lại (withheld).

## Phát hiện chính (exact, alpha=1/10, q=1/2 trừ khi ghi khác)

- **Đóng băng chặn exposure đúng bằng alpha, không hơn.** Bản ghi ở
  nhà được phát hành iff tập miss, nên `P(phát hành | home) = alpha`
  exact với mọi `q`, exposure `= alpha·P(home) = 1/25`. Dự đoán điểm
  (đúng 3/4) exposure 1/10 — gấp 2,5 lần; ngữ cảnh toàn khoảng
  (`P(ngữ cảnh lúc yêu cầu = home)=1/5`) exposure 8/25 — gấp 8 lần,
  và `P(home | đã phát hành)` của nó bằng đúng prior 2/5: gộp khoảng
  xoá sạch thông tin từng bản ghi. Đổi lại frozen giữ lại 3/10 bản
  ghi được phép (utility 3/10 so oracle 3/5), point chỉ giữ 1/20.
- **Yêu cầu lặp là nơi đóng băng thắng tuyệt đối.** Kẻ tấn công nhắm
  một bản ghi ở nhà và hỏi lặp: frozen đứng yên 1/10 ở mọi số lần
  hỏi (quyết định tất định theo bản ghi); suy luận lại mỗi lần hỏi
  leo 19/100 (2 lần) → ~0,6513 (10 lần) → ~0,9948 (50 lần); dự đoán
  điểm hỏi lại leo 7/16 → ~0,9437 (10 lần). Trên 1.000 bản ghi ở nhà
  bị nhắm: frozen lộ 100, point 250, interval 800.
- **Độ rộng tập mua utility, không mua an toàn.** Exposure không đổi
  1/25 khi `q` đi 0→1, nhưng utility sụp 3/5→0 và `P(home | đã phát
  hành)` *tăng* 1/16→1: tập càng rộng, hồ sơ được phát hành càng
  nhỏ và càng đậm đặc lỗi miss. Ở `q=1` mọi bản ghi phát hành đều là
  ở nhà. Utility cũng không phụ thuộc alpha — alpha chỉ điều khiển
  exposure, `q` chỉ điều khiển utility, hai núm tách rời exact.
- **Tập rỗng được phát hành với posterior bằng prior.** Census 16
  loại tập: `S=∅` có `P(home|S)=2/5` (không thông tin) nhưng quy tắc
  frozen phát hành nó, trong khi giữ lại `S={home,work,public}` với
  posterior 18/41 và cả tập đầy đủ posterior 2/5. Hệ quả: **quy tắc
  frozen không tối ưu chi phí ở bất kỳ lambda nào** (kiểm chứng
  lambda từ 1/100 tới 10; tối ưu là ngưỡng posterior). Ở lambda=1/5
  tối ưu exposure 3/100, withheld 13/40 so frozen 1/25 và 3/10; ở
  lambda=1/20 tối ưu là không phát hành gì cả. Bảo đảm của đóng
  băng là cấu trúc (chặn theo từng bản ghi, bất biến theo số lần
  hỏi), không phải tối ưu kỳ vọng.
- **Tái hiệu chỉnh dời nạn nhân chứ không xoá nạn nhân.** Giảm alpha
  một nửa (1/10→1/20): exposure 1/25→1/50 nhưng 9/500 khối lượng
  (45% exposure mới) là bản ghi ở nhà *an toàn dưới tập cũ* bị lộ
  dưới tập mới — ngoài tập lỗi gốc, đúng hiện tượng abstract báo
  (52→20 nhưng lộ 3 bản ghi mới). Chỉ thu hẹp `q` (1/2→1/4, alpha
  giữ nguyên): exposure không đổi nhưng churn hai chiều đều 9/250 —
  90% khối lượng exposure đổi chủ. Thu hẹp `q` đồng thời tăng alpha
  1/5: utility tăng 3/10→9/20 nhưng exposure gấp đôi 2/25.
- **Miss tương quan: cùng kỳ vọng, đuôi khác hẳn.** 34 bản ghi ở nhà,
  alpha=1/10: kỳ vọng lộ 17/5 cả hai chế độ; miss độc lập
  `P(lộ ≥1)≈0,9722`, `P(lộ cả 34)=10^-34`; một lần hỏng hiệu chỉnh
  dùng chung `P(lộ ≥1)=P(lộ cả 34)=1/10`, phương sai gấp 34 lần.
  Chặn số lỗi kỳ vọng không nói gì về kịch bản lộ toàn bộ.
- **ACI dưới dịch chuyển phân phối.** Dòng 100 bản ghi, mục tiêu
  alpha=1/10, dịch chuyển +3/10 từ bước 50 (DP exact): không dịch
  chuyển kỳ vọng miss ≈10,0 (gamma=1/100) nhưng gamma lớn 1/5 tự
  hại ≈11,97 ngay cả khi không dịch chuyển (kẹp alpha ở 0 bất đối
  xứng). Có dịch chuyển: miss sau dịch chuyển ≈17,10/16,04/16,95
  theo gamma=1/100, 1/20, 1/5 so 20 nếu không thích ứng — thích ứng
  cắt khoảng 1/5 số miss thừa, alpha cuối kỳ vọng sụp về
  0,006–0,035 (tập phình rộng, utility trả giá).
- **Giới hạn phản hồi trả giá bằng độ trễ.** Mô hình hoá cách điệu:
  lô 100 bản ghi được phép, ngân sách 48/vòng, 2 vòng → trả ngay
  12/25 (giảm 52 điểm phần trăm so không giới hạn), cuối cùng
  24/25 — cùng bậc độ lớn abstract báo (giảm 46,5–52,2 điểm trong
  5 phút, cuối cùng 87,1–92,1%), nhưng đây là số học ngân sách tự
  đặt, không phải tái lập workload của tác giả.

## Chạy

```bash
python3 -m unittest discover -s tests   # 17 test
python3 benchmarks/run_benchmarks.py    # 10 bảng exact, ~1 giây
```

Thư viện chuẩn thuần, không phụ thuộc ngoài.

## English summary

Exact rational (`Fraction`, stdlib-only) simulation of
frozen-evidence context-dependent location release, inspired by
arXiv:2612.40818 (abstract only; the authors' ExtraSensory traces and
numbers are not reproduced). Four contexts, a calibrated frozen set
per record (miss rate alpha, width q), release iff home is absent
from the set. Findings: frozen exposure is exactly alpha·P(home)
for every width q, while point prediction leaks 2.5x and
whole-interval request-time context 8x; repeated targeted requests
never grow frozen exposure (stays alpha) but re-inference climbs to
~0.65 in 10 requests; set width buys utility, not safety, and
worsens P(home|released); the empty set is released at prior
posterior, so the frozen rule is cost-optimal for no lambda — its
guarantee is structural, not expectational; recalibration moves
victims (45% of the halved exposure is newly exposed records);
correlated calibration failure keeps the mean but makes
all-records exposure probability alpha instead of alpha^t; exact-DP
adaptive conformal cuts post-shift misses by about a fifth while
large step sizes self-harm even without shift.
