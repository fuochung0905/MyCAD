# Clean Architecture Command Guide - MyCAD Studio

Tài liệu này hướng dẫn chuẩn thiết kế **Clean Architecture cho các Lệnh CAD (CAD Commands)** trong hệ thống MyCAD Studio.

---

## 1. Triết Lý Thiết Kế 3 Tầng Cho Mỗi Lệnh (3-Tier Modular Command)

Mỗi lệnh trong hệ thống CAD được đóng gói thành một thư mục độc lập đặt tại `commands/<tên_lệnh>/`. Trong thư mục này, trách nhiệm được phân tách hoàn toàn thành 3 thành phần theo đúng chuẩn **Single Responsibility Principle (SRP)** và **Dependency Inversion**:

```
commands/<tên_lệnh>/
├── __init__.py                      # Facade Package Re-export
├── <tên_lệnh>_geometry_builder.py  # 1. Tính toán hình học thuần túy (Geometry Builder)
├── <tên_lệnh>_command.py           # 2. Thực thi lệnh & Quản lý giao dịch (CADCommand Executor)
└── <tên_lệnh>_interaction.py       # 3. Điều khiển tương tác người dùng (Interactive Jig)
```

```mermaid
flowchart LR
    subgraph Presentation["Tầng Tương Tác (UI / Viewport)"]
        Jig["<tên_lệnh>_interaction.py<br/>(CADJig Controller)"]
    end

    subgraph Application["Tầng Lệnh (Use Cases)"]
        Command["<tên_lệnh>_command.py<br/>(CADCommand Executor)"]
    end

    subgraph Domain["Tầng Hình Học (Domain & Kernel)"]
        Builder["<tên_lệnh>_geometry_builder.py<br/>(Geometry Builder)"]
        Kernel["OpenCASCADE (OCCT) / KernelBridge"]
    end

    Jig -->|1. Nhận sự kiện chuột & dispatch| Command
    Command -->|2. Gọi tính toán hình học| Builder
    Builder -->|3. Dựng B-Rep / Mesh| Kernel
    Command -->|4. Thêm đối tượng vào| CADDocument
```

---

## 2. Chi Tiết Vai Trò Của Từng Thành Phần

### A. Geometry Builder (`<tên_lệnh>_geometry_builder.py`)
* **Vai trò:** Chịu trách nhiệm 100% về tính toán hình học, giải tích, và tạo lưới (MeshData / B-Rep TopoDS_Shape).
* **Quy tắc:**
  - Hoàn toàn độc lập với Qt/UI và không truy xuất trực tiếp `CADDocument`.
  - Kết nối với `KernelBridge` / `OcctEngine` hoặc sinh Mesh thuần túy.
  - Tọa độ đỉnh Mesh trả về theo chuẩn tọa độ WCS hoặc Local tùy theo bản chất của lệnh.

### B. Command Executor (`<tên_lệnh>_command.py`)
* **Vai trò:** Kế thừa từ `CADCommand`, chịu trách nhiệm thực thi giao dịch trên tài liệu bản vẽ (`CADDocument`).
* **Quy tắc:**
  - Quản lý vòng đời đối tượng `CADObject` (tạo mới, thêm vào tài liệu, gán Layer, màu sắc).
  - Triển khai `execute()`, `undo()`, `redo()`.
  - Đảm bảo **vị trí đối tượng chính xác**: Đối với các lệnh tạo khối B-Rep từ OpenCASCADE (như `SWEEP`, `LOFT`), tọa độ đỉnh đã nằm trong WCS theo đúng đường dẫn (`path`), nên thuộc tính `position` của `CADObject` phải đặt là `(0, 0, 0)` để tránh bị cộng dồn vị trí hai lần (Double Offset).

### C. Interactive Jig (`<tên_lệnh>_interaction.py`)
* **Vai trò:** Kế thừa từ `CADJig`, quản lý máy trạng thái (State Machine) khi người dùng tương tác trong Viewport 3D:
  - Hiển thị thông báo hướng dẫn từng bước trên thanh Command Prompt.
  - Hover highlight đối tượng hợp lệ.
  - Bắt điểm thông minh (OSNAP / DUCS).
  - Khi hoàn thành (Click hoặc nhấn Enter), tự động khởi tạo Command tương ứng và gửi tới `CommandManager.execute()`.

### D. Package Exporter (`__init__.py`)
* Xuất khẩu sạch sẽ các class đại diện:
```python
from .<tên_lệnh>_geometry_builder import <Tên>GeometryBuilder
from .<tên_lệnh>_command import <Tên>Command
from .<tên_lệnh>_interaction import <Tên>Jig

__all__ = ["<Tên>GeometryBuilder", "<Tên>Command", "<Tên>Jig"]
```

---

## 3. Cấu Trúc Thư Mục Kiểm Thử (Unit Tests)

