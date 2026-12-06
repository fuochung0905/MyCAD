# Kiến Trúc Clean Architecture - MyCAD Studio

Tài liệu này định nghĩa cấu trúc phân tầng chuẩn **Clean Architecture** (Kiến trúc Sạch - Robert C. Martin / Uncle Bob) được áp dụng toàn diện cho dự án CAD (**MyCAD Studio**).

---

## 1. Sơ Đồ Phân Tầng Clean Architecture (The Dependency Rule)

Mọi sự phụ thuộc mã nguồn đều tuân thủ nghiêm ngặt **Quy tắc Phụ thuộc một chiều (Dependencies point inward)**: Các tầng bên ngoài phụ thuộc vào tầng bên trong, tầng bên trong hoàn toàn độc lập và không biết gì về tầng bên ngoài.

```mermaid
flowchart TD
    subgraph Layer4["Tầng 4: Presentation Layer (UI)"]
        UI_VP["ui/viewport/<br/>(CADViewport, ViewCube, Controls)"]
        UI_Panels["ui/panels/<br/>(Ribbon, Console, Properties)"]
        UI_Views["ui/views/<br/>(DrawingTabs, Layouts, Overlay)"]
        UI_Main["ui/main_window.py<br/>(MainWindow Orchestrator)"]
    end

    subgraph Layer3["Tầng 3: Application Layer (Use Cases)"]
        Commands["commands/<br/>(CommandManager, Primitives, Booleans)"]
        Interaction["core/interaction/<br/>(EntityJigs, DrawJigs, DraftingSettings)"]
    end

    subgraph Layer2["Tầng 2: Core Domain Layer (Entities & Rules)"]
        Domain_Doc["core/domain/document.py<br/>(CADDocument, CADObject, Layer)"]
        Domain_Geo["core/domain/geometry.py<br/>(MeshData, Primitives, Math)"]
    end

    subgraph Layer1["Tầng 1: Infrastructure Layer (Drivers & Hardware)"]
        Infra_IO["core/infrastructure/autocad_loader.py<br/>(DXF/DWG File I/O)"]
        Infra_GPU["core/infrastructure/gpu_mesh.py<br/>(OpenGL VBO/VAO Buffers)"]
        Infra_Bridge["core/infrastructure/cpp_bridge.py<br/>(OpenCASCADE & C++ OCCT Engine)"]
        Infra_Plugin["core/infrastructure/plugin_manager.py<br/>(Dynamic .tx/.dll Plugins)"]
    end

    Layer4 --> Layer3
    Layer3 --> Layer2
    Layer1 --> Layer2
```

---

## 2. Chi Tiết 4 Tầng Kiến Trúc

