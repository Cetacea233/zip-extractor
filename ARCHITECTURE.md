# 压缩包文件提取工具 - 程序架构文档

## 程序概述

**功能**：从压缩包中批量提取文件名包含指定关键字的文件

**技术栈**：Python 3.11 + PyInstaller + 7-Zip

**运行方式**：单文件 exe，内置 7z.exe，无需用户安装依赖

---

## 目录结构

```
zip_extractor_py/
├── extractor.py           # 主程序（全部逻辑）
├── Lib/
│   └── 7z.exe             # 7-Zip 完整版（支持 RAR）
├── dist/
│   └── 图片提取工具.exe    # 打包后的可执行文件
├── build.bat              # 本地打包脚本
├── requirements.txt       # Python 依赖
├── .gitignore
├── README.md              # 用户文档
└── ARCHITECTURE.md        # 本文件（AI 技术文档）
```

---

## 程序层次架构

```
┌─────────────────────────────────────────────────────────────┐
│                      main() 入口函数                         │
│  - 解析命令行参数                                             │
│  - 交互式输入处理                                             │
│  - 调用扫描、搜索、提取、统计                                 │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    核心处理层                                 │
├─────────────────────────────────────────────────────────────┤
│  scan_archive_files()      扫描目录中的压缩包                 │
│  find_files_in_archive()   在压缩包中查找匹配文件             │
│  process_archive()         处理压缩包（分发到具体格式处理器）   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    格式处理层                                 │
├─────────────────────────────────────────────────────────────┤
│  process_zip()             处理 ZIP（使用 zipfile 库）        │
│  process_rar()             处理 RAR（使用 7z.exe）           │
│  process_7z()              处理 7z（使用 7z.exe）            │
│  process_tar()             处理 TAR/GZ/BZ2/XZ（tarfile 库）  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    工具函数层                                 │
├─────────────────────────────────────────────────────────────┤
│  get_seven_zip_path()      获取 7z.exe 路径                  │
│  get_archive_stem()        获取压缩包基本名称                 │
│  generate_output_filename() 生成输出文件名（防重名）          │
│  decode_zip_filename()     解码 ZIP 文件名（cp437->gbk）     │
│  is_archive()              判断是否为压缩包                   │
│  run_seven_zip()           运行 7z 命令（二进制模式）         │
│  pause()                   暂停等待用户按键                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 核心函数说明

### 1. 入口函数 `main()`

**职责**：程序主流程控制

**流程**：
1. 解析命令行参数（`-k`, `-i`, `-o`）
2. 获取输入目录（交互式或参数）
3. 调用 `scan_archive_files()` 扫描压缩包
4. 获取关键字（交互式或参数）
5. 调用 `find_files_in_archive()` 搜索匹配文件
6. 确认提取（交互式模式）
7. 调用 `process_archive()` 提取文件
8. 统计并输出结果
9. 打开输出文件夹
10. 暂停等待用户按键

### 2. 扫描函数 `scan_archive_files(input_dir)`

**输入**：目录路径 `Path`

**输出**：压缩包路径列表 `List[Path]`

**逻辑**：
- 遍历目录中的文件
- 按扩展名过滤：`.zip`, `.rar`, `.7z`, `.tar`, `.gz`, `.tgz`, `.bz2`, `.xz`
- 排序后返回

### 3. 搜索函数 `find_files_in_archive(archive_path, keyword, seven_zip)`

**输入**：
- `archive_path`：压缩包路径
- `keyword`：搜索关键字
- `seven_zip`：7z.exe 路径

**输出**：匹配的文件路径列表 `List[str]`

**逻辑**：
- ZIP 文件：使用 `zipfile` 库，调用 `decode_zip_filename()` 处理编码
- 其他格式：使用 `run_seven_zip()` 调用 7z 命令

### 4. 格式分发函数 `process_archive()`

**职责**：根据文件扩展名分发到对应的处理函数

**分发逻辑**：
```
.zip  → process_zip()
.rar  → process_rar()
.7z   → process_7z()
.tar  → process_tar()
.gz   → process_tar()
.tgz  → process_tar()
.bz2  → process_tar()
.xz   → process_tar()
```

### 5. ZIP 处理函数 `process_zip()`

**特点**：
- 使用 Python 内置 `zipfile` 库
- 需要处理文件名编码（`cp437 -> gbk`）
- 支持嵌套压缩包递归处理

**流程**：
1. 打开 ZIP 文件
2. 遍历所有文件
3. 解码文件名（`decode_zip_filename()`）
4. 如果是嵌套压缩包，递归调用 `process_archive()`
5. 如果文件名包含关键字，提取到输出目录
6. 生成输出文件名（`generate_output_filename()`）

### 6. RAR/7z 处理函数 `process_rar()` / `process_7z()`

**特点**：
- 使用 7z.exe 命令行工具
- 通过 `run_seven_zip()` 执行命令
- 输出需要清理 `\r` 字符

**流程**：
1. 调用 `run_seven_zip()` 列出压缩包内容
2. 解析输出，获取文件列表
3. 遍历文件，检查是否为嵌套压缩包
4. 如果文件名包含关键字，提取到输出目录

### 7. TAR 处理函数 `process_tar()`

**特点**：
- 使用 Python 内置 `tarfile` 库
- 支持 `.tar`, `.tar.gz`, `.tgz`, `.tar.bz2`, `.tar.xz`

---

## 工具函数说明

### `get_seven_zip_path()`

**职责**：获取 7z.exe 的路径

**逻辑**：
- 打包模式：`sys._MEIPASS / 'Lib' / '7z.exe'`
- 开发模式：`__file__ / 'Lib' / '7z.exe'`

### `get_archive_stem(archive_path)`

**职责**：获取压缩包的基本名称（去掉扩展名）

**示例**：
- `宿舍.zip` → `宿舍`
- `数据.tar.gz` → `数据`

### `generate_output_filename(archive_stem, file_name, existing_files)`

**职责**：生成唯一的输出文件名

**格式**：`{压缩包名}_{文件名}.{扩展名}`

**防重名逻辑**：
- 如果文件名已存在，添加序号：`宿舍_监督表_2.jpg`
- 序号从 2 开始递增

### `decode_zip_filename(filename)`

**职责**：解码 ZIP 文件名（处理中文编码问题）

**逻辑**：
```python
try:
    return filename.encode('cp437').decode('gbk')