Tương ứng với mỗi nhóm lệnh, thư mục `tests/commands/` chứa các kịch bản kiểm thử độc lập:
```
tests/commands/
├── __init__.py
├── test_sweep_clean.py           # Kiểm thử tính toán B-Rep Pipe và lệnh Sweep
├── test_extrude_revolve_clean.py # Kiểm thử Extrude và Revolve
├── test_primitives_clean.py      # Kiểm thử Box, Cylinder, Sphere, Line, Circle, Arc
└── test_modify_boolean_clean.py  # Kiểm thử Move, Union, Subtract, Intersect, Fillet
```

Chạy kiểm thử nhanh toàn bộ các lệnh qua terminal:
```bash
pytest tests/commands/ -v
```

---

## 4. Danh Sách Các Lệnh Đã Được Chuyển Đổi Theo Chuẩn Mới

| Lệnh | Thư mục | Geometry Builder | Command Executor | Interactive Jig |
| :--- | :--- | :--- | :--- | :--- |
| **SWEEP** | `commands/sweep/` | `SweepGeometryBuilder` | `SweepCommand` | `SweepJig` |
| **EXTRUDE** | `commands/extrude/` | `ExtrudeGeometryBuilder` | `ExtrudeCommand` | `ExtrudeJig` |
| **REVOLVE** | `commands/revolve/` | `RevolveGeometryBuilder` | `RevolveCommand` | `RevolveJig` |
| **LOFT** | `commands/loft/` | `LoftGeometryBuilder` | `LoftCommand` | `LoftJig` |
| **LINE** | `commands/line/` | `LineGeometryBuilder` | `CreateLineCommand` | `LineJig` |
| **CIRCLE** | `commands/circle/` | `CircleGeometryBuilder` | `CreateCircleCommand` | `CircleJig` |
| **ARC** | `commands/arc/` | `ArcGeometryBuilder` | `CreateArcCommand` | `ArcJig` |
| **BOX** | `commands/box/` | `BoxGeometryBuilder` | `CreateBoxCommand` | `BoxJig` |
| **CYLINDER** | `commands/cylinder/` | `CylinderGeometryBuilder` | `CreateCylinderCommand` | `CylinderJig` |
| **SPHERE** | `commands/sphere/` | `SphereGeometryBuilder` | `CreateSphereCommand` | `SphereJig` |
| **MOVE** | `commands/move/` | `MoveGeometryBuilder` | `MoveCommand` | `MoveJig` |
| **BOOLEAN** | `commands/boolean/` | `BooleanGeometryBuilder` | `UnionCommand`, `SubtractCommand`, `IntersectCommand` | `BooleanJig` |
| **FILLET** | `commands/fillet/` | `FilletGeometryBuilder` | `FilletEdgeCommand` | `FilletEdgeJig` |

---

## 5. Khắc Phục Hiện Tượng Giật Lag Khi Tạo Solid Từ Sweep

1. **Tối ưu hóa Thao Tác Chuột & Điều Hướng (Orbit / Pan):**
   - Sự kiện `mouseMoveEvent` trong `viewport.py` được tối ưu: Khi người dùng đang thực hiện Orbit (xoay góc nhìn) hoặc Pan (trượt góc nhìn), hệ thống lập tức cập nhật góc camera và trả về ngay, **hoàn toàn bỏ qua các phép tính OSNAP / DUCS / Raycast nặng nề**.
2. **Khắc phục Độ trễ Bắt điểm (OSNAP Latency):**
   - Với các đối tượng 3D Solid có hàng nghìn đỉnh/cạnh sau khi tessellate B-Rep, hàm `find_nearest_osnap` tự động lấy mẫu các đỉnh quan trọng thay vì duyệt tuần tự hàng nghìn điểm bằng Python loop, giúp con trỏ chuột di chuyển đạt 60+ FPS ổn định.
3. **Sửa Lỗi Lệch Vị Trí Sweep:**
   - Trong `SweepCommand`, `position` của khối Solid được thiết lập chuẩn về `(0, 0, 0)` do đỉnh hình học OpenCASCADE đã nằm chính xác trên quỹ đạo đường dẫn WCS, triệt tiêu hoàn toàn lỗi lệch vị trí gấp đôi trước đó.
4. **Sửa Lỗi Selection Bắt Profile & Path:**
   - `SweepJig` bổ sung raycast đa tầng + spatial fallback, kèm highlight màu sắc và thông báo rõ ràng cho từng bước:
     * Bước 1: Click chọn đường Profile (Circle, Arc, Rectangle...) -> Thông báo OK đã nhận Profile.
     * Bước 2: Click chọn đường Path -> Tự động kiểm tra tính hợp lệ và gọi `SweepCommand` tạo khối 3D Solid hoàn chỉnh.
