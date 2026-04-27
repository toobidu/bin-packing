# Training pipeline cho GA Solver

## Tại sao gọi là "training" khi GA không có model?

GA không học weights như neural network. "Training" ở đây gồm 2 việc offline trước khi deploy:

1. **Hyperparameter tuning** — tìm `GAConfig` (population_size, mutation_rate, …) tốt nhất bằng Optuna trên dataset benchmark.
2. **Validation** — đo utilization% của solver trên tập instance khác nhau (xe tải, máy bay narrowbody, lower deck) để biết solver mình đạt mức nào.

Output cuối cùng là 1 file `best_config.json`. Production GA sẽ load file này khi khởi động.

## Cấu trúc

```
training/
├── synthetic_generator.py   # Sinh instances (40-150 kiện hàng / instance)
├── tune_hyperparams.py      # Optuna TPE sampler + median pruner
├── benchmark_runner.py      # Đánh giá config trên 4 container types
└── results/
    ├── instances_v1.json
    ├── tuning_instances.json
    ├── benchmark_instances.json
    ├── optuna_study.db
    ├── best_config.json
    └── benchmark_<timestamp>.json
```

## Workflow

### Bước 1 — sinh dataset (1 lần)

```bash
python -m training.synthetic_generator
```

Tạo `results/instances_v1.json` với 50 instances, kích thước 40-120 kiện mỗi instance.

### Bước 2 — tune hyperparameters

```bash
# Quick (~10-20 phút, đủ cho dev iteration)
python -m training.tune_hyperparams --trials 30 --eval-instances 5 --gens-cap 80

# Production tuning (~4-8 tiếng, chạy qua đêm)
python -m training.tune_hyperparams --trials 200 --eval-instances 12 --gens-cap 150 --workers 4
```

Optuna study lưu vào SQLite (`optuna_study.db`) — có thể Ctrl+C rồi resume sau bằng cách gọi lại lệnh.

Khi xong, file `results/best_config.json` được ghi với GAConfig tốt nhất.

### Bước 3 — benchmark với config đã tune

```bash
python -m training.benchmark_runner --instances 30
```

Output bảng tổng kết theo từng loại container:

```
Container             util mean    util max     placed%      time s
truck_6m                  72.43%      81.20%       98.4%       3.41
truck_12m                 78.91%      85.66%       99.1%       6.20
airplane_narrow           65.30%      74.80%       92.5%      18.50
airplane_wide             69.12%      77.40%       95.8%      22.10
```

Và file `results/benchmark_<timestamp>.json` chứa metrics chi tiết per-instance.

## Loading config trong production

```python
import json
from app.solver.genetic_algorithm import GAConfig, GeneticAlgorithm

with open("training/results/best_config.json") as f:
    raw = json.load(f)
raw["seed"] = None  # production không cần seed cố định
config = GAConfig(**raw)
ga = GeneticAlgorithm(config=config)
```

## Container bất kỳ

3 cách định nghĩa container:

```python
# 1. Hộp chữ nhật (xe tải, container ISO)
from app.solver import RectangularContainer
c = RectangularContainer(length_cm=600, width_cm=240, height_cm=240, max_weight_kg=10_000)

# 2. Voxel hoá từ hàm "điểm có nằm trong không"
from app.solver import VoxelContainer
c = VoxelContainer.from_implicit(
    bounds_cm=(400, 250, 200),
    inside_fn=lambda x, y, z: (z - 125)**2 + (y - 100)**2 <= 100**2,  # ống tròn
    voxel_size_cm=10.0,
)

# 3. Có sẵn cho khoang máy bay
from app.containers.airplane_cargo import build_narrowbody_cargo, build_widebody_lower_deck
c = build_narrowbody_cargo(voxel_size_cm=10.0)
```

**Lưu ý voxel size**: 10 cm là điểm cân bằng. Nhỏ hơn (5 cm) → chính xác hơn nhưng GA chậm 4-8x do collision check tốn hơn. Lớn hơn (20 cm) → nhanh nhưng có thể "thiếu" 5-10% volume hữu dụng vì voxel rìa bị loại.

## Tuning đang đo gì?

`tune_hyperparams.py` tìm GAConfig maximize **mean utilization%** trên N instance random. Container dùng để tune là xe tải 6m × 2.4m × 2.4m (kích thước phổ biến nhất ở VN). Config tune được sẽ generalize tốt cho các container khác — không cần tune riêng cho từng loại trừ khi distribution kiện hàng khác hẳn.

Search space:

| Param | Range |
|---|---|
| population_size | 40-200 (step 10) |
| mutation_rate | 0.02-0.35 |
| crossover_rate | 0.55-0.98 |
| elite_size | 1-20 |
| tournament_size | 2-10 |
| stagnation_limit | 20-80 |
| insert_mutation_prob | 0.0-1.0 |

Median pruner cắt sớm các trial tệ sau 2 instance đầu tiên → tiết kiệm ~30-40% thời gian.