except:
    return filename
```

**背景**：ZIP 文件内部使用 CP437 编码存储文件名，中文字符需要转换为 GBK

### `run_seven_zip(seven_zip, args)`

**职责**：运行 7z 命令并返回输出

**特点**：
- 使用二进制模式读取输出（避免编码问题）
- 尝试多种编码解码：`utf-8`, `gbk`, `cp936`, `latin1`
- 清理行尾的 `\r\n` 字符

---

## 数据流

```
用户输入
    │
    ▼
┌─────────────┐
│ 输入目录     │
│ 搜索关键字   │
└─────────────┘
    │
    ▼
┌─────────────┐
│ 扫描压缩包   │ → List[Path]
└─────────────┘
    │
    ▼
┌─────────────┐
│ 搜索匹配文件 │ → List[(压缩包路径, 文件路径)]
└─────────────┘
    │
    ▼
┌─────────────┐
│ 提取文件     │ → 输出目录中的文件
└─────────────┘
    │
    ▼
┌─────────────┐
│ 统计结果     │
│ 打开输出目录 │
└─────────────┘
```

---

## 关键技术点

### 1. ZIP 文件名编码处理

ZIP 文件内部使用 CP437 编码存储文件名，中文字符需要通过 `CP437 -> GBK` 转换。

```python
decoded_name = filename.encode('cp437').decode('gbk')
```

### 2. 7z.exe 内置打包

使用 PyInstaller 的 `--add-data` 参数将 7z.exe 打包进 exe：

```bash
pyinstaller --add-data "Lib/7z.exe;Lib" extractor.py
```

运行时通过 `sys._MEIPASS` 访问临时目录中的 7z.exe。

### 3. 二进制模式读取 7z 输出

使用 `subprocess.PIPE` 二进制模式读取，避免编码问题：

```python
result = subprocess.run(
    [seven_zip] + args,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE
)
```

### 4. 嵌套压缩包递归处理

通过递归调用 `process_archive()` 实现嵌套压缩包处理：

```python
if is_archive(filename):
    nested = process_archive(nested_path, keyword, output_dir, ...)
    extracted.extend(nested)
```

---

## 依赖关系

### Python 内置库

- `os`：文件系统操作
- `sys`：系统参数
- `subprocess`：执行外部命令
- `shutil`：文件复制
- `tempfile`：临时目录
- `zipfile`：ZIP 处理
- `tarfile`：TAR 处理
- `pathlib`：路径操作
- `argparse`：命令行参数

### 外部依赖

- `7z.exe`：7-Zip 完整版命令行工具（支持 RAR）

### 打包依赖

- `pyinstaller`：打包为 exe

---

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-k, --keyword` | 搜索关键字 | 交互式输入 |
| `-i, --input` | 输入目录 | 交互式输入 |
| `-o, --output` | 输出目录 | 输入目录下的"提取结果" |

---

## 输出文件命名规则

```
{压缩包名}_{文件名}.{扩展名}
```

示例：
- `宿舍.zip` 中的 `监督表.jpg` → `宿舍_监督表.jpg`
- 重名时：`宿舍_监督表_2.jpg`

---

## 错误处理

- 文件不存在：提示用户重新输入
- 无效的压缩包：打印错误信息，继续处理下一个
- 7z.exe 找不到：打印错误信息，退出程序
- 编码错误：尝试多种编码，最终使用 latin1

---

## 扩展指南

### 添加新的压缩格式支持

1. 在 `is_archive()` 中添加扩展名
2. 在 `scan_archive_files()` 中添加扩展名
3. 创建新的 `process_xxx()` 函数
4. 在 `process_archive()` 中添加分发逻辑

### 修改输出文件名格式

修改 `generate_output_filename()` 函数。

### 修改编码处理逻辑

修改 `decode_zip_filename()` 函数。