### Tầng 1: Domain Layer (Thực Thể Nghiệp Vụ Cốt Lõi)
* **Vị trí:** [`core/domain/`](file:///d:/Admin/Projects/CAD/MyCAD/core/domain)
* **Đặc tính:** **100% Độc lập**, không phụ thuộc Qt, không phụ thuộc OpenGL, chỉ sử dụng Python thuần và NumPy.
* **Thành phần:**
  - `document.py`: `CADDocument`, `CADObject`, `CADLayer`, `BlockRecord` - đại diện cho bản vẽ và đối tượng 3D/2D.
  - `geometry.py`: `MeshData`, thuật toán tạo hình học cơ sở (Box, Cylinder, Sphere, Line, Arc, Circle, Torus...).

### Tầng 2: Application Layer (Các Ca Sử Dụng & Lệnh Người Dùng)
* **Vị trí:** [`commands/`](file:///d:/Admin/Projects/CAD/MyCAD/commands) & [`core/interaction/`](file:///d:/Admin/Projects/CAD/MyCAD/core/interaction)
* **Đặc tính:** Thực thi logic nghiệp vụ CAD khi người dùng thao tác, hỗ trợ Undo/Redo và xem trước trực quan (Rubber-band preview).
* **Thành phần:**
  - `commands/`: Triển khai mẫu thiết kế **Command Pattern**:
    - `command_manager.py`: Quản lý ngăn xếp Undo/Redo và Transaction.
    - `primitive_commands.py`: Tạo hình khối (Box, Cylinder, Line, Polyline, Circle, Rectangle...).
    - `solid_commands.py`: Các phép toán 3D Solid (Extrude, Revolve, Boolean Union/Subtract/Intersect).
    - `modify_commands.py`: Biến đổi đối tượng (Move, Rotate, Scale, Mirror, Erase).
  - `core/interaction/`:
    - `jig.py`: Cơ chế **AutoCAD EntityJig & DrawJig** quản lý máy trạng thái (State Machine) khi vẽ chuột thời gian thực.
    - `drafting_settings.py`: Ràng buộc con trỏ (OSNAP, Dynamic UCS / F6, Ortho / F8, Polar / F10, Grid Snap / F9).

### Tầng 3: Infrastructure Layer (Hạ Tầng, Phần Cứng & Bên Thứ Ba)
* **Vị trí:** [`core/infrastructure/`](file:///d:/Admin/Projects/CAD/MyCAD/core/infrastructure)
* **Đặc tính:** Chịu trách nhiệm giao tiếp với hệ điều hành, tệp tin, GPU và thư viện C++ ngoài.
* **Thành phần:**
  - `autocad_loader.py` & `dxf_sync/`: Đọc và ghi tệp tin chuẩn công nghiệp DWG/DXF.
  - `gpu_mesh.py`: Quản lý bộ đệm GPU (OpenGL VBO/VAO) để render 60 FPS mượt mà.
  - `cpp_bridge.py` & `kernel_bridge.py`: Giao tiếp C++ ODA Drawings SDK và lõi hình học Open CASCADE (OCCT).
  - `lod.py` & `frustum.py`: Phân cấp chi tiết (Level of Detail) và loại bỏ đối tượng ngoài tầm nhìn (Frustum Culling).
  - `plugin_manager.py`: Nạp module mở rộng `.tx` động qua lệnh `APPLOAD`.

### Tầng 4: Presentation Layer (Giao Diện Người Dùng - UI)
* **Vị trí:** [`ui/`](file:///d:/Admin/Projects/CAD/MyCAD/ui)
* **Đặc tính:** Xây dựng trên nền tảng PySide6 (Qt) kết hợp Modern Dark Theme chuẩn AutoCAD 2027.
* **Thành phần:**
  - `ui/viewport/`:
    - `viewport.py`: Khung nhìn 3D OpenGL hiệu năng cao, hỗ trợ 10 Visual Styles và Auto-UCS.
    - `viewcube.py`: Khối xoay 3D ViewCube tương tác 26 hướng.
    - `viewport_controls.py`: Menu trong khung nhìn `[-] [View] [Style]` và biểu tượng trục toạ độ 3D `UCSICON`.
    - `viewport_container.py`: Bố cục chia khung nhìn (Single, 2 Vertical, 2 Horizontal, 4 Equal).
  - `ui/panels/`:
    - `ribbon.py`: Thanh công cụ Ribbon đa tab (Home, 3D Tools, Visualize, Parametric).
    - `console_widget.py`: Dòng lệnh AutoCAD Console với tự động gợi ý lệnh (Autocomplete).
    - `properties_palette.py`: Bảng thuộc tính đối tượng thời gian thực.
    - `feature_tree.py`: Cây lịch sử tính năng mô hình.
  - `ui/views/`:
    - `drawing_tabs.py`: Quản lý các tab bản vẽ đang mở.
    - `layout_tabs.py` & `layout_view.py`: Quản lý không gian mô hình (Model) và không gian giấy in (Paper Space / Layouts).
    - `loading_overlay.py`: Hoạt ảnh xoay tiến trình khi nạp bản vẽ lớn.
  - `ui/dialogs/`:
    - `appload_dialog.py`: Hộp thoại quản lý và nạp ứng dụng `.tx`.
  - `ui/main_window.py`: Cửa sổ trung tâm lắp ghép các thành phần giao diện.

---

## 3. Cấu Trúc Thư Mục Sau Khi Tái Tổ Chức (Clean Root)

```text
d:\Admin\Projects\CAD\MyCAD\
├── main.py                   # Điểm khởi chạy chính của ứng dụng
├── run_cad.bat               # Kịch bản 1-click khởi động ứng dụng
├── ARCHITECTURE.md           # Tài liệu kiến trúc chuẩn Clean Architecture
├── commands/                 # Tầng Application: Command Pattern (Clean Architecture Modular)
│   ├── base_command.py       # CADCommand Base Class
│   ├── command_manager.py    # Undo/Redo & Transaction Manager
│   ├── sweep/                # Lệnh SWEEP: Builder + Command + Jig
│   ├── extrude/              # Lệnh EXTRUDE: Builder + Command + Jig
│   ├── revolve/              # Lệnh REVOLVE: Builder + Command + Jig
│   ├── loft/                 # Lệnh LOFT: Builder + Command + Jig
│   ├── line/                 # Lệnh LINE: Builder + Command + Jig
│   ├── circle/               # Lệnh CIRCLE: Builder + Command + Jig
│   ├── arc/                  # Lệnh ARC: Builder + Command + Jig
│   ├── box/                  # Lệnh BOX: Builder + Command + Jig
│   ├── cylinder/             # Lệnh CYLINDER: Builder + Command + Jig
│   ├── sphere/               # Lệnh SPHERE: Builder + Command + Jig
│   ├── move/                 # Lệnh MOVE: Builder + Command + Jig
│   ├── boolean/              # Lệnh UNION, SUBTRACT, INTERSECT: Builder + Command + Jig
│   ├── fillet/               # Lệnh FILLETEDGE: Builder + Command + Jig
│   ├── primitive_commands.py # Facade tương thích ngược
│   ├── solid_commands.py     # Facade tương thích ngược
│   └── modify_commands.py    # Facade tương thích ngược
├── core/                     # Tầng Core: Domain & Infrastructure
│   ├── domain/               # Tầng Domain Entities thuần tuý (No UI)
│   │   ├── document.py       # CADDocument, CADObject, Layer
│   │   └── geometry.py       # MeshData, primitive generators
│   ├── interaction/          # Tầng tương tác vẽ tham số
│   │   ├── drafting_settings.py # OSNAP, Dynamic UCS, Ortho, Polar
│   │   └── jig.py            # Real-time Interactive Jigs
│   └── infrastructure/       # Tầng hạ tầng, I/O và phần cứng
│       ├── autocad_loader.py # DXF/DWG file loader
│       ├── gpu_mesh.py       # OpenGL GPU VBO buffers
│       ├── cpp_bridge.py     # C++ & Open CASCADE bridge
│       ├── lod.py            # Level of Detail engine
│       ├── frustum.py        # Frustum culling
│       └── plugin_manager.py # APPLOAD .tx manager
├── ui/                       # Tầng Presentation (PySide6 / Qt UI)
│   ├── viewport/             # 3D Viewport, ViewCube, UCS Triad
│   ├── panels/               # Ribbon, Console, Properties, Feature Tree
│   ├── views/                # Tabs, Layout Paper Space, Loading Overlay
│   ├── dialogs/              # AppLoad Dialog
│   └── main_window.py        # Cửa sổ chính kết nối các Module
├── tests/                    # Toàn bộ test suite & kiểm thử tự động
│   ├── fixtures/             # File mẫu DXF, DWG và ảnh test đầu ra
│   ├── conftest.py           # Thiết lập môi trường kiểm thử
│   └── test_*.py             # 39 kịch bản kiểm thử độc lập
├── plugins/                  # Module mở rộng của người dùng
└── tools/                    # Công cụ hỗ trợ phát triển & build
```

---

## 4. Cam Kết Tương Thích Ngược 100% (Zero-Breaking Change)

Mọi tệp tin trong hệ thống đều được trang bị **Facade Modules** và **Package Re-exports** trong `__init__.py`. 
Bất kỳ mã nguồn hoặc plugin cũ nào sử dụng cú pháp import truyền thống (ví dụ: `from core.document import CADDocument` hoặc `from ui.viewport import CADViewport`) đều tiếp tục hoạt động chính xác $100\%$ mà không cần phải chỉnh sửa lại mã nguồn cũ!
